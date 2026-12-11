# mlapp: RcmdMovie 컨버전 (2026-12-11)

`ref_app/`(standalone web + gRPC ml_api, Oracle/Qdrant/Redis) → `mlapp/`(PostgreSQL + pgvector, Redis 없음).
구조와 실행법은 [mlapp/README.md](../../mlapp/README.md).

## 원본 분석 요약

- `ref_app/standalone`: FastAPI + React. ML은 프로세스 안에서 실행 (`MLHandler` → `MLServiceManager` → 모델별 TF 워커 프로세스 → ScaNN).
- `ref_app/ml_api`: 같은 ML 코어를 gRPC로 서빙. today·모델 load/unload·서버 등록을 Redis pub/sub로 처리.
- DB: `data/config_db.ipynb` — Oracle 7개 테이블(genre, movie_genre, series, movie, movie_stat, mv_user, rating) + Qdrant 컬렉션 2개(movie_emb_kr 사용, series_emb_kr 미사용).
- 원본은 평점을 1% 샘플 사용자(293명)만 적재. 영화 정보는 한국어 TMDB(`movie_info_kr`), 현재 `data/tmdb_movie_info.pkl`은 영어.
- 모델 파일·학습 코드는 ref_app 에 없음 (별도 보유, 학습 루틴은 컨버전 이후 진행).

## Data Store 적재 (base)

| 테이블 | 행 |
|---|---|
| movie | 60,687 (TMDB 정보 없음 785편은 `useyn='N'`) |
| genre / series / movie_genre | 19 / 3,255 / 127,335 |
| mv_user | 20,570 |
| rating | 2,856,024 |
| movie_stat | 1,708,113 (today = 2023-09-12) |
| movie_content_emb | 59,902 (+ HNSW) |

소요 140초 (평점 COPY 31s, 임베딩 COPY 43s, HNSW 50s).

## 검증

합성 모델(실제 사용자·영화 ID, 학습 안 한 가중치, 원본 pickle 형식)로 전 경로를 확인. 추천 결과의 품질은 의미 없음.

- ml_api: 모델 로드(비동기) → 영화 벡터 계산 → pgvector 세트 생성(60,687편, 33차원, 7.9s) → 후보 1000개 17ms / 후보+랭킹 26ms
- today 변경 → 새 세트 생성(8s), 이전 날짜로 되돌리면 기존 세트 재사용(0.2s). 재빌드 중엔 기존 세트로 서비스
- 모델 교체(mf → mf2), 언로드, 잘못된 모델명, 모델 없는 상태의 응답, SIGTERM 정상 종료
- web: 영화 목록(new/genre/series/movie/user), 상세, 정보 일괄, 유사 영화, 거리, 사용자 이력·활성 사용자, cluster 조회·변경(범위 검증), 모델 PUT/DELETE/status
- 콘텐츠 유사 영화(Toy Story): `[78499, 201588, 3114]` — 원본 노트북의 Qdrant 결과와 순서까지 동일
- 프론트: `tsc -b` + `vite build` 통과, web 이 dist 서빙. **브라우저 화면 확인은 아직 안 함**

## 발견 사항 (교안 반영 후보)

1. **Docker `/dev/shm` 64MB와 병렬 인덱스 빌드.** PostgreSQL 병렬 인덱스 빌드는 `maintenance_work_mem` 크기의 공유메모리를 잡는다. 컨테이너 기본 shm 64MB에서 `could not resize shared memory segment ... No space left on device`. → compose `shm_size: 1gb`. K8s 에서는 `/dev/shm` 에 `emptyDir(medium: Memory)` 마운트가 필요해질 것.
2. **FastAPI 0.167은 `Query(enum=...)` 같은 임의 키워드를 받지 않는다** (원본은 0.115 대). → `json_schema_extra={"enum": [...]}` 로 OpenAPI enum 유지.
3. **원본 버그 2건 수정**: `MF2_2.get_user_vec` 이 설정되지 않은 `self.rating_mean` 사용(이력 없는 사용자에서 오류), `util.get_row` 의 `bindparam(expand=True)` 오타와 결과 없음 처리.
4. **원본 ml_service 의 동시 요청 경합**: 공유 응답 큐에서 남의 응답을 꺼내면 다시 넣는 방식 → request_id 별 Future 디스패처로 교체.
5. TF 2.22 / Keras 3.16 에서 원본 모델 코드(mf, mf2 구성·직렬화·추론) 동작 확인. mf2_2·mf3·ns2(MovieInfoModel)는 실제 모델 파일로 확인 필요.
6. `psycopg_pool` 은 반환 시 열린 트랜잭션을 롤백한다 → 풀 연결을 autocommit 으로 두고 `conn.transaction()` 으로만 트랜잭션.

## 알려진 한계 (MLOps 단계에서 다룰 것)

- **today 상태가 프로세스 메모리에 있다.** web 재기동 시 DB max(statdate)로 돌아가고 ml_api 와 맞춘다. ml_api 레플리카가 여럿이면 SetToday 가 한 레플리카에만 간다 → K8s 배포 시 today·모델 상태를 어디에 둘지 결정 필요.
- **모델 버전 = 모델 파일 sha256 앞 12자리.** MLflow Model Registry 연동 시 교체.
- **영화 벡터 세트 정리 없음.** 모델·날짜가 바뀔 때마다 `item_emb_<set_id>` 가 쌓인다 → 보존 정책 필요.
- 워커 프로세스는 요청을 순서대로 처리 → 재빌드(get_item_vecs) 중에는 추론이 그만큼 대기.
- mf·mf2 래퍼는 원본대로 기준일과 무관하게 전체 영화 벡터를 만든다 (개봉 전 영화도 후보에 포함 가능).
