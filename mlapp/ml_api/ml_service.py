"""ML Service - 프로세스 기반 TensorFlow 모델 서빙 (원본 ref_app/ml_api/ml_service.py 기반)

TensorFlow 의 GPU 메모리는 프로세스가 끝나야 해제되므로 모델은 별도 프로세스에서 돌린다.

원본 대비 변경
- 응답 라우팅: 원본은 공유 응답 큐에서 남의 응답을 꺼내면 다시 넣는 방식이라 동시 요청에서 경합.
  → 디스패처 스레드가 응답 큐를 읽어 request_id 별 대기자(Future)에 전달.
- Candi: ScaNN 메모리 인덱스 → pgvector 영화 벡터 세트(item_index.ItemIndex).
- Ranker(nn3) 제거: 후보 생성 모델 하나로 후보 생성과 랭킹을 모두 한다.
"""
import hashlib
import itertools
import logging
import multiprocessing as mp
import os
import threading
import time
import traceback
from concurrent.futures import Future
from datetime import datetime
from typing import Any, Dict, Optional

import numpy as np

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

logger = logging.getLogger(__name__)

# 모델명 → (모듈, 클래스, 파일명)
MODEL_CLASSES = {
    "mf": ("mf", "MF", "mf.pkl"),
    "mf2": ("mf2", "MF2", "mf2.pkl"),
    "mf2_2": ("mf2_2", "MF2_2", "mf2_2.pkl"),
    "mf3": ("mf3", "MF3", "mf3.pkl"),
    "ns2": ("ns2", "MF_ns2", "ns2.pkl"),
}


def model_file(model_path: str, model_name: str) -> str:
    if model_name not in MODEL_CLASSES:
        raise ValueError(f"Unknown model: {model_name}")
    return os.path.join(model_path, MODEL_CLASSES[model_name][2])


def model_version(path: str) -> str:
    """모델 파일 sha256 앞 12자리. MLflow 연동 전까지의 버전 식별자."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def _worker_main(model_name: str, model_path: str, request_queue, response_queue, loaded_event):
    """워커 프로세스 본체: 모델을 로드하고 요청을 순서대로 처리한다."""
    import importlib

    import tensorflow as tf

    for gpu in tf.config.list_physical_devices("GPU"):
        try:
            tf.config.experimental.set_memory_growth(gpu, True)
        except RuntimeError as e:
            logger.warning(f"[{model_name}] GPU config error: {e}")

    try:
        module, cls, _ = MODEL_CLASSES[model_name]
        model = getattr(importlib.import_module(f"ml.{module}"), cls)()
        model.load_model(model_file(model_path, model_name))
    except Exception as e:
        response_queue.put({"request_id": "__load__", "model_name": model_name, "status": "error", "error": str(e),
                            "traceback": traceback.format_exc()})
        return
    loaded_event.set()
    logger.info(f"[{model_name}] model loaded")

    while True:
        request = request_queue.get()
        if request.get("command") == "shutdown":
            break
        rid = request["request_id"]
        try:
            result = getattr(model, request["method"])(**request.get("params", {}))
            if hasattr(result, "tolist"):
                result = result.tolist()
            response_queue.put({"request_id": rid, "status": "success", "result": result})
        except Exception as e:
            response_queue.put({"request_id": rid, "status": "error", "error": str(e),
                                "traceback": traceback.format_exc()})


class MLWorkerProcess:
    """별도 프로세스에서 모델 하나를 실행하는 워커"""

    def __init__(self, model_name: str, model_path: str, response_queue):
        self.model_name = model_name
        self.model_path = model_path
        self.request_queue = mp.Queue()
        self.response_queue = response_queue
        self.loaded_event = mp.Event()
        self.process: Optional[mp.Process] = None

    def start(self):
        self.process = mp.Process(
            target=_worker_main,
            args=(self.model_name, self.model_path, self.request_queue, self.response_queue, self.loaded_event),
            daemon=True,
        )
        self.process.start()
        logger.info(f"[{self.model_name}] worker started (PID: {self.process.pid})")

    def stop(self, timeout: float = 5.0):
        if self.process is None:
            return
        self.request_queue.put({"command": "shutdown"})
        self.process.join(timeout=timeout)
        if self.process.is_alive():
            logger.warning(f"[{self.model_name}] force terminating worker")
            self.process.terminate()
            self.process.join(timeout=1.0)
        logger.info(f"[{self.model_name}] worker stopped")

    def is_alive(self) -> bool:
        return self.process is not None and self.process.is_alive()


class MLServiceManager:
    """모델 워커들을 관리하고 요청을 라우팅한다."""

    def __init__(self, model_path: str):
        self.model_path = model_path
        self.workers: Dict[str, MLWorkerProcess] = {}
        self.response_queue = mp.Queue()
        self._pending: Dict[str, Future] = {}
        self._load_errors: Dict[str, str] = {}
        self._lock = threading.Lock()
        self._counter = itertools.count(1)
        self._dispatcher = threading.Thread(target=self._dispatch, daemon=True)
        self._dispatcher.start()

    def _dispatch(self):
        while True:
            response = self.response_queue.get()
            if response is None:
                break
            rid = response["request_id"]
            if rid == "__load__":
                logger.error(f"model load failed: {response['error']}\n{response.get('traceback', '')}")
                self._load_errors[response["model_name"]] = response["error"]
                continue
            with self._lock:
                fut = self._pending.pop(rid, None)
            if fut is None:
                continue  # 타임아웃으로 포기한 요청
            if response["status"] == "success":
                fut.set_result(response["result"])
            else:
                fut.set_exception(RuntimeError(f"Model prediction failed: {response['error']}"))

    def load_model(self, model_name: str, timeout: float = 600.0):
        """워커를 띄우고 모델 로드 완료까지 기다린다."""
        model_file(self.model_path, model_name)  # 이름 검증
        with self._lock:
            if model_name in self.workers:
                logger.warning(f"Model {model_name} already loaded")
                return
            self._load_errors.pop(model_name, None)
            worker = MLWorkerProcess(model_name, self.model_path, self.response_queue)
            self.workers[model_name] = worker
        worker.start()
        deadline = time.time() + timeout
        while not worker.loaded_event.wait(0.5):
            err = self._load_errors.get(model_name)
            if err or not worker.is_alive() or time.time() > deadline:
                self.unload_model(model_name)
                raise RuntimeError(err or f"Worker for {model_name} exited or timed out during load")

    def unload_model(self, model_name: str, timeout: float = 5.0):
        with self._lock:
            worker = self.workers.pop(model_name, None)
        if worker is None:
            logger.warning(f"Model {model_name} not loaded")
            return
        worker.stop(timeout=timeout)
        logger.info(f"Model {model_name} unloaded")

    def process_request(self, model_name: str, method: str, params: Dict[str, Any], timeout: float = 30.0) -> Any:
        with self._lock:
            worker = self.workers.get(model_name)
            if worker is None:
                raise ValueError(f"Model {model_name} not loaded")
            if not worker.is_alive():
                raise RuntimeError(f"Worker process for {model_name} is not alive")
            rid = f"{model_name}_{next(self._counter)}"
            fut: Future = Future()
            self._pending[rid] = fut
        worker.request_queue.put({"request_id": rid, "method": method, "params": params})
        try:
            return fut.result(timeout=timeout)
        except TimeoutError:
            with self._lock:
                self._pending.pop(rid, None)
            raise TimeoutError(f"Request {rid} timed out after {timeout}s")

    def get_model_status(self, model_name: str) -> str:
        """none / loading / loaded"""
        worker = self.workers.get(model_name)
        if worker is None:
            return "none"
        return "loaded" if worker.is_alive() and worker.loaded_event.is_set() else "loading"

    def shutdown(self, timeout: float = 10.0):
        for name in list(self.workers):
            self.unload_model(name, timeout=timeout)
        self.response_queue.put(None)


class Candi:
    """후보 생성 + 랭킹 (단일 모델). 영화 벡터는 pgvector 세트에서 검색한다."""

    def __init__(self, ml_service_manager: MLServiceManager, item_index, model_name: str, model_version: str,
                 max_num: int):
        self.ml_service_manager = ml_service_manager
        self.item_index = item_index
        self.model_name = model_name
        self.model_version = model_version
        self.max_num = max_num
        self.today: Optional[str] = None
        self.set_id: Optional[int] = None

    def build(self, today: str):
        """today 기준 영화 벡터를 계산해 pgvector 세트를 준비하고 교체한다.

        세트가 이미 있어도 get_item_vecs 는 호출한다: mf2_2·mf3·ns2 는 이 호출로 워커 안의 기준 시각(ts)이
        설정되고, 이후 랭킹(get_item_vecs_by_id)이 그 ts 를 쓴다.
        """
        ts = int(datetime.strptime(today, "%Y-%m-%d").timestamp())
        movie_ids, mat = self.ml_service_manager.process_request(
            self.model_name, "get_item_vecs", params={"ts": ts}, timeout=600.0
        )
        set_id = self.item_index.ensure_set(self.model_name, self.model_version, today, movie_ids, mat)
        self.set_id, self.today = set_id, today  # 교체 (그 전까지 기존 세트로 서비스)

    def user_vec(self, user_id: int, **argv):
        return self.ml_service_manager.process_request(
            self.model_name, "get_user_vec", params={"user_id": user_id, **argv}
        )

    def predict(self, user_id: int, **argv) -> tuple[list[int], list[float]]:
        """내적 상위 max_num 개 (movie_ids, scores)."""
        return self.item_index.search(self.set_id, self.user_vec(user_id, **argv), self.max_num)

    def predict_by_id(self, user_id: int, movie_ids: list[int], **argv) -> tuple[list[int], list[float]]:
        """주어진 영화들을 내적 내림차순으로 정렬 (movie_ids, scores)."""
        user_vec = np.asarray(self.user_vec(user_id, **argv))
        movie_mat = self.ml_service_manager.process_request(
            self.model_name, "get_item_vecs_by_id", params={"movie_ids": movie_ids, **argv}
        )
        prd = np.dot(np.asarray(movie_mat), user_vec)
        order = np.argsort(-prd)
        return [int(movie_ids[i]) for i in order], [float(prd[i]) for i in order]
