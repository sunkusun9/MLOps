# recommender

MLOps 수업 실습 저장소: 영화 추천 모델의 학습과 서빙.

| 폴더 | 역할 | 단계 |
|---|---|---|
| [`model/`](model/) | 학습과 서빙이 함께 쓰는 모델 패키지 (모델 클래스, pkl 저장·로드 형식) | S2 |
| [`ml_train/`](ml_train/) | 학습 루틴과 학습 이미지: train 으로 학습 → test 로 평가 → pkl → MLflow 등록 | S2~S3 |
| [`ml_serving/`](ml_serving/) | 서빙(gRPC ml_api)과 서빙 이미지: `@champion` pkl 을 넣어 빌드 | S4 |

의존 방향: `ml_train` → `model` ← `ml_serving`. `ml_train` 과 `ml_serving` 은 서로 의존하지 않는다.
두 쪽 사이의 약속은 `model` 패키지와 그것이 정하는 pkl 형식뿐이다.
