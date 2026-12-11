from fastapi import Request

from movie_api.srv.movie import MovieService
from movie_api.srv.movie_distance import MovieDistanceService
from movie_api.srv.user import UserService
from state import TodayState


def get_engine(request: Request):
    return request.app.state.engine


def get_ml_handler(request: Request):
    return request.app.state.ml_handler


def get_today_state(request: Request) -> TodayState:
    return request.app.state.today_state


def get_movie_srv(request: Request) -> MovieService:
    return request.app.state.movie_srv


def get_movie_dist_srv(request: Request) -> MovieDistanceService:
    return request.app.state.movie_dist_srv


def get_user_srv(request: Request) -> UserService:
    return request.app.state.user_srv
