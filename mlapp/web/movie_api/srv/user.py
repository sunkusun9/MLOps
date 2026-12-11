import util

# 사용자의 최근 평점 조회 쿼리 (n개)
user_recent_ratings_qry = """
SELECT r.movie_id, r.rating, r.regtime
FROM rating r
WHERE r.user_id = :user_id
  AND r.regtime <= CAST(:today AS date)
ORDER BY r.regtime DESC
LIMIT :n
"""

# 최근(15일 간) 활동이 많은 사용자 조회 쿼리 (9999999: 이력 없는 신규 사용자 선택지)
active_users_qry = """
(
    SELECT r.user_id, COUNT(*) AS rating_count
    FROM rating r
    WHERE r.regtime >= CAST(:today AS date) - 15 AND r.regtime <= CAST(:today AS date)
    GROUP BY r.user_id
    ORDER BY COUNT(*) DESC
    LIMIT :n
)
UNION ALL
SELECT 9999999 AS user_id, 0 AS rating_count
"""


class UserService:
    def __init__(self, engine, today_state):
        self.engine = engine
        self.today_state = today_state

    def get_user_recent_movies(self, user_id, n=10):
        """
        사용자의 최근 n개의 평점을 매긴 영화 정보를 반환합니다.

        Args:
            user_id (int): 사용자 ID
            n (int): 반환할 최근 평점 개수 (기본값: 10)

        Returns:
            list: movie_id, rating, regtime을 포함하는 딕셔너리 리스트
                  결과가 없으면 빈 리스트 []
        """
        today = self.today_state.value
        if not today:
            raise ValueError("today value is not set in context")

        params = {
            'user_id': user_id,
            'today': today,  # YYYY-MM-DD 형식 문자열
            'n': n
        }

        results = util.get_rows(self.engine, user_recent_ratings_qry, params)

        movies = []
        for result in results:
            regtime = result.get('regtime')

            # timestamp 를 ISO 형식 문자열로 변환
            if regtime:
                if hasattr(regtime, 'isoformat'):
                    regtime = regtime.isoformat()
                else:
                    regtime = str(regtime)

            movies.append({
                'movie_id': result.get('movie_id'),
                'rating': result.get('rating'),
                'regtime': regtime
            })

        return movies

    def get_active_users(self, n=50):
        """
        today 기준으로 평점을 많이 매긴 사용자 상위 n명을 반환합니다.

        Args:
            n (int): 반환할 사용자 수 (기본값: 50, 최소: 1, 최대: 500)

        Returns:
            list: user_id, rating_count를 포함하는 딕셔너리 리스트
                  rating_count 내림차순으로 정렬됨
        """
        today = self.today_state.value
        if not today:
            raise ValueError("today value is not set in context")

        params = {
            'today': today,  # YYYY-MM-DD 형식 문자열
            'n': n
        }

        results = util.get_rows(self.engine, active_users_qry, params)

        users = []
        for result in results:
            users.append({
                'user_id': result.get('user_id'),
                'rating_count': result.get('rating_count')
            })

        return users
