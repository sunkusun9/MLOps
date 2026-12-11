import logging

import util

# 원본: Qdrant movie_emb_kr 컬렉션 retrieve + query_points, scipy cdist(cosine)
# 변경: pgvector movie_content_emb (halfvec(1536), HNSW cosine). 거리 계산도 DB에서 <=> (코사인 거리)

similar_qry = """
SELECT e.movie_id
FROM movie_content_emb e
WHERE e.movie_id <> :movie_id
ORDER BY e.emb <=> (SELECT emb FROM movie_content_emb WHERE movie_id = :movie_id)
LIMIT :num
"""

distance_qry = """
SELECT e.movie_id, e.emb <=> (SELECT emb FROM movie_content_emb WHERE movie_id = :base_movie_id) AS distance
FROM movie_content_emb e
WHERE e.movie_id IN :movie_ids
ORDER BY distance
"""


class MovieDistanceService:
    def __init__(self, engine):
        """
        영화 간 거리 계산 서비스 초기화

        Args:
            engine: SQLAlchemy 엔진 (pgvector movie_content_emb)
        """
        self.engine = engine
        self.logger = logging.getLogger("MovieDistanceService")
        self.logger.info("MovieDistanceService 초기화 완료")

    def get_similar_movies(self, movie_id, num=10):
        """
        movie_id에 대해 유사한(거리가 가까운) movie_id 리스트를 반환

        Args:
            movie_id (int): 기준 영화 ID
            num (int): 반환할 영화 개수

        Returns:
            list: 유사한 movie_id 리스트 (거리 순). 기준 영화 임베딩이 없으면 []
        """
        try:
            rows = util.get_rows(self.engine, similar_qry, {'movie_id': int(movie_id), 'num': int(num)})
            return [r['movie_id'] for r in rows]
        except Exception as e:
            self.logger.error(f"유사 영화 검색 중 오류: {str(e)}")
            return []

    def get_movie_distances(self, base_movie_id, movie_ids):
        """
        기준 movie_id와 movie_id 리스트의 코사인 거리를 계산하여 오름차순 정렬

        Args:
            base_movie_id (int): 기준 영화 ID
            movie_ids (list): 거리를 계산할 영화 ID 리스트

        Returns:
            list: (movie_id, distance) 튜플 리스트, 거리 오름차순 정렬 (유사도 높은 순)
        """
        try:
            if not movie_ids:
                return []
            rows = util.get_rows(
                self.engine, distance_qry,
                {'base_movie_id': int(base_movie_id), 'movie_ids': [int(m) for m in movie_ids if int(m) != int(base_movie_id)]},
            )
            # 기준 영화 임베딩이 없으면 distance 가 NULL
            return [(int(r['movie_id']), float(r['distance'])) for r in rows if r['distance'] is not None]
        except Exception as e:
            self.logger.error(f"영화 거리 계산 중 오류: {str(e)}")
            return []
