from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


# ---- Movie ----

class MovieInfo(BaseModel):
    movie_id: int = Field(..., description="영화 ID", examples=[862])
    movie_title: str = Field(..., description="영화 제목", examples=["토이 스토리"])
    original_title: Optional[str] = Field(None, description="원제", examples=["Toy Story"])
    poster_path: Optional[str] = Field(None, description="포스터 경로 (TMDB 이미지 경로)")
    runtime: Optional[int] = Field(None, description="상영시간(분)")
    adult: Optional[str] = Field(None, description="성인 여부 (Y/N)")


class Genre(BaseModel):
    genre_id: int
    genre: str


class SeriesInfo(BaseModel):
    series_id: int
    series_title: str


class MovieDetail(BaseModel):
    movie_id: int
    movie_title: str
    original_language: Optional[str] = None
    original_title: Optional[str] = None
    poster_path: Optional[str] = None
    overview: Optional[str] = None
    release_date: Optional[datetime] = None
    runtime: Optional[int] = None
    tagline: Optional[str] = None
    imdb_id: Optional[str] = None
    adult: Optional[str] = None
    useyn: Optional[str] = None
    regtime: Optional[datetime] = None
    genres: List[Genre] = Field(default_factory=list)
    series: Optional[SeriesInfo] = None


class SimilarMoviesResponse(BaseModel):
    movie_ids: List[int] = Field(..., description="거리순으로 정렬된 유사 영화 ID 리스트")


class MovieDistanceBody(BaseModel):
    movie_ids: List[int] = Field(..., min_length=1, description="거리를 계산할 영화 ID 리스트")


class MovieDistanceResponse(BaseModel):
    movie_ids: List[int] = Field(..., description="거리 오름차순으로 정렬된 영화 ID 리스트 (유사도 높은 순)")
    distances: List[float] = Field(..., description="각 영화 ID에 대응하는 거리 값 리스트 (오름차순)")


class MovieInfoListBody(BaseModel):
    movie_ids: List[int] = Field(..., min_length=1, description="조회할 영화 ID 리스트")


class MovieListBody(BaseModel):
    user_context_b64: Optional[str] = Field(
        None,
        description=(
            "base64로 인코딩된 사용자 컨텍스트 JSON. 디코딩하면 다음 구조를 가짐: "
            '{"user_id": int, "prev_rated_id": [int, ...], "prev_rating": [float, ...], '
            '"prev_rated_ts": [int, ...], "prev_view_id": [int, ...], "prev_view_ts": [int, ...]}'
        ),
    )


# ---- User ----

class UserRecentMovie(BaseModel):
    movie_id: int
    rating: float
    regtime: Optional[str] = None


class ActiveUser(BaseModel):
    user_id: int
    rating_count: int


# ---- Cluster ----

class MLModelsInfo(BaseModel):
    candi: Optional[str] = Field(None, description="현재 활성화된 모델 이름 (후보 생성·랭킹 겸용)")
    candi_model_list: List[str] = Field(default_factory=list, description="사용 가능한 모델 목록")
    status: Optional[str] = Field(None, description="ml_api 모델 상태 (none/loading/loaded/error), 연결 실패 시 null")
    ml_api_today: Optional[str] = Field(None, description="ml_api 의 기준 날짜")


class ClusterStatus(BaseModel):
    today: Optional[str] = Field(None, description="클러스터의 현재 기준 날짜", examples=["2023-09-12"])
    today_source: str = Field(..., description="today 값의 출처 ('local': web 프로세스)")
    max_stat_day: Optional[str] = Field(None, description="가장 최신 통계 날짜")
    min_stat_day: Optional[str] = Field(None, description="가장 오래된 통계 날짜")
    ml_models: MLModelsInfo


class ClusterPutResponse(BaseModel):
    success: bool
    today: str
    message: str


# ---- ML Model (gRPC ml_api 관리 RPC) ----

class MLModelInfo(BaseModel):
    model_type: str = Field(..., examples=["candi"])
    model_name: Optional[str] = Field(None, description="현재 활성 모델명 (null이면 모델 없음)")


class MLModelChangeBody(BaseModel):
    model_name: str = Field(..., description="변경할 모델 이름", examples=["mf3"])


class MLModelActionResponse(BaseModel):
    success: bool
    message: str


class OngoingOperation(BaseModel):
    operation: str = Field(..., description="change, unload 또는 N/A")
    target_model: Optional[str] = None


class DeploymentStatus(BaseModel):
    status: str = Field(..., description="no_model, loading, deployed, error 중 하나")
    message: str
    progress: str = Field(..., description="0/1 또는 1/1")


class MLModelStatusResponse(BaseModel):
    model_type: str
    current_model: Optional[str] = None
    model_version: Optional[str] = Field(None, description="모델 버전 (모델 파일 sha256 앞 12자리)")
    item_emb_set_id: Optional[int] = Field(None, description="서비스 중인 pgvector 영화 벡터 세트 ID")
    deployment_status: DeploymentStatus
    ongoing_operation: Optional[OngoingOperation] = None
    servers: Dict[str, Dict[str, str]] = Field(
        default_factory=dict, description="서버 ID별 모델 상태 (원본 main_api 와 형태 통일, 현재 빈 dict)"
    )
    server_type: str = Field("grpc", description="서버 타입 표시")
    total_servers: int = Field(1, description="호환성 유지용")
