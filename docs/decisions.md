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

## 미결 사항

- today·모델 상태의 저장 위치 (ml_api 레플리카 여러 개일 때)
- 모델 버전 체계를 MLflow Model Registry 로 교체
- 영화 벡터 세트 보존 정책
- 학습 루틴 (컨버전 이후 진행, 기존 학습 노트북 보유)
