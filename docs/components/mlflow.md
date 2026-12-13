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

## S1 실험 기록 (2026-12-11, `modeling/01_mf_experiment.ipynb` → 2026-12-12 `01_create_dataset` + `02_mf_experiment`로 분리)

- 실험 `rcmd-mf`, run `mf-r32-e5` (ba5212bdb962…). `~/python312` (TF 2.20 GPU, RTX 2060): epoch당 학습 약 30초, 노트북 전체 3분 20초.
- 학습 곡선: epoch마다 `train_rmse`, `valid_rmse`를 `step=epoch`로 기록하면 UI의 Model metrics에 그래프가 그려진다. 배치 손실은 `train_loss_running`으로 100 step마다 기록.
- 그림(`log_figure`), 표(`log_table`), pkl(`log_artifact`), 데이터셋 계보(`log_input`)를 함께 남긴다.
- **`mlflow.data.from_pandas(source="postgres:...")` 는 실패한다**: 알려진 형식이 아닌 source 문자열은 `Could not find a source information resolver` 오류. source를 빼고, 데이터 출처는 tag로 남김. 오류가 나면 run이 FAILED로 남으므로 지워야 한다.

## 데이터 스냅샷 run (2026-12-12, D11)

- 실험 `rcmd-data`, run `snapshot-20230912-235849`: `data/train.parquet` 25.9MB (2,763,832건), `data/test.parquet` 1.0MB (92,192건). 태그 `data.t_end`, `data.n_ratings`로 검색.
- 생성 7.1초(DB 조회 포함), 재사용 시 train 다운로드+읽기 0.2초. 노트북 전체 101초 (TF 2.22, RTX 4070, epoch당 약 13초).
- 스냅샷 기반 결과가 DB 직접 조회 결과와 같다 (valid_train/valid digest `ad87e299`/`f027b49a` 동일, epoch별 RMSE 동일).

발견 사항 (교안 반영 후보)

1. **Experiment 단위 artifact는 없다.** artifact는 run에 속한다 → 공유 데이터는 데이터 전용 run에 둔다.
2. **`log_input` 의 Dataset은 데이터를 저장하지 않는다.** source를 안 주면 source는 `code`(노트북 이름)뿐이라 나중에 데이터를 다시 받을 수 없다.
3. **Dataset source로 `mlflow-artifacts:/…`, `runs:/…` URI 를 쓸 수 없다** (`Could not find a source information resolver`). 서버의 artifact 다운로드 URL을 `HTTPDatasetSource`로 넘긴다: `{tracking_uri}/api/2.0/mlflow-artifacts/artifacts/<exp>/<run>/artifacts/<path>`. URL에 서버 주소가 박히므로 주소가 바뀌면 깨진다 → 학습 run에 `data_run_id` 태그를 함께 남긴다.
4. **Dataset은 `(experiment_id, name, digest)` 가 기본키라 같은 데이터는 한 번만 저장되고, run마다 `inputs` 연결 행만 늘어난다.** 대신 **처음 기록한 source가 고정**된다: 같은 데이터를 다른 source로 다시 기록해도 source는 바뀌지 않는다. (이 환경의 `rcmd-mf` valid_train/valid 는 이전 run이 먼저 기록해서 source가 `code`로 남아 있다.)
