# mlapp: RcmdMovie (MLOps 적용 대상 앱)

`ref_app/` 의 영화 추천 서비스를 PostgreSQL + pgvector 기반으로 컨버전한 앱.
web(FastAPI + React)과 ml_api(gRPC, TensorFlow)로 나뉜다.

```
              브라우저
                 │ HTTP
        ┌────────▼─────────┐  gRPC   ┌──────────────────────────┐
        │ web  :5001       ├────────►│ ml_api  :50051           │
        │ FastAPI + React  │         │ TF 모델 워커 프로세스      │
        └────────┬─────────┘         └────────────┬─────────────┘
                 │ SQL                            │ SQL (영화 벡터 세트)
        ┌────────▼────────────────────────────────▼─────────────┐
        │ PostgreSQL + pgvector (infra/compose.yaml, DB recsys) │
        └───────────────────────────────────────────────────────┘
```

## 구조

| 경로 | 내용 |
|---|---|
| `proto/ml_service.proto` | gRPC 정의: 추론 RPC 3개 + 관리 RPC 4개 (LoadModel/UnloadModel/GetModelStatus/SetToday) |
| `gen_proto.sh` | proto → `ml_api/`, `web/ml_client/` Python 코드 생성 |
| `db/schema.sql` | Data Store 스키마 |
| `db/load_data.py` | 적재: `base`(최초) / `drift`(drift 시나리오 1회) |
| `ml_api/` | gRPC 서버. `server.py`(서비서·모델 상태 관리), `ml_service.py`(워커 프로세스·Candi), `item_index.py`(pgvector 영화 벡터 세트), `ml/`(모델 래퍼) |
| `web/` | FastAPI. `movie_api/`·`main_api/`(라우터·서비스), `ml_client/`(gRPC 클라이언트), `RcmdMovie/`(React), `client/`(OpenAPI → TS 클라이언트) |

## 실행

```bash
# 0) Data Store (저장소 루트)
cd infra && docker compose up -d && cd ..

# 1) 데이터 적재 (최초 1회, 약 2~3분)
uv run --no-project --with polars --with numpy --with "psycopg[binary]" python mlapp/db/load_data.py base

# 2) ml_api  (모델 파일: $ML_MODEL_PATH/<model>.pkl)
cd mlapp/ml_api
ML_MODEL_PATH=/path/to/model uv run python server.py

# 3) web (프론트 빌드 후)
cd mlapp/web/client/ts && npm install && npm run build      # TS 클라이언트 (생성 코드는 커밋됨)
cd ../../RcmdMovie && npm install && npm run build           # → RcmdMovie/dist
cd .. && uv run uvicorn app:app --host 0.0.0.0 --port 5001   # http://localhost:5001
```

환경변수

| 대상 | 변수 | 기본값 |
|---|---|---|
| ml_api | `DATABASE_URL` | `postgresql://mlops:mlops@localhost:5432/recsys` |
| | `ML_MODEL_PATH` | `./model` |
| | `ML_AVAILABLE_MODELS` | `mf,mf2,mf2_2,mf3,ns2` |
| | `ML_DEFAULT_MODEL` | (없음) 기동 시 로드할 모델 |
| | `ML_TODAY` | (없음) → DB `max(movie_stat.statdate)` |
| | `ML_API_PORT` | `50051` |
| web | `DATABASE_URL` | `postgresql+psycopg://mlops:mlops@localhost:5432/recsys` |
| | `ML_API_ADDR` | `localhost:50051` |
| 프론트 빌드 | `VITE_API_BASE_URL` | (없음) → 같은 오리진 |

모델 전환: 화면 설정 메뉴 또는 `PUT /api/v1/ml-model/candi {"model_name": "mf3"}` → `GET /api/v1/ml-model-status/candi` 로 deployed 확인.

## 원본(ref_app) 대비 변경

| 영역 | 원본 | 변경 |
|---|---|---|
| DB | Oracle 7개 테이블 | PostgreSQL (`db/schema.sql`). 평점은 1% 샘플 사용자 → base 구간 전체 |
| 콘텐츠 유사도 | Qdrant `movie_emb_kr` + scipy | pgvector `movie_content_emb` (halfvec 1536, HNSW cosine), 거리 계산도 SQL |
| ML 호출 | web 프로세스 안에서 TensorFlow 직접 실행 | gRPC ml_api 호출. web 에 TensorFlow 없음 |
| 모델 제어·today 동기화 | Redis pub/sub, 서버 레지스트리 | gRPC 관리 RPC |
| 모델 구성 | 후보 생성(candi) + 랭킹(nn3) | 후보 생성 모델 하나로 후보 생성·랭킹 (nn3 제거) |
| 후보 검색 | ml_api 메모리 ScaNN 인덱스 | pgvector `item_emb_set` + 세트별 `item_emb_<set_id>` (내적, HNSW) |
| 설정 | config.json | 환경변수 |
| 프론트 API 주소 | 프로덕션 IP 하드코딩 | 같은 오리진 (`VITE_API_BASE_URL` 로 변경 가능) |

세부 결정과 이유는 `docs/decisions.md`, 실증 기록은 `docs/components/mlapp.md`.
