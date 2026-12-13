# Database: PostgreSQL + pgvector

Data Store(추천 데이터·임베딩)와 MLflow backend store를 겸하는 PostgreSQL 인스턴스.

## 구성

- 이미지: `pgvector/pgvector:pg17` (pgvector 확장 내장)
- 정의: `infra/compose.yaml` 의 `postgres` 서비스, 포트 5432, 볼륨 `pgdata`
- 초기화: `infra/postgres/init/01-init.sql` (최초 기동 시 1회)

| DB | 용도 |
|---|---|
| `recsys` | Data Store: 앱(mlapp) 스키마 `mlapp/db/schema.sql` — movie·genre·series·movie_genre·mv_user·rating·movie_stat, 콘텐츠 임베딩 `movie_content_emb`, 모델 영화 벡터 세트 `item_emb_set` + `item_emb_<set_id>` |
| `mlflow` | MLflow backend store (→ [mlflow.md](mlflow.md)) |
| `gitea` | Gitea 메타데이터 (→ [gitea.md](gitea.md)) |

## pgvector

- 확장 버전 1.0.0 (2026-12-11 확인)
- 거리 연산자: `<->` L2, `<=>` 코사인 거리, `<#>` 음의 내적(ASC 정렬 시 내적 큰 순), `<+>` L1
- 인덱스: 없으면 전수(exact) 탐색, `hnsw` / `ivfflat` 생성 시 ANN 탐색
- 검증: 3차원 샘플 벡터로 `<=>`·`<->`·`<#>` 거리 정렬 정상

```sql
CREATE INDEX ON item_emb USING hnsw (embedding vector_cosine_ops);
SELECT item_id FROM item_emb ORDER BY embedding <=> :user_vec LIMIT 10;
```

## 임베딩 버전 관리

pgvector 자체엔 버전 기능이 없다. PostgreSQL 기능으로 구성한다.

- A. 버전별 테이블(`item_emb_vN`) + 활성 버전을 가리키는 view: 차원이 달라도 됨, view 교체로 무중단 전환·롤백
- B. 한 테이블 + `version` 컬럼 필터: 모든 버전 같은 차원

어느 쪽이든 `embedding_version` 메타 테이블(버전, MLflow 모델·버전·run_id, dim, status)을 둔다.

### 필터 + HNSW 실험 (2026-12-11)

4개 버전 × 15,000건, 32차원, `WHERE version='v2' ORDER BY e <=> q LIMIT 100`, `ef_search=40`

| 구성 | 반환 건수 |
|---|---|
| 단일 테이블 + 단일 HNSW, `hnsw.iterative_scan=off` | **10** (post-filter로 누락) |
| 단일 테이블 + 단일 HNSW, `iterative_scan=strict_order` | 100 |
| 버전별 LIST 파티션 + 파티션별 HNSW | 100 (해당 파티션 인덱스만 스캔) |

- **pgvector 1.0.0은 `hnsw.iterative_scan` 기본값이 `strict_order`** (0.8.x는 `off`). 그래서 단일 테이블도 기본 설정에선 결과가 채워진다. 기존 자료의 "필터 시 결과 누락" 설명은 버전에 따라 다르게 나타나므로 교안에 버전 명시 필요.
- iterative scan은 `hnsw.max_scan_tuples`(기본 20,000)에서 멈춘다 → 버전이 쌓여 대상 버전 비중이 작아지면 다시 누락 가능.
- 결론: B 방식을 쓰려면 **버전별 파티션**으로 구성한다. 필터가 파티션 선택으로 바뀌어 누락 위험이 없고, 오래된 버전은 `DETACH`/`DROP PARTITION`으로 정리.
- 참고: `SHOW hnsw.iterative_scan`은 세션에서 vector 라이브러리가 로드되기 전에는 "unrecognized configuration parameter" 오류가 난다.

## 1536차원 임베딩 실측 (2026-12-11)

대상: TMDB 영화 임베딩(1536차원, L2 정규화) 실데이터. 카탈로그 14,253편 / 전체 86,577편. HNSW 기본 파라미터(m=16, ef_construction=64), 코사인.

**차원 제한**: HNSW·IVFFlat 인덱스는 `vector` 최대 2,000차원, `halfvec` 최대 4,000차원 → 1536은 둘 다 가능.

| 대상 | 타입 | maintenance_work_mem | 빌드 시간 | 테이블 | 인덱스 |
|---|---|---|---|---|---|
| 14k | vector | 64MB (기본) | 27.2s | 113MB | 111MB |
| 14k | vector | 2GB | 12.8s | | |
| 14k | halfvec | 2GB | 8.5s | 57MB | 56MB |
| 86k | vector | 2GB | 113.6s | 689MB | 676MB |
| 86k | halfvec | 2GB | 80.9s | 347MB | 338MB |
| 86k | vector | 64MB (기본) | 10분 넘게 걸려 중단 | | |

검색 (14k, 200개 질의, Top-10, ef_search=40)

| 방식 | p50 | p95 | recall@10 |
|---|---|---|---|
| 전수(exact) | 48ms | 53ms | 1.000 |
| HNSW vector | 2.0ms | 2.4ms | 0.984 |
| HNSW halfvec | 2.0ms | 3.0ms | 0.982 |

발견 사항

- **기본 `maintenance_work_mem`(64MB)에서는 1536차원 기준 약 9,750건부터 그래프가 메모리를 넘친다** (`NOTICE: hnsw graph no longer fits into maintenance_work_mem`). 이후 빌드가 급격히 느려진다. 인덱스 빌드 세션에서 `SET maintenance_work_mem='2GB'` 필수. 재학습 파이프라인의 인덱스 빌드 task에 넣을 것.
- 빌드 후 postgres 컨테이너 메모리 약 2.4GB (`maintenance_work_mem`과 캐시). 강의장 메모리 예산에 반영.
- `halfvec`는 저장·인덱스 크기 절반, 빌드 30% 단축, recall 손실 0.002 → 실습엔 halfvec 권장.
- 병렬 빌드(`max_parallel_maintenance_workers=2`)는 14k에서 효과 없음.
- 카탈로그 규모(14k)면 전수 탐색도 48ms → 인덱스 없이도 실습 가능. HNSW는 교체 시간과 지연 비교를 보여주는 용도로 의미.
- **벤치마크 함정**: psycopg3는 같은 SQL을 5번 넘게 실행하면 자동으로 prepare한다(`prepare_threshold=5`). `enable_indexscan=off`로 측정한 뒤 같은 SQL을 다시 쓰면 캐시된 seq scan 계획이 재사용되어 HNSW가 느려 보인다. 측정할 때는 `prepare_threshold=None`.

## shm_size (2026-12-11)

- 컨테이너 기본 `/dev/shm` 64MB에서 병렬 인덱스 빌드가 `could not resize shared memory segment "/PostgreSQL.…" to 1070632704 bytes: No space left on device` 로 실패 (`maintenance_work_mem` 1GB 크기 요청).
- `infra/compose.yaml` 에 `shm_size: 1gb`. K8s 로 옮길 때는 `/dev/shm` 에 메모리 emptyDir 마운트 필요.

## 데이터 적재 실측 (2026-12-12, 32코어/31GB WSL2)

`python data_prep/prepare_ratings.py` → `python mlapp/db/load_data.py base` (`~/python312`)

| 단계 | 결과 | 시간 |
|---|---|---|
| prepare_ratings | base 2,856,024 / drift 91,047건 (`dataset.md` 확정값과 일치) | 0.5s, 메모리 1.3GB |
| movie·genre·series·movie_genre | 60,687 / 19 / 3,255 / 127,335 (TMDB 정보 없음 785편 `useyn='N'`) | 1.9s |
| rating | 2,856,024 | 15.7s |
| movie_stat | 1,708,113 | 5.5s |
| movie_content_emb | 59,902 (임베딩 없는 785편 제외) | 32.2s |
| HNSW 인덱스 (halfvec) | | 20.3s |
| 합계 | `recsys` 1,089MB | 76.4s, 적재 스크립트 메모리 최대 2.0GB (임베딩 pkl 1GB 로딩) |

## 리소스

| 상태 | 메모리 |
|---|---|
| 유휴 | 62MB |
| 기동 직후 (빈 DB) | 34MB |
| base 적재 직후 | 637MB |

## 실증 예정

- 재학습 후 임베딩 교체 시 HNSW 빌드 시간
- 테이블(`item_emb_vN`) + view 전환을 통한 무중단 인덱스 교체
