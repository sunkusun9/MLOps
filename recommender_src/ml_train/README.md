# ml_train

학습 루틴과 학습 이미지 (S2~S3).

- 입력: MLflow 데이터 스냅샷 run(`rcmd-data`)의 train / test, S1 에서 고른 설정(params)
- 처리: train 전체로 학습 → test 로 평가 → pkl 저장 → MLflow 모델 등록, 게이트 통과 시 `@champion`
- 산출물: Training 이미지 (태그 = 커밋), MLflow 모델 버전

모델 클래스는 `model` 패키지를 import 한다.
