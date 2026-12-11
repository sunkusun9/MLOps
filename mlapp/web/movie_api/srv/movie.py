
import util

movieinfolist_qry = """
SELECT movie_id, movie_title, original_title, poster_path, runtime, adult FROM movie
WHERE movie_id in :movie_ids and useyn = 'Y'
"""

moviedetail_qry = """
SELECT
    m.movie_id, m.movie_title, m.original_language, m.original_title,
    m.poster_path, m.overview, m.series_id, CAST(m.release_date AS timestamp) AS release_date,
    m.runtime, m.tagline, m.imdb_id, m.adult, m.useyn, m.regtime
FROM movie m
WHERE m.movie_id = :movie_id and m.useyn = 'Y'
"""

moviegenres_qry = """
SELECT g.genre_id, g.genre
FROM movie_genre mg
JOIN genre g ON mg.genre_id = g.genre_id
WHERE mg.movie_id = :movie_id AND g.useyn = 'Y'
ORDER BY g.genre
"""

movieseries_qry = """
SELECT series_id, series_title
FROM series
WHERE series_id = :series_id AND useyn = 'Y'
"""

class MovieService():
    def __init__(self, engine):
        self.engine = engine

    def get_movie_list(self, where, order=None, offset=0, fetch=0):
        where_qry, val = util.get_where_qry(where)
        qry = 'SELECT movie_id FROM movie'
        if len(where_qry) > 0:
            qry += " WHERE " + where_qry[0]
        page_qry, page_val = util.get_page_qry(offset, fetch)
        if order is not None:
            qry += ' ORDER BY ' + order
        if len(page_qry) > 0:
            qry += " " + page_qry
            val = {**val, **page_val}
        return util.get_rows(self.engine, qry, val)

    def get_movie_info_list(self, movie_ids):
        info_list = list()
        for i in range(0, len(movie_ids), 50):
            info_list.extend(
                util.get_rows(
                    self.engine,
                    movieinfolist_qry, {'movie_ids': movie_ids[i: (i + 50)]}
                )
            )
        d = {i['movie_id'] : i for i in info_list}
        return [d[i] for i in movie_ids if i in d]

    def get_movie_detail(self, movie_id):
        """
        영화 상세 정보를 장르 정보와 함께 조회

        Args:
            movie_id (int): 영화 ID

        Returns:
            dict: 영화 상세 정보 (장르 리스트 포함) 또는 None
        """
        # 영화 기본 정보 조회
        movie_detail = util.get_row(
            self.engine,
            moviedetail_qry,
            {'movie_id': movie_id}
        )

        if not movie_detail:
            return None

        # 영화 장르 정보 조회
        genres = util.get_rows(
            self.engine,
            moviegenres_qry,
            {'movie_id': movie_id}
        )

        # 장르 정보를 movie_detail에 추가
        movie_detail['genres'] = [
            {
                'genre_id': genre['genre_id'],
                'genre': genre['genre']
            }
            for genre in genres
        ]

        # 시리즈 정보 추가 (series_id가 있고 0이 아닌 경우에만)
        if movie_detail.get('series_id') and movie_detail['series_id'] != 0:
            series_info = util.get_row(
                self.engine,
                movieseries_qry,
                {'series_id': movie_detail['series_id']}
            )

            if series_info:
                movie_detail['series'] = {
                    'series_id': series_info['series_id'],
                    'series_title': series_info['series_title']
                }
            else:
                movie_detail['series'] = None
        else:
            movie_detail['series'] = None
        del movie_detail['series_id']
        return movie_detail
