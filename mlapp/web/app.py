"""
RcmdMovie web (원본 ref_app/standalone/app.py 기반)

FastAPI 앱: Movie API + Main API + React 정적 파일 서빙.
원본 대비 변경
- Oracle → PostgreSQL, Qdrant → pgvector (movie_content_emb)
- 프로세스 내 ML(MLHandler, TensorFlow) → gRPC ml_api 호출(MLClient). web 에는 TensorFlow 가 없다.
"""
import argparse
import logging
from contextlib import asynccontextmanager
from pathlib import Path as FilePath

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from util import get_row

import config

from movie_api.srv.user import UserService
from movie_api.res.user import router as user_router
from movie_api.srv.movie import MovieService
from movie_api.srv.movie_distance import MovieDistanceService
from movie_api.res.movie import router as movie_router

# Main API 라우터
from main_api.res.cluster import router as cluster_router
from main_api.res.ml_model import router as ml_model_router

# ML Service gRPC 클라이언트 (원본 MLHandler 대체)
from ml_client import MLClient

from state import TodayState

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("web")

STATIC_DIR = FilePath(__file__).parent / "RcmdMovie" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing web application...")

    logger.info("Connecting to PostgreSQL...")
    engine = config.get_sql_engine()

    today = get_row(
        engine,
        "SELECT to_char(max(statdate), 'yyyy-mm-dd') as max_stat_day FROM movie_stat"
    )['max_stat_day']
    logger.info(f"System date set to: {today}")
    today_state = TodayState(today)

    logger.info(f"Connecting to ml_api ({config.ML_API_ADDR})...")
    ml_handler = MLClient(config.ML_API_ADDR, timeout=config.ML_API_TIMEOUT)
    try:
        # 원본은 Redis today:value 로 맞추던 것을 기동 시 직접 맞춘다 (ml_api 가 없어도 web 은 뜬다)
        ml_today = ml_handler.status().today
        if ml_today != today:
            logger.info(f"Sync ml_api today {ml_today} → {today}")
            ml_handler.rebuild_candi(today)
    except Exception as e:
        logger.warning(f"ml_api not reachable at startup: {e}")

    app.state.engine = engine
    app.state.ml_handler = ml_handler
    app.state.today_state = today_state
    app.state.movie_srv = MovieService(engine)
    app.state.movie_dist_srv = MovieDistanceService(engine)
    app.state.user_srv = UserService(engine, today_state)

    logger.info("Initialization complete!")

    yield

    logger.info("Shutting down gracefully...")
    ml_handler.close()
    engine.dispose()
    logger.info("Shutdown complete.")


app = FastAPI(
    title="RcmdMovie web",
    description="This API provides information.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """detail을 그대로 응답 바디로 사용해 기존 {'error': ...} / {'message': ...} 형태를 유지"""
    content = exc.detail if isinstance(exc.detail, dict) else {'error': str(exc.detail)}
    return JSONResponse(status_code=exc.status_code, content=content)


# API 라우트 등록 (Movie API + Main API, /api/v1 접두사)
app.include_router(movie_router, prefix="/api/v1")
app.include_router(user_router, prefix="/api/v1")
app.include_router(cluster_router, prefix="/api/v1")
app.include_router(ml_model_router, prefix="/api/v1")


@app.get("/health", tags=["Health"], summary="헬스체크")
def health(request: Request):
    """헬스체크 (DB·ml_api 연결 상태 포함)"""
    state = request.app.state
    try:
        get_row(state.engine, "SELECT 1 AS ok")
        db = 'connected'
    except Exception:
        db = 'disconnected'
    try:
        s = state.ml_handler.status()
        ml_api = {'status': 'connected', 'model': s.current_model, 'model_status': s.status, 'today': s.today}
    except Exception:
        ml_api = {'status': 'disconnected'}
    return {
        'status': 'healthy',
        'today': str(state.today_state.value),
        'database': db,
        'ml_api': ml_api,
    }


# Frontend 라우팅 (React 앱 정적 파일 서빙, SPA 라우팅 지원)
@app.get("/", include_in_schema=False)
def index():
    """React 앱 메인 페이지"""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/{full_path:path}", include_in_schema=False)
def static_proxy(full_path: str):
    """React 앱 정적 파일 서빙 (없으면 React Router를 위해 index.html 반환)"""
    file_path = STATIC_DIR / full_path
    if file_path.is_file():
        return FileResponse(file_path)
    return FileResponse(STATIC_DIR / "index.html")


if __name__ == '__main__':
    import uvicorn

    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind')
    parser.add_argument('--port', type=int, default=5001, help='Port to bind')
    parser.add_argument('--debug', action='store_true', default=False, help='Enable debug mode')
    args = parser.parse_args()

    log_level = logging.INFO if args.debug else logging.WARNING
    logging.getLogger().setLevel(log_level)
    logger.info(f"Logging level set to {logging.getLevelName(log_level)}")

    logger.info(f"Starting web server on {args.host}:{args.port}")
    logger.info(f"API documentation: http://{args.host}:{args.port}/docs")
    logger.info(f"Health check: http://{args.host}:{args.port}/health")

    uvicorn.run("app:app", host=args.host, port=args.port, reload=args.debug)
