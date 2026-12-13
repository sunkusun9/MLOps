# ml_serving

추천 서빙(gRPC ml_api)과 서빙 이미지 (S4).

- 입력: MLflow `@champion` 모델의 pkl
- 처리: pkl 을 읽어 영화 벡터를 pgvector 세트로 준비하고, 사용자 벡터로 후보를 검색한다
- 산출물: Serving 이미지 (태그 = 모델 버전 + 커밋) → GitOps 배포

pkl 을 읽는 코드는 `model` 패키지를 import 한다. 학습 코드는 두지 않는다.
