# Gitea

강의장 안에서 쓰는 Git 서비스. 2일차(Git·Docker)의 원격 저장소, 3일차 CI(Gitea Actions), 5일차 GitOps(Argo CD가 바라보는 저장소)에 쓴다.

## 구성

- 이미지: `gitea/gitea:28.4.0` (262MB, rootful 이미지 = 내장 sshd 포함)
- 정의: `infra/compose.yaml` 의 `gitea` 서비스
- 포트: HTTP `3000`, SSH `2222` → 컨테이너 `22` (`.env` 의 `GITEA_HTTP_PORT`, `GITEA_SSH_PORT`)
- DB: 같은 PostgreSQL의 `gitea` DB (→ [database.md](database.md)). 저장소 파일·첨부·Actions 로그는 볼륨 `giteadata` (`/data`)
- 설정: `app.ini` 를 직접 고치지 않고 환경변수 `GITEA__<섹션>__<키>` 로 준다. 컨테이너 기동 시 `/data/gitea/conf/app.ini` 에 반영된다.
- 설치 마법사는 `INSTALL_LOCK=true` 로 건너뛰고, 관리자는 CLI로 만든다. 자가 가입은 막는다(`DISABLE_REGISTRATION`).

## 설치 절차

### 1. 새 환경 (postgres 볼륨이 없을 때)

`infra/postgres/init/01-init.sql` 이 `gitea` DB를 함께 만든다.

```bash
cd infra
cp .env.example .env          # GITEA_HTTP_PORT=3000, GITEA_SSH_PORT=2222 포함
docker compose up -d
```

### 2. 기존 환경 (postgres 가 이미 떠 있을 때)

init 스크립트는 볼륨 최초 생성 시 한 번만 돈다 → `gitea` DB를 직접 만든다.

```bash
cd infra
docker compose exec postgres psql -U mlops -d recsys -c "CREATE DATABASE gitea;"
docker compose up -d gitea
docker compose logs -f gitea  # "Listen: http://0.0.0.0:3000" 이 보이면 기동 완료 (약 2초)
```

### 3. 관리자 계정

```bash
docker compose exec -u git gitea gitea admin user create --admin \
  --username mlops --password mlops1234 --email mlops@example.local \
  --must-change-password=false
```

- **`-u git` 을 빼면 실패한다**: `Gitea is not supposed to be run as root`. `docker compose exec` 기본 사용자가 root이기 때문.
- 수강생 계정도 같은 명령(`--admin` 제외)으로 만든다.

### 4. 사용

- 웹: <http://localhost:3000> (mlops / mlops1234)
- 저장소 생성: 웹 UI 또는 API
  ```bash
  curl -u mlops:mlops1234 -X POST -H 'Content-Type: application/json' \
    http://localhost:3000/api/v1/user/repos -d '{"name":"rcmd","private":false}'
  ```
- HTTP: `git remote add origin http://localhost:3000/mlops/rcmd.git` → push 시 아이디·비밀번호(또는 액세스 토큰)
- SSH: 웹 UI 설정 → SSH 키 등록 후 `git remote add origin ssh://git@localhost:2222/mlops/rcmd.git`

### 정지·초기화 (초기화 명령은 미실행)

```bash
docker compose stop gitea                     # 정지
docker compose rm -sf gitea && docker volume rm mlops_giteadata \
  && docker compose exec postgres psql -U mlops -d recsys -c "DROP DATABASE gitea;" -c "CREATE DATABASE gitea;"   # 완전 초기화
```

## 검증 (2026-12-12)

- 기동 후 DB 마이그레이션 자동 수행, 약 2초 만에 3000 포트 응답
- CLI 관리자 생성 → API로 저장소 생성 → HTTP push → SSH 키 등록(API) → SSH clone 정상
- API가 돌려주는 clone URL이 `http://localhost:3000/...`, `ssh://git@localhost:2222/...` 로 호스트 포트를 반영 (`ROOT_URL`, `SSH_PORT` 설정)
- 검증용 저장소·키는 삭제함. 남은 계정: `mlops`(관리자)

## 발견 사항 (교안 반영 후보)

1. **버전 체계가 바뀌었다: 1.2x → 28.x.** Docker Hub 태그가 `1.27-nightly` 다음 `28.0.0` 부터 이어진다. 기존 자료의 `gitea/gitea:1.2x` 예시와 숫자가 크게 다르므로 교안에 명시. 태그는 `latest` 대신 고정(`28.4.0`).
2. **SSH 포트는 두 개를 맞춰야 한다.** `SSH_LISTEN_PORT`(컨테이너 안 sshd, 22)와 `SSH_PORT`(clone URL에 보일 호스트 포트, 2222). `SSH_PORT`를 안 주면 UI의 clone URL이 `ssh://git@localhost/...`(22번)로 나와 수강생이 그대로 복사하면 실패한다. 호스트 22번은 WSL/리눅스 sshd와 충돌하므로 2222를 쓴다.
3. **`ROOT_URL` 이 clone URL·웹훅·Actions 러너 주소의 기준이다.** 강의장에서 다른 PC가 접속하거나, 컨테이너(K8s의 Argo CD, Actions 러너) 안에서 접근할 때는 `localhost`가 아니라 호스트 IP·서비스 이름이 필요하다 → 3·5일차에서 재검토.
4. **관리 CLI는 `-u git` 으로 실행한다** (root 실행 거부).
5. **CLI 사용자 생성은 비밀번호 최소 길이(기본 8자) 검사를 하지 않는다** (`--password mlops` 도 생성됨). 웹 가입·변경은 검사. 교안 예시는 8자 이상으로.
6. **`INSTALL_LOCK=true` 로 마법사를 건너뛰면 `SECRET_KEY` 가 빈 값으로 남는다** (`INTERNAL_TOKEN`, `JWT_SECRET` 은 자동 생성). 실습에는 문제없지만 운영에서는 `GITEA__security__SECRET_KEY` 를 지정해야 2FA·OAuth 비밀 등이 제대로 암호화된다.
7. 기동 시 `Unable to remove temporary authorized keys file ... authorized_keys.tmp` 경고는 첫 기동에 파일이 없어서 나는 것으로 무시해도 된다.
8. 마법사를 보여주고 싶다면 `INSTALL_LOCK` 을 빼면 된다. 첫 접속 화면에서 DB 정보가 환경변수 값으로 채워져 있다 (DB 연결 개념 설명용).

## 리소스

| 항목 | 값 |
|---|---|
| 이미지 | 262MB |
| 메모리 (유휴, 저장소 1개) | 약 160MB |
| 참고: 같은 시점 mlflow / postgres | 569MB / 79MB |

## 실증 예정

- Gitea Actions 러너(`act_runner`) 구성과 리소스 — 3일차 CI (`actions.ENABLED=true` 는 이미 켜 둠)
- 컨테이너 레지스트리(Gitea Packages)로 이미지 저장 가능 여부 — `localhost:5000` registry 는 다른 프로젝트 것이라 쓰지 않는다
- minikube(`mlops`) 안의 Argo CD에서 Gitea 저장소 접근 주소
