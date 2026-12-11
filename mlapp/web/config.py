"""web 설정 (환경변수). 원본 config.json(Oracle/Qdrant/ML 경로)을 대체한다."""
import os

from sqlalchemy import create_engine

# SQLAlchemy URL (psycopg v3 드라이버)
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg://mlops:mlops@localhost:5432/recsys")
# gRPC ml_api 주소
ML_API_ADDR = os.getenv("ML_API_ADDR", "localhost:50051")
ML_API_TIMEOUT = float(os.getenv("ML_API_TIMEOUT", "30"))


def get_sql_engine():
    return create_engine(DATABASE_URL, pool_pre_ping=True)
