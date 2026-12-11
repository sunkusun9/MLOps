"""RcmdMovie Data Store 적재 (PostgreSQL + pgvector).

  base  : 스키마 생성 + base 구간(ratings_base) 적재. 최초 1회.
  drift : drift 구간(ratings_drift) 추가 적재. drift 시나리오에서 1회.

입력: data/prepared/*.parquet (data_prep/prepare_ratings.py), data/tmdb_movie_info.pkl, data/tmdb_movie_emb.pkl

사용 (저장소 루트에서):
  uv run --no-project --with polars --with numpy --with "psycopg[binary]" \
      python mlapp/db/load_data.py base [--reset]
  ... python mlapp/db/load_data.py drift

접속: 환경변수 DATABASE_URL (기본 postgresql://mlops:mlops@localhost:5432/recsys)
"""
import argparse
import os
import pickle
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import polars as pl
import psycopg

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
PREP = DATA / "prepared"
SCHEMA = Path(__file__).with_name("schema.sql")
DB_URL = os.getenv("DATABASE_URL", "postgresql://mlops:mlops@localhost:5432/recsys")

TABLES = ["movie_content_emb", "movie_stat", "rating", "mv_user", "movie_genre", "movie", "series", "genre"]


def log(msg: str, t0: float | None = None) -> None:
    print(msg + (f"  ({time.time() - t0:.1f}s)" if t0 else ""), flush=True)


def clean(s):
    """COPY 에서 NUL 문자는 허용되지 않음. 빈 문자열은 NULL."""
    if s is None:
        return None
    s = str(s).replace("\x00", "")
    return s or None


def parse_date(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d").date() if s else None
    except ValueError:
        return None


def load_movies(conn, movie_ids: list[int], info: dict) -> None:
    """영화·장르·시리즈·영화-장르. 이미 있는 행은 건너뛴다 (drift 추가 적재 겸용)."""
    t0 = time.time()
    existing = {r[0] for r in conn.execute("SELECT movie_id FROM movie")}
    new_ids = [m for m in movie_ids if m not in existing]

    genres, series, movies, movie_genres = {}, {}, [], []
    for mid in new_ids:
        v = info.get(mid)
        if v is None:  # TMDB 정보 없음: 평점 FK 때문에 행은 두되 앱에선 숨김
            movies.append((mid, None, None, None, None, None, None, None, None, None, None, None, "N"))
            continue
        col = v.get("belongs_to_collection")
        if col:
            series[col["id"]] = clean(col["name"])
        for g in v.get("genres") or []:
            genres[g["id"]] = clean(g["name"])
            movie_genres.append((mid, g["id"]))
        movies.append((
            mid, clean(v.get("title")), clean(v.get("original_language")), clean(v.get("original_title")),
            clean(v.get("poster_path")), clean(v.get("overview")), col["id"] if col else None,
            parse_date(v.get("release_date")), v.get("runtime") or None, clean(v.get("tagline")),
            clean(v.get("imdb_id")), "Y" if v.get("adult") else "N", "Y",
        ))

    with conn.cursor() as cur:
        cur.executemany("INSERT INTO genre (genre_id, genre) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                        list(genres.items()))
        cur.executemany("INSERT INTO series (series_id, series_title) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                        list(series.items()))
        with cur.copy(
            "COPY movie (movie_id, movie_title, original_language, original_title, poster_path, overview, "
            "series_id, release_date, runtime, tagline, imdb_id, adult, useyn) FROM STDIN"
        ) as cp:
            for row in movies:
                cp.write_row(row)
        with cur.copy("COPY movie_genre (movie_id, genre_id) FROM STDIN") as cp:
            for row in set(movie_genres):
                cp.write_row(row)
    hidden = sum(1 for m in movies if m[-1] == "N")
    log(f"movie +{len(movies):,} (TMDB 정보 없음 useyn='N' {hidden:,}), genre {len(genres)}, "
        f"series {len(series):,}, movie_genre {len(set(movie_genres)):,}", t0)


def load_ratings(conn, ratings: pl.DataFrame) -> None:
    t0 = time.time()
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO mv_user (user_id) SELECT unnest(%s::int[]) ON CONFLICT DO NOTHING",
            (ratings["userId"].unique().to_list(),),
        )
        log(f"mv_user +{cur.rowcount:,}")
        r = ratings.select(
            "userId", "movieId", "rating",
            pl.from_epoch("timestamp", "s").dt.strftime("%Y-%m-%d %H:%M:%S").alias("regtime"),
        )
        with cur.copy("COPY rating (user_id, movie_id, rating, regtime) FROM STDIN") as cp:
            for row in r.iter_rows():
                cp.write_row(row)
    log(f"rating +{ratings.height:,}", t0)


def build_movie_stat(conn, since: datetime | None) -> None:
    t0 = time.time()
    where = "WHERE regtime >= %(since)s" if since else ""
    cur = conn.execute(
        f"""INSERT INTO movie_stat (movie_id, statdate, rating_sum, rating_count)
            SELECT movie_id, regtime::date, sum(rating), count(*) FROM rating {where}
            GROUP BY movie_id, regtime::date""",
        {"since": since.replace(tzinfo=None) if since else None},
    )
    log(f"movie_stat +{cur.rowcount:,}", t0)


def load_content_emb(conn, movie_ids: list[int]) -> None:
    t0 = time.time()
    emb = pickle.load(open(DATA / "tmdb_movie_emb.pkl", "rb"))
    existing = {r[0] for r in conn.execute("SELECT movie_id FROM movie_content_emb")}
    targets = [m for m in movie_ids if m in emb and m not in existing]
    with conn.cursor().copy("COPY movie_content_emb (movie_id, emb) FROM STDIN") as cp:
        for m in targets:
            cp.write_row((m, "[" + ",".join(f"{x:.6g}" for x in emb[m].astype(np.float32)) + "]"))
    log(f"movie_content_emb +{len(targets):,} (임베딩 없는 영화 {len(movie_ids) - len(targets) - len(existing & set(movie_ids)):,})", t0)


def base(conn, reset: bool) -> None:
    conn.execute(SCHEMA.read_text())
    if reset:
        conn.execute("TRUNCATE " + ", ".join(TABLES))
        log("기존 데이터 삭제 (--reset)")
    elif conn.execute("SELECT EXISTS (SELECT 1 FROM rating)").fetchone()[0]:
        raise SystemExit("rating 테이블에 이미 데이터가 있습니다. 다시 적재하려면 --reset")

    info = pickle.load(open(DATA / "tmdb_movie_info.pkl", "rb"))
    movies = pl.read_parquet(PREP / "movies_base.parquet")["movieId"].to_list()
    load_movies(conn, movies, info)
    load_ratings(conn, pl.read_parquet(PREP / "ratings_base.parquet"))
    build_movie_stat(conn, None)
    load_content_emb(conn, movies)
    conn.commit()

    t0 = time.time()
    conn.execute("SET maintenance_work_mem = '2GB'")  # 기본 64MB면 1536차원 HNSW 빌드가 급격히 느려짐
    conn.execute("CREATE INDEX IF NOT EXISTS movie_content_emb_hnsw ON movie_content_emb "
                 "USING hnsw (emb halfvec_cosine_ops)")
    conn.commit()
    log("movie_content_emb HNSW 인덱스", t0)


def drift(conn) -> None:
    ratings = pl.read_parquet(PREP / "ratings_drift.parquet")
    start = datetime.fromtimestamp(ratings["timestamp"].min(), tz=timezone.utc)
    if conn.execute("SELECT EXISTS (SELECT 1 FROM rating WHERE regtime >= %s)",
                    (start.replace(tzinfo=None),)).fetchone()[0]:
        raise SystemExit(f"drift 구간({start:%Y-%m-%d} 이후) 평점이 이미 있습니다.")

    info = pickle.load(open(DATA / "tmdb_movie_info.pkl", "rb"))
    movies = pl.read_parquet(PREP / "movies_drift.parquet")["movieId"].to_list()
    load_movies(conn, movies, info)
    load_ratings(conn, ratings)
    build_movie_stat(conn, start)
    load_content_emb(conn, movies)  # 기존 HNSW 인덱스에 추가 삽입됨
    conn.commit()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("part", choices=["base", "drift"])
    p.add_argument("--reset", action="store_true", help="base: 기존 데이터를 지우고 다시 적재")
    args = p.parse_args()

    t0 = time.time()
    with psycopg.connect(DB_URL) as conn:
        base(conn, args.reset) if args.part == "base" else drift(conn)
        r = conn.execute(
            "SELECT (SELECT count(*) FROM rating), (SELECT count(*) FROM movie), "
            "(SELECT to_char(max(statdate), 'YYYY-MM-DD') FROM movie_stat)"
        ).fetchone()
    log(f"완료: rating {r[0]:,}, movie {r[1]:,}, today(max statdate) {r[2]}", t0)


if __name__ == "__main__":
    main()
