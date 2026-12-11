"""pgvector 기반 영화 벡터 인덱스. 원본 ml_api 의 ScaNN 인덱스(Candi.build)를 대체한다.

- 세트 = (모델명, 모델 버전, 기준일). 메타는 item_emb_set, 벡터는 세트별 테이블 item_emb_<set_id>.
  모델마다 벡터 차원이 달라 한 테이블에 모을 수 없어 세트별 테이블로 둔다.
- 같은 세트가 이미 ready 면 다시 만들지 않는다 (재기동·다른 레플리카가 재사용).
- 검색은 내적 최대(ScaNN 'dot_product' 와 동일) → pgvector 음의 내적 연산자 <#>.
"""
import logging
import time
import zlib

import numpy as np
from psycopg_pool import ConnectionPool

logger = logging.getLogger("item_index")


def _vec(v) -> str:
    return "[" + ",".join(f"{x:.7g}" for x in np.asarray(v, dtype=np.float32).ravel()) + "]"


class ItemIndex:
    def __init__(self, database_url: str):
        # autocommit: 트랜잭션은 conn.transaction() 블록으로만 연다 (풀 반환 시 암묵 롤백 방지)
        self.pool = ConnectionPool(database_url, min_size=1, max_size=10, open=True,
                                   kwargs={"autocommit": True})

    def close(self):
        self.pool.close()

    def today_from_db(self) -> str | None:
        with self.pool.connection() as conn:
            row = conn.execute("SELECT to_char(max(statdate), 'YYYY-MM-DD') FROM movie_stat").fetchone()
        return row[0] if row else None

    def ensure_set(self, model_name: str, model_version: str, base_date: str, movie_ids, mat) -> int:
        """세트가 ready 면 그 set_id, 아니면 테이블을 만들어 적재하고 set_id 반환."""
        key = f"{model_name}:{model_version}:{base_date}"
        with self.pool.connection() as conn:
            # 같은 세트를 여러 프로세스가 동시에 만들지 않도록 (레플리카 대비)
            conn.execute("SELECT pg_advisory_lock(%s)", (zlib.crc32(key.encode()),))
            try:
                row = conn.execute(
                    "SELECT set_id, status FROM item_emb_set "
                    "WHERE model_name=%s AND model_version=%s AND base_date=%s",
                    (model_name, model_version, base_date),
                ).fetchone()
                if row and row[1] == "ready":
                    logger.info(f"item_emb_set 재사용: {key} → set_id={row[0]}")
                    return row[0]
                return self._build(conn, row[0] if row else None, model_name, model_version, base_date,
                                   np.asarray(movie_ids), np.asarray(mat, dtype=np.float32))
            finally:
                conn.execute("SELECT pg_advisory_unlock(%s)", (zlib.crc32(key.encode()),))

    def _build(self, conn, set_id, model_name, model_version, base_date, movie_ids, mat) -> int:
        t0 = time.time()
        dim = mat.shape[1]
        with conn.transaction():
            if set_id is None:
                set_id = conn.execute(
                    "INSERT INTO item_emb_set (model_name, model_version, base_date, dim, status) "
                    "VALUES (%s, %s, %s, %s, 'building') RETURNING set_id",
                    (model_name, model_version, base_date, dim),
                ).fetchone()[0]
            else:
                conn.execute("UPDATE item_emb_set SET status='building', dim=%s WHERE set_id=%s", (dim, set_id))
        table = f"item_emb_{set_id}"
        try:
            with conn.transaction():
                conn.execute(f"DROP TABLE IF EXISTS {table}")
                conn.execute(f"CREATE TABLE {table} (movie_id integer PRIMARY KEY, emb vector({dim}) NOT NULL)")
                with conn.cursor().copy(f"COPY {table} (movie_id, emb) FROM STDIN") as cp:
                    for mid, v in zip(movie_ids, mat):
                        cp.write_row((int(mid), _vec(v)))
                conn.execute("SET LOCAL maintenance_work_mem = '256MB'")
                conn.execute(f"CREATE INDEX ON {table} USING hnsw (emb vector_ip_ops)")
                conn.execute("UPDATE item_emb_set SET status='ready', n_items=%s WHERE set_id=%s",
                             (len(movie_ids), set_id))
        except Exception:
            conn.execute("UPDATE item_emb_set SET status='failed' WHERE set_id=%s", (set_id,))
            raise
        logger.info(f"item_emb_set 생성: set_id={set_id} {model_name}/{model_version}/{base_date} "
                    f"items={len(movie_ids)} dim={dim} ({time.time() - t0:.1f}s)")
        return set_id

    def search(self, set_id: int, user_vec, k: int) -> tuple[list[int], list[float]]:
        """내적이 큰 순으로 k개 (movie_ids, scores)."""
        with self.pool.connection() as conn, conn.transaction():
            # ef_search 는 반환 후보 수의 상한(최대 1000). 기본 40이면 LIMIT 1000 을 채우지 못한다.
            conn.execute(f"SET LOCAL hnsw.ef_search = {min(max(k, 40), 1000)}")
            rows = conn.execute(
                f"SELECT movie_id, -(emb <#> %s::vector) FROM item_emb_{int(set_id)} "
                f"ORDER BY emb <#> %s::vector LIMIT %s",
                (_vec(user_vec), _vec(user_vec), k),
            ).fetchall()
        return [r[0] for r in rows], [float(r[1]) for r in rows]
