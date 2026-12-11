"""MovieLens 32M → 실습용 데이터 준비.

- base  : 2021-01-01 ~ 마지막 1개월 전까지의 평점 전부 (필터 없음). DB에 먼저 탑재하고
          Train/Test 는 DB에서 뽑는다.
- drift : 마지막 1개월 평점. drift 시나리오(1회)에서 DB에 추가 탑재한 뒤 다시 Train/Test 를 뽑는다.
- 영화 목록은 각 구간에 등장한 영화를 추린다.

출력 (data/prepared/)
  ratings_base.parquet   userId, movieId, rating, timestamp
  movies_base.parquet    movieId, n_ratings  (base 에 등장한 영화)
  ratings_drift.parquet  userId, movieId, rating, timestamp
  movies_drift.parquet   movieId, n_ratings, is_new  (drift 에 등장한 영화, is_new = base 에 없던 영화)

사용: uv run --no-project --with polars python data_prep/prepare_ratings.py
"""
from datetime import datetime, timezone
from pathlib import Path

import polars as pl

SRC = Path("data/ratings.parquet")
OUT = Path("data/prepared")

BASE_START = datetime(2021, 1, 1, tzinfo=timezone.utc)
DRIFT_START = datetime(2023, 9, 13, tzinfo=timezone.utc)  # 데이터 끝(2023-10-13) 기준 1개월 전


def movies_of(r: pl.DataFrame) -> pl.DataFrame:
    return r.group_by("movieId").agg(n_ratings=pl.len()).sort("movieId")


def summary(name: str, r: pl.DataFrame) -> str:
    ts = pl.from_epoch(r["timestamp"], "s")
    return (f"{name:6s} {r.height:>9,}건  users {r['userId'].n_unique():>6,}  "
            f"movies {r['movieId'].n_unique():>6,}  {ts.min()} ~ {ts.max()}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.parquet"):
        old.unlink()

    t = pl.col("timestamp")
    df = (
        pl.read_parquet(SRC)
        .with_columns(rating=pl.col("rating").cast(pl.Float32))
        .filter(t >= int(BASE_START.timestamp()))
        .sort("timestamp")
    )
    base = df.filter(t < int(DRIFT_START.timestamp()))
    drift = df.filter(t >= int(DRIFT_START.timestamp()))

    movies_base = movies_of(base)
    movies_drift = movies_of(drift).with_columns(
        is_new=~pl.col("movieId").is_in(movies_base["movieId"].implode())
    )

    base.write_parquet(OUT / "ratings_base.parquet")
    movies_base.write_parquet(OUT / "movies_base.parquet")
    drift.write_parquet(OUT / "ratings_drift.parquet")
    movies_drift.write_parquet(OUT / "movies_drift.parquet")

    print(summary("base", base))
    print(summary("drift", drift))
    new = movies_drift.filter("is_new")
    new_users = drift.join(base.select("userId").unique(), on="userId", how="anti")
    print(f"movies_base  {movies_base.height:,}편 (평점 10건 미만 "
          f"{movies_base.filter(pl.col('n_ratings') < 10).height:,}편)")
    print(f"movies_drift {movies_drift.height:,}편, base 에 없던 영화 {new.height:,}편 "
          f"(drift 평점의 {new['n_ratings'].sum() / drift.height:.1%})")
    print(f"drift 평점 중 base 에 없던 사용자 {new_users.height / drift.height:.1%} "
          f"({new_users['userId'].n_unique():,}명)")


if __name__ == "__main__":
    main()
