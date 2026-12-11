"""gRPC ML Service 서버 (원본 ref_app/ml_api/grpc_server.py 기반)

원본 대비 변경
- Redis 제거: today 동기화·모델 load/unload pub/sub·서버 레지스트리 → 관리 RPC (LoadModel/UnloadModel/
  GetModelStatus/SetToday). today 초기값은 DB(max movie_stat.statdate) 또는 ML_TODAY.
- 모델 하나: 후보 생성 모델로 랭킹까지 한다 (원본 ranking 모델 nn3 제거).
- 후보 검색: ScaNN → pgvector.
"""
import logging
import re
import signal
import threading
import time
import traceback
from concurrent import futures

import grpc

import ml_service_pb2
import ml_service_pb2_grpc
from config import settings
from item_index import ItemIndex
from ml_service import Candi, MLServiceManager, model_file, model_version

logger = logging.getLogger("ml_api")


def _params(request) -> dict:
    """요청의 평점·조회 이력을 모델 래퍼 인자로 변환"""
    return {
        "rated_movie_ids": list(request.rated.movie_ids),
        "rated_ratings": list(request.rated.ratings),
        "rated_timestamps": list(request.rated.timestamps),
        "view_movie_ids": list(request.view.movie_ids),
        "view_timestamps": list(request.view.timestamps),
    }


class ModelController:
    """현재 모델·상태·today 를 관리한다. 로드·재빌드는 백그라운드 스레드에서 수행."""

    def __init__(self, manager: MLServiceManager, item_index: ItemIndex, today: str):
        self.manager = manager
        self.item_index = item_index
        self.today = today
        self.candi: Candi | None = None
        self.model_name = ""
        self.model_version = ""
        self.status = "none"      # none / loading / loaded / error
        self.message = "모델이 로드되지 않았습니다."
        self._lock = threading.Lock()

    # ---- 상태 ----
    def to_proto(self, success=True, message=None) -> ml_service_pb2.ModelStatus:
        return ml_service_pb2.ModelStatus(
            success=success,
            message=message or self.message,
            current_model=self.model_name,
            status=self.status,
            today=self.today or "",
            available_models=settings.available_models,
            model_version=self.model_version,
            item_emb_set_id=(self.candi.set_id or 0) if self.candi else 0,
        )

    # ---- 관리 ----
    def load(self, model_name: str) -> tuple[bool, str]:
        if model_name not in settings.available_models:
            return False, f"사용할 수 없는 모델: {model_name} (가능: {settings.available_models})"
        with self._lock:
            if self.status == "loading":
                return False, f"{self.model_name} 로딩 중입니다."
            if self.status == "loaded" and self.model_name == model_name:
                return True, f"{model_name} 이미 로드되어 있습니다."
            previous = self.model_name if self.candi else ""
            self.candi, self.model_name, self.model_version = None, model_name, ""
            self.status, self.message = "loading", f"{model_name} 로딩 중"
        threading.Thread(target=self._load, args=(model_name, previous), daemon=True).start()
        return True, f"{model_name} 로드를 시작했습니다."

    def _load(self, model_name: str, previous: str):
        t0 = time.time()
        try:
            if previous:
                self.manager.unload_model(previous, timeout=10.0)
            version = model_version(model_file(settings.model_path, model_name))
            self.manager.load_model(model_name)
            candi = Candi(self.manager, self.item_index, model_name, version, settings.candi_max_num)
            candi.build(self.today)
            with self._lock:
                self.candi, self.model_version = candi, version
                self.status = "loaded"
                self.message = f"{model_name} 로드 완료 ({time.time() - t0:.1f}s)"
            logger.info(f"Loaded model {model_name} version={version} set_id={candi.set_id}")
        except Exception as e:
            logger.error(f"Failed to load {model_name}: {e}\n{traceback.format_exc()}")
            self.manager.unload_model(model_name)
            with self._lock:
                self.candi, self.status, self.message = None, "error", f"{model_name} 로드 실패: {e}"

    def unload(self) -> tuple[bool, str]:
        with self._lock:
            if self.status == "loading":
                return False, "로딩 중에는 언로드할 수 없습니다."
            if not self.model_name:
                return False, "언로드할 모델이 없습니다."
            name = self.model_name
            self.candi, self.model_name, self.model_version = None, "", ""
            self.status, self.message = "none", f"{name} 언로드 완료"
        self.manager.unload_model(name, timeout=10.0)
        return True, f"{name} 언로드 완료"

    def set_today(self, today: str) -> tuple[bool, str]:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", today or ""):
            return False, f"today 형식 오류: {today} (YYYY-MM-DD)"
        with self._lock:
            self.today = today
            candi = self.candi if self.status == "loaded" else None
        if candi is None:
            return True, f"today={today} (로드된 모델 없음)"
        threading.Thread(target=self._rebuild, args=(candi, today), daemon=True).start()
        return True, f"today={today}, 영화 벡터 재빌드 시작 (완료 전까지 기존 벡터로 서비스)"

    def _rebuild(self, candi: Candi, today: str):
        t0 = time.time()
        try:
            candi.build(today)
            self.message = f"{candi.model_name} today={today} 재빌드 완료 ({time.time() - t0:.1f}s)"
            logger.info(self.message)
        except Exception as e:
            logger.error(f"Rebuild failed: {e}\n{traceback.format_exc()}")
            self.message = f"재빌드 실패: {e}"


class MLServiceServicer(ml_service_pb2_grpc.MLServiceServicer):
    def __init__(self, ctl: ModelController):
        self.ctl = ctl

    def _candi(self) -> Candi | None:
        c = self.ctl.candi
        return c if c is not None and c.set_id is not None else None

    # ---- 추론 ----
    def GetCandidates(self, request, context):
        t0 = time.time()
        candi = self._candi()
        if candi is None:
            return ml_service_pb2.CandidatesResponse(success=False, message="Candi model not loaded",
                                                     elapsed_time=time.time() - t0)
        try:
            movie_ids, _ = candi.predict(request.user_id, **_params(request))
            if request.n_rcmd > 0:
                movie_ids = movie_ids[:request.n_rcmd]
            return ml_service_pb2.CandidatesResponse(
                success=True, message=f"Successfully generated {len(movie_ids)} candidates",
                movie_ids=movie_ids, elapsed_time=time.time() - t0)
        except Exception as e:
            logger.error(f"GetCandidates: {e}\n{traceback.format_exc()}")
            return ml_service_pb2.CandidatesResponse(success=False, message=f"Error: {e}",
                                                     elapsed_time=time.time() - t0)

    def RankMovies(self, request, context):
        t0 = time.time()
        movie_ids = list(request.movieIds)
        candi = self._candi()
        if not movie_ids:
            return ml_service_pb2.RankingResponse(success=False, message="No movie", elapsed_time=time.time() - t0)
        if candi is None:  # 원본과 동일: 모델이 없으면 원래 순서와 선형 점수
            return ml_service_pb2.RankingResponse(
                success=False, message="No model loaded", movie_ids=movie_ids,
                scores=[1 - i / max(len(movie_ids) - 1, 1) for i in range(len(movie_ids))],
                elapsed_time=time.time() - t0)
        try:
            ranked, scores = candi.predict_by_id(request.user_id, movie_ids, **_params(request))
            return ml_service_pb2.RankingResponse(
                success=True, message=f"Successfully ranked {len(ranked)} movies",
                movie_ids=ranked, scores=scores, elapsed_time=time.time() - t0)
        except Exception as e:
            logger.error(f"RankMovies: {e}\n{traceback.format_exc()}")
            return ml_service_pb2.RankingResponse(success=False, message=f"Error: {e}", movie_ids=movie_ids,
                                                  elapsed_time=time.time() - t0)

    def GetCandidatesAndRank(self, request, context):
        """후보 생성 결과가 이미 같은 모델의 내적 내림차순이므로 그대로 랭킹 결과다."""
        t0 = time.time()
        candi = self._candi()
        if candi is None:
            return ml_service_pb2.RankingResponse(success=False, message="Candi model not loaded",
                                                  elapsed_time=time.time() - t0)
        try:
            movie_ids, scores = candi.predict(request.user_id, **_params(request))
            if request.n_rcmd > 0:
                movie_ids, scores = movie_ids[:request.n_rcmd], scores[:request.n_rcmd]
            return ml_service_pb2.RankingResponse(
                success=True, message=f"Successfully generated and ranked {len(movie_ids)} movies",
                movie_ids=movie_ids, scores=scores, elapsed_time=time.time() - t0)
        except Exception as e:
            logger.error(f"GetCandidatesAndRank: {e}\n{traceback.format_exc()}")
            return ml_service_pb2.RankingResponse(success=False, message=f"Error: {e}",
                                                  elapsed_time=time.time() - t0)

    # ---- 관리 ----
    def LoadModel(self, request, context):
        ok, msg = self.ctl.load(request.model_name)
        return self.ctl.to_proto(ok, msg)

    def UnloadModel(self, request, context):
        ok, msg = self.ctl.unload()
        return self.ctl.to_proto(ok, msg)

    def GetModelStatus(self, request, context):
        return self.ctl.to_proto()

    def SetToday(self, request, context):
        ok, msg = self.ctl.set_today(request.today)
        return self.ctl.to_proto(ok, msg)


def serve():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    item_index = ItemIndex(settings.database_url)
    today = settings.today or item_index.today_from_db()
    logger.info(f"today={today}, model_path={settings.model_path}, models={settings.available_models}")

    manager = MLServiceManager(settings.model_path)
    ctl = ModelController(manager, item_index, today)
    if settings.default_model:
        ctl.load(settings.default_model)

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=settings.max_workers))
    ml_service_pb2_grpc.add_MLServiceServicer_to_server(MLServiceServicer(ctl), server)
    server.add_insecure_port(f"{settings.host}:{settings.port}")
    server.start()
    logger.info(f"gRPC ML Service started on {settings.host}:{settings.port}")

    stop = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):  # 컨테이너 종료(SIGTERM) 시 워커 정리
        signal.signal(sig, lambda *_: stop.set())
    stop.wait()
    logger.info("Shutting down...")
    server.stop(grace=5).wait()
    manager.shutdown(timeout=10.0)
    item_index.close()


if __name__ == "__main__":
    serve()
