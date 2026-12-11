"""ml_api 설정 (환경변수). 원본의 config.json + Redis/Qdrant 설정을 대체한다."""
import os
from dataclasses import dataclass, field


def _list(name: str, default: str) -> list[str]:
    return [s.strip() for s in os.getenv(name, default).split(",") if s.strip()]


@dataclass(frozen=True)
class Settings:
    # gRPC
    host: str = os.getenv("ML_API_HOST", "0.0.0.0")
    port: int = int(os.getenv("ML_API_PORT", "50051"))
    max_workers: int = int(os.getenv("ML_API_MAX_WORKERS", "10"))

    # 모델: <model_path>/<model_name>.pkl
    model_path: str = os.getenv("ML_MODEL_PATH", "./model")
    available_models: list[str] = field(default_factory=lambda: _list("ML_AVAILABLE_MODELS", "mf,mf2,mf2_2,mf3,ns2"))
    default_model: str = os.getenv("ML_DEFAULT_MODEL", "")   # 기동 시 로드할 모델 (비우면 로드 안 함)
    candi_max_num: int = int(os.getenv("ML_CANDI_MAX_NUM", "1000"))  # 원본 ScaNN 검색 개수

    # Data Store (pgvector 영화 벡터 세트, today 초기값)
    database_url: str = os.getenv("DATABASE_URL", "postgresql://mlops:mlops@localhost:5432/recsys")
    today: str = os.getenv("ML_TODAY", "")  # 비우면 DB의 max(movie_stat.statdate)


settings = Settings()
