import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from dependencies import get_user_srv
from schemas import ActiveUser, UserRecentMovie
from movie_api.srv.user import UserService

router = APIRouter(tags=["User"])
logger = logging.getLogger("UserResource")


@router.get(
    "/user/{user_id}/recent_movies",
    response_model=List[UserRecentMovie],
    operation_id="user_user_id_recent_movies_get",
    summary="사용자의 최근 평점을 매긴 영화 목록 조회",
    description="today를 기준으로 사용자가 최근에 평점을 매긴 영화들의 movie_id, rating, regtime을 최신순으로 반환합니다.",
)
def get_user_recent_movies(
    user_id: int = Path(..., description="사용자 ID"),
    n: int = Query(10, ge=1, le=100, description="반환할 영화 개수 (최대 100)"),
    user_srv: UserService = Depends(get_user_srv),
):
    try:
        return user_srv.get_user_recent_movies(user_id, n)

    except ValueError as e:
        logger.error(f"ValueError: {str(e)}")
        raise HTTPException(status_code=400, detail={'message': str(e)})
    except Exception as e:
        logger.error(f"Error in get_user_recent_movies: {str(e)}")
        raise HTTPException(status_code=500, detail={'message': 'Internal server error'})


@router.get(
    "/user/recent",
    response_model=List[ActiveUser],
    operation_id="user_recent_get",
    summary="최근 활동이 많은 사용자 목록 조회",
    description="today를 기준으로 평점을 많이 매긴 사용자 상위 n명을 rating_count 내림차순으로 반환합니다.",
)
def get_active_users(
    n: int = Query(50, ge=1, le=500, description="반환할 사용자 수 (최소 1, 최대 500)"),
    user_srv: UserService = Depends(get_user_srv),
):
    try:
        return user_srv.get_active_users(n)

    except ValueError as e:
        logger.error(f"ValueError: {str(e)}")
        raise HTTPException(status_code=400, detail={'message': str(e)})
    except Exception as e:
        logger.error(f"Error in get_active_users: {str(e)}")
        raise HTTPException(status_code=500, detail={'message': 'Internal server error'})
