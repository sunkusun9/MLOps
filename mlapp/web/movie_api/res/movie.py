import base64
import json
import logging
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Path, Query

from dependencies import get_ml_handler, get_movie_dist_srv, get_movie_srv, get_today_state
from schemas import (
    MovieDetail,
    MovieDistanceBody,
    MovieDistanceResponse,
    MovieInfo,
    MovieInfoListBody,
    MovieListBody,
    SimilarMoviesResponse,
)
from movie_api.srv.movie import MovieService
from movie_api.srv.movie_distance import MovieDistanceService
from state import TodayState

router = APIRouter()
logger = logging.getLogger("MovieResource")

NEW_MOVIE_WINDOW = timedelta(days=30)


def _handle_new_movies(movie_srv, today_state, fetch=30, **kwargs):
    """최신 영화 목록 조회"""
    today = datetime.strptime(today_state.value, '%Y-%m-%d')
    where = {
        'and': {
            ('release_date_from', 'release_date >='): today - NEW_MOVIE_WINDOW,
            ('release_date_to', 'release_date <='): today
        }
    }
    return movie_srv.get_movie_list(where, 'release_date DESC', fetch=fetch)


def _handle_series_movies(movie_srv, series_id=None, fetch=30, **kwargs):
    """시리즈별 영화 목록 조회"""
    if series_id is None:
        raise ValueError('series_id is required when type=series')

    where = {
        'and': {
            ('series_id', 'series_id ='): series_id,
            ('useyn', 'useyn ='): 'Y'
        }
    }
    return movie_srv.get_movie_list(where, 'release_date ASC', fetch=fetch)


def _handle_genre_movies(movie_srv, genre_id=None, fetch=30, **kwargs):
    """장르별 영화 목록 조회"""
    if genre_id is None:
        raise ValueError('genre_id is required when type=genre')

    where = {
        'and': {
            ('genre_id', 'movie_id IN (SELECT movie_id FROM movie_genre WHERE genre_id = :genre_id)'): genre_id,
            ('useyn', 'useyn ='): 'Y'
        }
    }
    return movie_srv.get_movie_list(where, 'release_date DESC', fetch=fetch)


def _handle_movie_recommendations(movie_dist_srv, movie_id=None, fetch=30, **kwargs):
    """영화 기반 추천 목록 조회"""
    if movie_id is None:
        raise ValueError('movie_id is required when type=movie')
    if not movie_dist_srv:
        raise ValueError('MovieDistanceService is required for movie recommendations')

    recommended_ids = movie_dist_srv.get_similar_movies(movie_id, fetch)
    if not recommended_ids:
        return []
    return [{'movie_id': mid} for mid in recommended_ids]


def _handle_user_recommendations(ml_handler, user_context=None, fetch=30, **kwargs):
    """사용자 기반 ML 추천 목록 조회 (gRPC ml_api 호출)"""
    if not user_context:
        raise ValueError('user_context is required when type=user')

    user_id = user_context.get('user_id')
    if not user_id:
        raise ValueError('user_id is required in user_context')

    rated = {
        'rated_movie_ids': [int(i) for i in user_context['prev_rated_id']],
        'rated_ratings': [float(i) for i in user_context['prev_rating']],
        'rated_timestamps': [int(i) for i in user_context['prev_rated_ts']]
    }
    view = {
        'view_movie_ids': [int(i) for i in user_context['prev_view_id']],
        'view_timestamps': [int(i) for i in user_context['prev_view_ts']]
    }
    try:
        response = ml_handler.candi_and_ranking(
            user_id=user_id,
            **rated,
            **view,
            n_rcmd=fetch
        )
        recommended_ids = response.get('movie_ids', [])
        if not recommended_ids:
            return []
        return [{'movie_id': mid} for mid in recommended_ids]
    except Exception as e:
        logger.error(f"ML API 호출 중 오류: {str(e)}")
        raise ValueError(f'ML API error: {str(e)}')


TYPE_HANDLERS = {
    'new': _handle_new_movies,
    'series': _handle_series_movies,
    'genre': _handle_genre_movies,
    'movie': _handle_movie_recommendations,
    'user': _handle_user_recommendations,
}


@router.get(
    "/movie",
    response_model=List[MovieInfo],
    tags=["Movie"],
    operation_id="movie_get",
    summary="영화 목록을 가져옵니다.",
    description=(
        "영화 목록을 조회하는 API입니다.\n\n"
        "`type=new`을 설정하면, 추천 시스템 기준일(today) 기준으로 최신 개봉 영화 목록을 가져옵니다.\n"
        "`type=series`와 `series_id`를 설정하면 특정 시리즈의 영화 목록을 가져옵니다.\n"
        "`type=genre`와 `genre_id`를 설정하면 특정 장르의 영화 목록을 가져옵니다.\n"
        "`type=movie`와 `movie_id`를 설정하면 해당 영화와 유사한 영화 목록을 가져옵니다.\n"
        "기본적으로 최근 30편을 반환하며, `fetch` 파라미터를 통해 개수를 조절할 수 있습니다."
    ),
)
def get_movie_list(
    type: Optional[str] = Query(None, description="조회할 영화 종류", json_schema_extra={"enum": ["new", "series", "genre", "movie"]}),
    series_id: Optional[int] = Query(None, description="시리즈 ID (type=series일 때 필수)"),
    genre_id: Optional[int] = Query(None, description="장르 ID (type=genre일 때 필수)"),
    movie_id: Optional[int] = Query(None, description="영화 ID (type=movie일 때 필수)"),
    fetch: int = Query(30, description="가져올 영화 개수"),
    movie_srv: MovieService = Depends(get_movie_srv),
    movie_dist_srv: MovieDistanceService = Depends(get_movie_dist_srv),
    today_state: TodayState = Depends(get_today_state),
):
    try:
        movie_list = []
        if type and type in TYPE_HANDLERS:
            handler = TYPE_HANDLERS[type]
            movie_list = handler(
                fetch=fetch,
                series_id=series_id,
                genre_id=genre_id,
                movie_id=movie_id,
                movie_srv=movie_srv,
                movie_dist_srv=movie_dist_srv,
                today_state=today_state,
            )
            logger.info(f"영화 목록 조회 완료 - type: {type}, fetch: {fetch}, 결과: {len(movie_list)}개")
        elif type:
            logger.warning(f"지원하지 않는 type 요청: {type}")
            raise HTTPException(
                status_code=400,
                detail={'error': f'Unsupported type: {type}. Available types: {list(TYPE_HANDLERS.keys())}'}
            )
        else:
            logger.info("type 파라미터 없이 빈 영화 목록 반환")

        return movie_srv.get_movie_info_list([i['movie_id'] for i in movie_list])

    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"파라미터 오류: {str(e)}")
        raise HTTPException(status_code=400, detail={'error': str(e)})
    except Exception as e:
        logger.error(f"영화 목록 조회 중 오류: {str(e)}")
        raise HTTPException(status_code=500, detail={'error': 'Internal server error'})


@router.post(
    "/movie",
    response_model=List[MovieInfo],
    tags=["Movie"],
    operation_id="movie_post",
    summary="사용자 컨텍스트 기반 영화 목록 조회",
    description=(
        "사용자의 평가 이력과 조회 이력을 포함한 컨텍스트를 base64로 인코딩하여 전달받아 "
        "개인화된 영화 목록을 반환합니다. GET 메서드와 동일한 type 파라미터를 지원하며, "
        "추가로 'user' 타입을 사용할 수 있습니다."
    ),
)
def post_movie_list(
    type: Optional[str] = Query(None, description="조회할 영화 종류", json_schema_extra={"enum": ["new", "series", "genre", "movie", "user"]}),
    series_id: Optional[int] = Query(None, description="시리즈 ID (type=series일 때 필수)"),
    genre_id: Optional[int] = Query(None, description="장르 ID (type=genre일 때 필수)"),
    movie_id: Optional[int] = Query(None, description="영화 ID (type=movie일 때 필수)"),
    fetch: int = Query(30, description="가져올 영화 개수"),
    body: MovieListBody = MovieListBody(),
    movie_srv: MovieService = Depends(get_movie_srv),
    movie_dist_srv: MovieDistanceService = Depends(get_movie_dist_srv),
    ml_handler=Depends(get_ml_handler),
    today_state: TodayState = Depends(get_today_state),
):
    user_context = None
    if body.user_context_b64:
        try:
            user_context_json = base64.b64decode(body.user_context_b64).decode('utf-8')
            user_context = json.loads(user_context_json)
            logger.info(f"user_context 디코딩 성공: user_id={user_context.get('user_id')}")
        except Exception as e:
            logger.error(f"user_context_b64 디코딩 실패: {str(e)}")
            raise HTTPException(status_code=400, detail={'error': 'Failed to decode user_context_b64'})

    try:
        movie_list = []
        if type and type in TYPE_HANDLERS:
            handler = TYPE_HANDLERS[type]
            movie_list = handler(
                fetch=fetch if user_context is None else 100,
                series_id=series_id,
                genre_id=genre_id,
                movie_id=movie_id,
                user_context=user_context,
                movie_srv=movie_srv,
                movie_dist_srv=movie_dist_srv,
                ml_handler=ml_handler,
                today_state=today_state,
            )
            logger.info(f"영화 목록 조회 완료 - type: {type}, fetch: {fetch}, 결과: {len(movie_list)}개")
        elif type:
            logger.warning(f"지원하지 않는 type 요청: {type}")
            raise HTTPException(
                status_code=400,
                detail={'error': f'Unsupported type: {type}. Available types: {list(TYPE_HANDLERS.keys())}'}
            )
        else:
            logger.info("type 파라미터 없이 빈 영화 목록 반환")

        movie_ids = [int(i['movie_id']) for i in movie_list]
        if user_context is not None and type != "user":
            rated = {
                'rated_movie_ids': [int(i) for i in user_context['prev_rated_id']],
                'rated_ratings': [float(i) for i in user_context['prev_rating']],
                'rated_timestamps': [int(i) for i in user_context['prev_rated_ts']]
            }
            view = {
                'view_movie_ids': [int(i) for i in user_context['prev_view_id']],
                'view_timestamps': [int(i) for i in user_context['prev_view_ts']]
            }
            response = ml_handler.ranking(
                user_id=user_context['user_id'],
                movie_ids=movie_ids,
                **rated,
                **view,
            )
            movie_ids = [int(i) for i in response['movie_ids'][:fetch]]
        else:
            movie_ids = movie_ids[:fetch]

        return movie_srv.get_movie_info_list(movie_ids)

    except HTTPException:
        raise
    except ValueError as e:
        logger.error(f"파라미터 오류: {str(e)}")
        raise HTTPException(status_code=400, detail={'error': str(e)})
    except Exception as e:
        logger.error(f"영화 목록 조회 중 오류: {str(e)}")
        raise HTTPException(status_code=500, detail={'error': 'Internal server error'})


@router.get(
    "/movie/{movie_id}/nearest",
    response_model=SimilarMoviesResponse,
    tags=["Movie Distance"],
    operation_id="movie_movie_id_nearest_get",
    summary="콘텐츠 기반 유사 영화 검색",
    description="주어진 영화 ID를 기준으로 콘텐츠 벡터 거리가 가까운 영화들의 ID 리스트를 반환합니다.",
)
def get_movie_nearest(
    movie_id: int = Path(..., description="거리 계산 기준이 되는 영화 ID"),
    num: int = Query(10, ge=1, le=50, description="반환할 유사 영화 개수"),
    movie_dist_srv: MovieDistanceService = Depends(get_movie_dist_srv),
):
    try:
        recommended_ids = movie_dist_srv.get_similar_movies(movie_id, num)

        if not recommended_ids:
            raise HTTPException(
                status_code=404,
                detail={'error': f'movie_id {movie_id}에 대한 유사 영화를 찾을 수 없습니다.'}
            )

        logger.info(f"movie_id {movie_id}에 대해 {len(recommended_ids)}개 유사 영화 검색 완료")
        return {'movie_ids': recommended_ids}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"유사 영화 검색 중 오류 발생: {str(e)}")
        raise HTTPException(status_code=500, detail={'error': '서버 내부 오류가 발생했습니다.'})


@router.post(
    "/movie/{movie_id}/distance",
    response_model=MovieDistanceResponse,
    tags=["Movie Distance"],
    operation_id="movie_movie_id_distance_post",
    summary="영화 간 벡터 거리를 계산합니다.",
    description=(
        "기준 영화 ID와 비교할 영화 ID 리스트를 받아서 콘텐츠 기반 벡터 거리를 계산하여 반환합니다. "
        "거리가 클수록 콘텐츠가 다르며, 작을수록 유사합니다."
    ),
)
def post_movie_distance(
    movie_id: int = Path(..., description="기준이 되는 영화 ID"),
    body: MovieDistanceBody = Body(...),
    movie_dist_srv: MovieDistanceService = Depends(get_movie_dist_srv),
):
    try:
        distances = movie_dist_srv.get_movie_distances(movie_id, body.movie_ids)

        result = {
            'movie_ids': [mid for mid, _ in distances],
            'distances': [dist for _, dist in distances],
        }

        logger.info(f"기준 영화 {movie_id}와 {len(body.movie_ids)}개 영화의 거리 계산 완료")
        return result

    except Exception as e:
        logger.error(f"거리 계산 중 오류 발생: {str(e)}")
        raise HTTPException(status_code=500, detail={'error': '서버 내부 오류가 발생했습니다.'})


@router.post(
    "/movie/info",
    response_model=List[MovieInfo],
    tags=["Movie Info"],
    operation_id="movie_info_post",
    summary="여러 영화 정보 일괄 조회",
    description="영화 ID 리스트를 받아서 해당 영화들의 상세 정보를 반환합니다.",
)
def post_movie_info_list(body: MovieInfoListBody, movie_srv: MovieService = Depends(get_movie_srv)):
    try:
        movie_info_list = movie_srv.get_movie_info_list(body.movie_ids)
        logger.info(f"{len(body.movie_ids)}개 영화 정보 조회 완료, 반환 결과: {len(movie_info_list)}개")
        return movie_info_list

    except Exception as e:
        logger.error(f"영화 정보 조회 중 오류 발생: {str(e)}")
        raise HTTPException(status_code=500, detail={'error': '서버 내부 오류가 발생했습니다.'})


@router.get(
    "/movie/info/{movie_id}",
    response_model=MovieDetail,
    tags=["Movie Info"],
    operation_id="movie_info_movie_id_get",
    summary="영화 상세 정보 조회",
    description="영화 ID를 받아서 해당 영화의 상세 정보를 장르, 시리즈 정보와 함께 반환합니다.",
)
def get_movie_info(movie_id: int = Path(..., description="조회할 영화 ID"), movie_srv: MovieService = Depends(get_movie_srv)):
    try:
        movie_detail = movie_srv.get_movie_detail(movie_id)

        if not movie_detail:
            raise HTTPException(
                status_code=404,
                detail={'error': f'movie_id {movie_id}에 대한 정보를 찾을 수 없습니다.'}
            )

        logger.info(f"영화 상세 정보 조회 완료 - movie_id: {movie_id}")
        return movie_detail

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"영화 상세 정보 조회 중 오류 발생: {str(e)}")
        raise HTTPException(status_code=500, detail={'error': '서버 내부 오류가 발생했습니다.'})
