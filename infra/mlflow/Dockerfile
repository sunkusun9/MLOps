FROM python:3.12-slim
# MLflow 3.18 은 postgresql:// URI 에 psycopg(v3) 드라이버를 사용
RUN pip install --no-cache-dir mlflow==3.18.1 "psycopg[binary]==3.3.10"
EXPOSE 5000
