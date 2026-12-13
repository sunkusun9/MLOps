# 설계 결정 기록

커리큘럼 실증 과정에서 내린 결정과 그 이유. 결정이 바뀌면 지우지 말고 상태를 바꾼다.

| # | 날짜 | 결정 | 상태 |
|---|---|---|---|
| D1 | 2026-12-11 | 환경은 커리큘럼 순서대로 순차 세팅, 문서는 구성 요소별로 작성 (`docs/components/`) | 확정 |
| D2 | 2026-12-11 | 실습 과제는 추천 시스템 (임베딩 기반). 데이터 MovieLens 32M (수업 사용 허가 받음) | 확정 |
| D3 | 2026-12-11 | Data Store = PostgreSQL + pgvector (별도 Vector DB 미사용) | 확정 |
| D4 | 2026-12-11 | MLflow backend store = 같은 PostgreSQL 인스턴스의 `mlflow` DB, artifact = MLflow 서버 프록시(`--serve-artifacts`) + 로컬 볼륨 | 잠정 (MinIO 필요 시 재검토) |
| D5 | 2026-12-11 | 데이터 = 2021-01-01 ~ 2023-09-12 base(필터 없음, DB 최초 탑재) + 마지막 1개월 drift(1회 추가 탑재). Train/Test 는 DB에서 추출 | 확정 |
| D6 | 2026-12-11 | 적용 대상 앱 = `ref_app` 을 컨버전한 `mlapp` (web + gRPC ml_api) | 확정 |
| D7 | 2026-12-11 | 추천 모델은 하나: 후보 생성 모델로 랭킹까지 (ranking 모델 nn3 제거) | 확정 |
| D8 | 2026-12-11 | Redis 제거, 모델 제어·today 동기화는 gRPC 관리 RPC | 확정 |
| D9 | 2026-12-11 | 후보 검색 ScaNN → pgvector. 영화 벡터 세트 = (모델, 버전, 기준일), 세트별 테이블 `item_emb_<set_id>` + 메타 `item_emb_set` | 확정 |
| D10 | 2026-12-11 | 모델 생성·서빙 흐름: t_end 기준 마지막 1개월 test / 이전 train, train 안에서 다시 1개월 valid 로 설정 탐색 → 학습 이미지로 train 학습·test 평가 → pkl 을 넣은 Serving 이미지 → GitOps 배포 (`docs/pipeline.md`) | 확정 (세부 미결) |
| D13 | 2026-12-12 | S1 실험 노트북은 서빙 코드(`mlapp`)를 import 하지 않는다. ~~모델 코드는 노트북 안에 정의~~ → 모델 원형(교재 클래스, 서비스용 메서드 포함)은 실습 저장소의 공유 패키지 `recommender/model`에 두고 노트북이 import 한다 | 변경 (2026-12-12) |
| D12 | 2026-12-12 | Git 서비스 = Gitea 28.4.0 (compose 서비스, 메타데이터는 같은 PostgreSQL의 `gitea` DB, 저장소 파일은 볼륨). CI는 Gitea Actions 후보 | 확정 (Actions는 3일차에 검증) |
| D11 | 2026-12-12 | 학습 데이터 스냅샷 = MLflow 실험 `rcmd-data`의 데이터 전용 run에 train/test parquet artifact. 키 `(t_end, 평점 수)`, 있으면 다운로드·없으면 DB에서 생성. 학습 run은 `data_run_id`로 가리킨다 | 확정 |

## D3. PostgreSQL + pgvector

- 하나의 PostgreSQL이 상호작용·사용자·아이템 테이블, 아이템 임베딩 ANN 탐색, MLflow backend store를 모두 맡는다 → 강의장 PC 서비스 수 감소.
- 거리 연산자 `<->`(L2), `<=>`(코사인), `<#>`(음의 내적), 인덱스 HNSW / IVFFlat.
- 인덱스 버전 교체는 세트별 테이블 + 메타 테이블로 구현 (D9) → MLflow alias(`@champion`)와 짝을 이루는 "모델 버전 ↔ 인덱스 버전" 정합성 실습 소재.
- 대안(Qdrant 분리)은 대규모 카탈로그, 인덱스를 독립 산출물로 보여주고 싶을 때 재검토.

## D7. 단일 모델

- 후보 생성 모델(mf 계열)의 영화 벡터를 학습 후 DB(pgvector)에 넣어 검색하고, 추론 시엔 사용자 벡터만 만든다.
- mf2 이후 모델은 사용자 벡터를 시청 이력으로 만드는 하이브리드 방식 → 추론에 ML 루틴이 들어가 MLOps 설계 소재가 풍부.
- 두 모델(후보+랭킹)을 쓰면 실습 Task가 과도하게 복잡해짐.

## D9. 영화 벡터 세트를 세트별 테이블로

- 모델마다 벡터 차원이 다르다(mean bias + rank). 버전별 파티션(같은 테이블)은 모든 버전이 같은 차원이어야 해서 모델이 섞이면 쓸 수 없다.
- mf2_2·mf3·ns2 는 영화 벡터가 기준일(개봉 후 경과일)에 의존 → 세트 키에 기준일 포함.
- 같은 세트가 ready 면 재사용(재기동·다른 레플리카), 생성은 advisory lock 으로 직렬화.

## D11. 학습 데이터 스냅샷을 데이터 전용 run 으로

- DB는 drift 적재로 바뀐다 → 쿼리 재실행으로는 "그때 학습한 데이터"를 재현할 수 없다. 한 번 뽑아 고정한다.
- MLflow는 Experiment 단위 artifact가 없고, Dataset(`log_input`)은 메타데이터(스키마·건수·digest)만 저장한다 → 데이터 전용 run에 parquet로 둔다. 학습 run마다 복사하지 않는다.
- 저장은 train / test 둘만. valid 는 규칙(train의 마지막 1개월)으로 다시 만든다. S1은 train만 내려받고 test는 S3 최종 평가에서만 쓴다.
- `prev_rating`은 분할 **전에** 전체 데이터로 계산해 저장한다 (test 첫 평점의 직전 평점은 train에 있다). 결측 채우기(학습 데이터 평균)는 단계마다 학습 데이터가 다르므로 사용 시점에 한다.
- 같은 구조가 MLflow 공식 예제 `examples/multistep_workflow`(단계별 run, 같은 파라미터면 재사용)에 있다. Airflow로 옮기면 "데이터 준비 task → 학습 task"가 된다.
- 노트북 분리 (2026-12-12): 스냅샷 생성은 `modeling/01_create_dataset.ipynb`(DB 접속), 실험은 `02_mf_experiment.ipynb`(DB 접속 없음, 가장 최근 스냅샷 또는 `DATA_RUN_ID` 지정)로 나눴다. 모델러에게 DB 자격증명이 필요 없고, test 분할 규칙(`TEST_MONTHS`)은 데이터 준비 쪽이 정한다.
- 규모가 커지면 S3·DVC·lakeFS·레이크 스냅샷이 저장을 맡고 MLflow에는 위치만 남긴다.

## D12. Gitea

- 강의장 PC에서 외부 계정 없이 돌아가는 Git 호스팅. GitHub 계정·네트워크 사정에 영향받지 않는다.
- 단일 바이너리라 가볍다 (유휴 약 160MB). GitLab CE는 수 GB가 필요해 강의장 PC 예산에 맞지 않는다.
- Gitea Actions가 GitHub Actions 문법과 호환 → CI 실습 내용을 GitHub로 옮기기 쉽다. Argo CD 저장소로도 그대로 쓴다.
- DB는 D3/D4와 같은 원칙으로 기존 PostgreSQL을 공유해 서비스 수를 늘리지 않는다.

## D13. 실험 코드와 서빙 코드 분리

- 개발 흐름은 실험(S1) → 코드화(S2) → 서빙(S4) 순서다. 실험이 서빙 코드를 import 하면 이 흐름이 거꾸로 되고, 모델러가 구조를 바꿀 때마다 서비스 코드를 고쳐야 한다.
- ~~S1 모델 클래스는 학습·평가에 필요한 `call` 만 둔다~~ → 변경: 공유 패키지에 교재 원형 그대로(서비스용 메서드 포함) 둔다. 노트북은 `call`만 쓴다.
- `mlapp/ml_api/ml/` 은 ref_app 에서 학습용 클래스와 서빙 로더가 한 패키지로 컨버전된 것이다. S2에서 정리 대상.
- 변경 (2026-12-12): 실습 저장소 `recommender`를 `model`(공유 패키지) / `ml_train` / `ml_serving`으로 나누면서, 모델 원형(`EmbModel`, `AdditiveModel`, `MeanModel`, `MFModel`, 교재 클래스 그대로 — `get_model_data`·`from_model_data`·`predict_by_userid`·`get_user_vec`·`get_item_vecs` 포함)을 `recommender/model`로 옮겼다. 원형 검증: 저장·복원 출력 차이 0, `predict_by_userid`와 쌍별 `call` 차이 2e-7, 벡터 내적 순위 = 예측 순위, mlapp 로더로 읽은 pkl의 내적 차이 1e-8. 노트북은 `sys.path`에 `recommender`를 넣고 import 한다. 의존 방향은 `ml_train` → `model` ← `ml_serving` 이고, 실험 노트북도 `model`만 의존한다. 서빙 코드를 import 하지 않는다는 원칙은 그대로.
- 검증 (2026-12-12): 노트북 클래스와 `mlapp/ml_api/ml` 클래스에 같은 가중치를 넣으면 출력이 같다 (학습 전 차이 0, SGD 2 epoch 후 최대 1e-6).

## 미결 사항

- today·모델 상태의 저장 위치 (ml_api 레플리카 여러 개일 때)
- 모델 버전 체계를 MLflow Model Registry 로 교체
- 영화 벡터 세트 보존 정책
- 학습 루틴 (컨버전 이후 진행, 기존 학습 노트북 보유)
