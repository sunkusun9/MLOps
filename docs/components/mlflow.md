# MLflow

실험 추적, 산출물(artifact) 관리, Model Registry.

## 구성

- 이미지: `mlops/mlflow:3.18.1` (`infra/mlflow/Dockerfile`, python:3.12-slim 기반, 955MB)
- 정의: `infra/compose.yaml` 의 `mlflow` 서비스, 호스트 포트 5050
- backend store: PostgreSQL `mlflow` DB (→ [database.md](database.md))
- artifact: `--serve-artifacts` (서버 프록시) + 볼륨 `mlartifacts` → 클라이언트는 `mlflow-artifacts:/` URI로 접근, 저장소 자격증명 불필요

## 검증

- 호스트에서 `mlflow-skinny==3.18.1`로 param·metric·artifact 기록 및 다운로드 정상 (2026-12-11)

## 발견 사항 (교안 반영 후보)

1. **MLflow 3.18은 `postgresql://` URI에 psycopg(v3) 드라이버를 사용한다.** `psycopg2-binary`만 설치하면 `ModuleNotFoundError: No module named 'psycopg'`로 서버가 기동하지 않는다. 기존 자료 상당수가 psycopg2를 안내하므로 주의.
2. **기본 설정 메모리 약 2.4GB.** worker 4개 + GenAI 평가용 job 실행기(huey 컨슈머 10여 개, 각 ~240MB)가 함께 뜬다.
   - `MLFLOW_SERVER_ENABLE_JOB_EXECUTION=false` + `--workers 2` → **약 560MB**, 추적·artifact 기능 정상.
   - 강의장 PC 메모리 예산에 직접 영향 → 교안의 서버 실행 명령에 반영.
3. 포트 5000은 macOS AirPlay, Docker registry 기본 포트와 겹치기 쉽다. 5000 외 포트로 안내하는 편이 안전.

## 리소스

| 설정 | 메모리 |
|---|---|
| 기본 (workers 4 + job 실행) | 2.4GB |
| workers 2, job 실행 끔 | 561MB |

## 실증 예정

- Model Registry alias(`@champion`) 기반 등록·조회

## S1 실험 기록 (2026-12-11, `modeling/01_mf_experiment.ipynb`)

- 실험 `rcmd-mf`, run `mf-r32-e5` (ba5212bdb962…). `~/python312` (TF 2.20 GPU, RTX 2060): epoch당 학습 약 30초, 노트북 전체 3분 20초.
- 학습 곡선: epoch마다 `train_rmse`, `valid_rmse`를 `step=epoch`로 기록하면 UI의 Model metrics에 그래프가 그려진다. 배치 손실은 `train_loss_running`으로 100 step마다 기록.
- 그림(`log_figure`), 표(`log_table`), pkl(`log_artifact`), 데이터셋 계보(`log_input`)를 함께 남긴다.
- **`mlflow.data.from_pandas(source="postgres:...")` 는 실패한다**: 알려진 형식이 아닌 source 문자열은 `Could not find a source information resolver` 오류. source를 빼고, 데이터 출처는 tag로 남김. 오류가 나면 run이 FAILED로 남으므로 지워야 한다.
