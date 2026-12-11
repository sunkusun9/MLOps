-- RcmdMovie Data Store 스키마 (PostgreSQL + pgvector)
-- 원본: ref_app 의 Oracle 테이블 7개 + Qdrant 컬렉션(movie_emb_kr)
-- 적용: psql -d recsys -f schema.sql   (load_data.py 가 자동 적용)

CREATE EXTENSION IF NOT EXISTS vector;

-- 장르 (genre_id = TMDB genre id: drift 로 영화가 추가돼도 id가 안정적)
CREATE TABLE IF NOT EXISTS genre (
    genre_id  integer PRIMARY KEY,
    genre     varchar(50) NOT NULL,
    useyn     char(1) NOT NULL DEFAULT 'Y',
    regtime   timestamp NOT NULL DEFAULT now()
);

-- 시리즈 (series_id = TMDB collection id)
CREATE TABLE IF NOT EXISTS series (
    series_id     integer PRIMARY KEY,
    series_title  varchar(300) NOT NULL,
    useyn         char(1) NOT NULL DEFAULT 'Y',
    regtime       timestamp NOT NULL DEFAULT now()
);

-- 영화 (movie_id = MovieLens movieId). 원본은 series 없음을 0으로 표시 → NULL
CREATE TABLE IF NOT EXISTS movie (
    movie_id           integer PRIMARY KEY,
    movie_title        varchar(1000),
    original_language  varchar(8),
    original_title     varchar(1000),
    poster_path        varchar(100),
    overview           text,
    series_id          integer REFERENCES series(series_id),
    release_date       date,
    runtime            integer,
    tagline            varchar(1000),
    imdb_id            varchar(20),
    adult              char(1),
    useyn              char(1) NOT NULL DEFAULT 'Y',  -- TMDB 정보가 없는 영화는 'N'
    regtime            timestamp NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS movie_release_date_idx ON movie (release_date);
CREATE INDEX IF NOT EXISTS movie_series_idx ON movie (series_id);

CREATE TABLE IF NOT EXISTS movie_genre (
    movie_id  integer NOT NULL REFERENCES movie(movie_id),
    genre_id  integer NOT NULL REFERENCES genre(genre_id),
    regtime   timestamp NOT NULL DEFAULT now(),
    PRIMARY KEY (movie_id, genre_id)
);
CREATE INDEX IF NOT EXISTS movie_genre_genre_idx ON movie_genre (genre_id);

-- 사용자 (원본 mv_user 는 1% 샘플 293명 → 전체 사용자)
CREATE TABLE IF NOT EXISTS mv_user (
    user_id  integer PRIMARY KEY,
    regtime  timestamp NOT NULL DEFAULT now()
);

-- 평점. 원본 PK(movie_id, user_id, seq) 의 seq 는 항상 1이고 앱에서 쓰지 않아 제거.
-- regtime: 평가 시각 (UTC, MovieLens timestamp)
CREATE TABLE IF NOT EXISTS rating (
    user_id   integer NOT NULL,
    movie_id  integer NOT NULL REFERENCES movie(movie_id),
    rating    numeric(2,1) NOT NULL,
    regtime   timestamp NOT NULL,
    PRIMARY KEY (user_id, movie_id)
);
CREATE INDEX IF NOT EXISTS rating_user_time_idx ON rating (user_id, regtime DESC);
CREATE INDEX IF NOT EXISTS rating_time_idx ON rating (regtime);

-- 영화별 일 단위 평점 통계. 앱의 today = max(statdate)
CREATE TABLE IF NOT EXISTS movie_stat (
    movie_id      integer NOT NULL,
    statdate      date NOT NULL,
    rating_sum    numeric(10,1) NOT NULL,
    rating_count  integer NOT NULL,
    regtime       timestamp NOT NULL DEFAULT now(),
    PRIMARY KEY (movie_id, statdate)
);
CREATE INDEX IF NOT EXISTS movie_stat_date_idx ON movie_stat (statdate);

-- 콘텐츠 임베딩 (원본 Qdrant movie_emb_kr, TMDB 텍스트 임베딩 1536차원)
-- halfvec: 저장·인덱스 절반, recall 손실 미미 (docs/components/database.md 실측)
CREATE TABLE IF NOT EXISTS movie_content_emb (
    movie_id  integer PRIMARY KEY REFERENCES movie(movie_id),
    emb       halfvec(1536) NOT NULL
);
-- HNSW 인덱스는 적재 후 생성 (load_data.py)

-- 추천 모델의 아이템(영화) 임베딩 세트 메타. 원본 ml_api 의 ScaNN 인덱스를 대체.
-- 세트 = (모델, 모델 버전, 기준일). 모델마다 차원이 달라 세트별 테이블 item_emb_<set_id> 에 저장.
CREATE TABLE IF NOT EXISTS item_emb_set (
    set_id         serial PRIMARY KEY,
    model_name     varchar(50) NOT NULL,
    model_version  varchar(64) NOT NULL,
    base_date      date NOT NULL,          -- today (영화 벡터가 개봉 후 경과일에 의존)
    dim            integer NOT NULL,
    n_items        integer,
    status         varchar(16) NOT NULL,   -- building / ready / failed
    created_at     timestamptz NOT NULL DEFAULT now(),
    UNIQUE (model_name, model_version, base_date)
);
