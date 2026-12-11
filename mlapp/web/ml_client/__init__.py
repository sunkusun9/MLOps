"""ml_api gRPC 클라이언트.

원본 standalone 의 ml_api/ml_handler.MLHandler(프로세스 내 TensorFlow 호출)를 대체한다.
라우터가 그대로 쓸 수 있도록 MLHandler 와 같은 메서드 이름·반환 형태를 유지한다.
모델은 하나(후보 생성 모델)이며 model_type 은 'candi' 만 쓴다.
"""
import logging

import grpc

from . import ml_service_pb2 as pb
from . import ml_service_pb2_grpc as pb_grpc

logger = logging.getLogger("ml_client")

MODEL_TYPE = "candi"


def _history(params: dict):
    rated = pb.RatedMovies(
        movie_ids=[int(i) for i in params.get('rated_movie_ids', [])],
        ratings=[float(i) for i in params.get('rated_ratings', [])],
        timestamps=[int(i) for i in params.get('rated_timestamps', [])],
    )
    view = pb.ViewedMovies(
        movie_ids=[int(i) for i in params.get('view_movie_ids', [])],
        timestamps=[int(i) for i in params.get('view_timestamps', [])],
    )
    return rated, view


class MLClient:
    def __init__(self, addr: str, timeout: float = 30.0):
        self.addr = addr
        self.timeout = timeout
        self.channel = grpc.insecure_channel(addr)
        self.stub = pb_grpc.MLServiceStub(self.channel)
        logger.info(f"MLClient → {addr}")

    def close(self):
        self.channel.close()

    # ---- 상태 / 관리 ----
    def status(self) -> pb.ModelStatus:
        return self.stub.GetModelStatus(pb.ModelStatusRequest(), timeout=self.timeout)

    def get_current_model(self, model_type=MODEL_TYPE) -> str:
        return self.status().current_model

    def get_model_status(self, model_type=MODEL_TYPE) -> str:
        """none / loading / loaded / error"""
        return self.status().status

    def get_available_models(self, model_type=MODEL_TYPE) -> list:
        return list(self.status().available_models)

    def load_model(self, model_type, model_name) -> pb.ModelStatus:
        r = self.stub.LoadModel(pb.LoadModelRequest(model_name=model_name), timeout=self.timeout)
        if not r.success:
            raise ValueError(r.message)
        return r

    def unload_model(self, model_type=MODEL_TYPE, model_name=None) -> pb.ModelStatus:
        r = self.stub.UnloadModel(pb.UnloadModelRequest(), timeout=self.timeout)
        if not r.success:
            raise ValueError(r.message)
        return r

    def rebuild_candi(self, today: str) -> pb.ModelStatus:
        """원본: today 변경 시 Candi 재빌드 → ml_api SetToday"""
        r = self.stub.SetToday(pb.SetTodayRequest(today=today), timeout=self.timeout)
        if not r.success:
            raise ValueError(r.message)
        return r

    # ---- 추론 ----
    # 원본 MLHandler 와 같이 추론 오류는 예외 대신 success=False 로 돌려준다
    # (후보: 빈 목록, 랭킹: 원래 순서 + 선형 점수)
    def candi_and_ranking(self, user_id, n_rcmd=100, **params) -> dict:
        rated, view = _history(params)
        try:
            r = self.stub.GetCandidatesAndRank(
                pb.RecommendationRequest(user_id=int(user_id), rated=rated, view=view, n_rcmd=int(n_rcmd)),
                timeout=self.timeout,
            )
        except grpc.RpcError as e:
            logger.error(f"GetCandidatesAndRank failed: {e.code()} {e.details()}")
            return {'success': False, 'message': f'ml_api error: {e.code().name}', 'movie_ids': [],
                    'scores': [], 'elapsed_time': 0.0}
        return {'success': r.success, 'message': r.message, 'movie_ids': list(r.movie_ids),
                'scores': list(r.scores), 'elapsed_time': r.elapsed_time}

    def ranking(self, user_id, movie_ids, **params) -> dict:
        rated, view = _history(params)
        try:
            r = self.stub.RankMovies(
                pb.RankingRequest(user_id=int(user_id), rated=rated, view=view, movieIds=[int(i) for i in movie_ids]),
                timeout=self.timeout,
            )
        except grpc.RpcError as e:
            logger.error(f"RankMovies failed: {e.code()} {e.details()}")
            n = len(movie_ids)
            return {'success': False, 'message': f'ml_api error: {e.code().name}', 'movie_ids': list(movie_ids),
                    'scores': [1 - i / max(n - 1, 1) for i in range(n)], 'elapsed_time': 0.0}
        return {'success': r.success, 'message': r.message, 'movie_ids': list(r.movie_ids),
                'scores': list(r.scores), 'elapsed_time': r.elapsed_time}
