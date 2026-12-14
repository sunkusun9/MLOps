# CLAUDE.md

이 저장소에서 작업할 때 Claude Code가 따라야 할 지침입니다.

## 저장소 목적

MLOps를 연구하고 실험하기 위한 개인 연구 공간입니다.
아이디어와 방향은 저장소 소유자가 정하며, Claude는 그 아이디어를 구현하고 정리하는 도구로 사용됩니다.

## Git 규칙

- **커밋 메시지와 PR 설명에 Claude를 공동 저자(`Co-Authored-By`)로 넣지 않는다.**
- "Generated with Claude Code" 같은 생성 도구 표기도 넣지 않는다.
- 커밋 작성자는 저장소에 설정된 git 사용자 정보를 그대로 사용한다.
- 커밋·푸시는 요청이 있을 때만 한다.

## 작업 방식

- 응답과 문서는 한국어로 작성한다. 코드, 명령어, 기술 용어는 원문을 유지한다.
- 새 구조나 도구를 도입할 때는 이 파일에 반영한다.

## 현재 작업: MLOps 교육과정 커리큘럼 실증

5일 과정(ML 프로젝트·MLflow → Git·Docker → CI·CT/Airflow → Serving·K8s → GitOps/Argo CD)의 환경을 커리큘럼 순서대로 하나씩 세팅하며 검증한다.
실습 과제는 추천 시스템이며, Data Store는 PostgreSQL + pgvector.

- 설계 결정: `docs/decisions.md` (결정을 바꿀 때 지우지 말고 상태를 갱신)
- 문서는 일차가 아니라 **구성 요소별**로 만든다: `docs/components/<요소>.md` (database, mlflow, gitea, docker, airflow, kubernetes, argocd …). 구성, 검증 결과, 발견 사항, 리소스 측정, 교안 반영 후보를 적는다.
- 실증의 목적은 "교안에 반영할 사실"을 찾는 것이다. 막힌 지점, 버전 이슈, 메모리 사용량은 반드시 기록한다.

## 저장소 구조

- `infra/compose.yaml`: 기반 서비스 (postgres `:5432`, mlflow `:5050`, gitea `:3000` / ssh `:2222`). `cd infra && cp .env.example .env && docker compose up -d`
- `data/`: MovieLens 32M 원본·TMDB pkl (git 제외). `data_prep/prepare_ratings.py` → `data/prepared/` (base / drift)
- `mlapp/`: MLOps 적용 대상 앱 (web :5001 + gRPC ml_api :50051). 실행법은 `mlapp/README.md`
- `ref_app/`: 컨버전 원본 (Oracle/Qdrant/Redis 기반). 참고용으로만 보고 수정하지 않는다. git 제외 (자격증명 포함)
- `modeling/`: 모델링 노트북. `01_create_dataset.ipynb` = 학습 데이터 스냅샷 생성(DB 접속), `02_mf_experiment.ipynb` = S1 실험(DB 접속 없음, 최근 스냅샷 사용). 원본 교재 `11.Matrix Factorization2.ipynb` 는 git 제외
  - 학습 데이터는 MLflow 실험 `rcmd-data`의 데이터 전용 run(스냅샷, `data/train.parquet`·`data/test.parquet`)에서 받는다. 키 = DB의 `(max(regtime), count(*))`, 생성은 `01_create_dataset` 만 한다 (D11)
- `docs/`: 결정 기록과 구성 요소별 실증 기록
- `recommender/`: 수업 실습 저장소. Gitea `mlops/recommender`(http://localhost:3000/mlops/recommender.git)의 클론으로 **별도 git 저장소**다 (이 저장소에서는 git 제외). 커밋·푸시는 그 안에서 한다. 구성: `model/`(학습·서빙 공유 모델 패키지, 노트북도 import) / `ml_train/` / `ml_serving/`
- `recommender_src/`: 실습 저장소 `recommender/` 소스의 사본 (이 저장소에서 추적하는 기록용)

## 환경 메모

- 여러 PC(WSL2)에서 작업하며, 모두 NVIDIA GPU 장비다. 사양·저장소 경로는 PC마다 다르므로 여기 고정하지 않는다 (리소스 측정 시 그 PC의 사양을 함께 기록). DB·아티팩트는 Docker named volume에 둔다.
- Gitea 관리자 `mlops`(비밀번호는 `docs/components/gitea.md`). 관리 CLI는 `docker compose exec -u git gitea gitea ...`.
- 포트 5000과 `localhost:5000` registry는 다른 프로젝트가 쓰고 있다. 건드리지 않는다.
- minikube 프로필 `k8s-ops-lab`은 다른 프로젝트 것이다. MLOps 클러스터는 별도 프로필(`mlops`)을 쓴다.
- Python 은 소유자가 잡아 둔 `~/python312` (셸에서 활성화된 VIRTUAL_ENV, Python 3.12, TF 2.22 GPU, MLflow 3.18.1)를 쓴다. 의존성 명세는 루트 `requirements.txt`. GPU는 시스템 CUDA 없이 `tensorflow[and-cuda]`의 pip CUDA 라이브러리로 쓴다 (TF 2.21은 GPU 미인식 버그, `docs/components/python-env.md`). 모델링·앱 모두 여기서 실행. 패키지 설치·업그레이드는 요청이 있을 때만 하고, tensorflow 버전은 건드리지 않는다.
- `mlapp/*/pyproject.toml` 은 이미지 빌드용 의존성 명세다 (`~/.venvs/rcmd-*` uv venv 는 초기 검증에 쓴 것).
- proto 를 바꾸면 `mlapp/gen_proto.sh`, web API 를 바꾸면 web 실행 후 `mlapp/web/client/generate.sh` 로 TS 클라이언트 재생성.
