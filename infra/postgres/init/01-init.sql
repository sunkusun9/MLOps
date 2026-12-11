-- 최초 기동 시 1회 실행 (POSTGRES_DB=recsys 에 접속된 상태)

-- MLflow backend store
CREATE DATABASE mlflow;

-- Data Store: 벡터 확장
\connect recsys
CREATE EXTENSION IF NOT EXISTS vector;
