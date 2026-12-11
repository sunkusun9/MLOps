"""
Cluster Resource 모듈

클러스터 전체 설정 및 상태 관리 API
today 는 web 프로세스(today_state)가 갖고, 변경 시 gRPC SetToday 로 ml_api 에 전달한다 (원본: Redis Pub/Sub).
"""
import logging

from fastapi import APIRouter, Depends, HTTPException, Query

from dependencies import get_engine, get_ml_handler, get_today_state
from schemas import ClusterPutResponse, ClusterStatus
from state import TodayState
from util import get_row

router = APIRouter(tags=["Cluster Management"])
logger = logging.getLogger("ClusterResource")


def set_cluster_today(engine, today_state: TodayState, ml_handler, today: str, skip_validation: bool = False) -> dict:
    """
    Today 값을 변경합니다

    today_state.value 를 바꾸고 ml_api 에 SetToday 를 보낸다 (ml_api 는 영화 벡터를 비동기 재빌드).

    Args:
        engine: SQLAlchemy 엔진
        today_state: 공유 TodayState 홀더
        ml_handler: ml_api gRPC 클라이언트
        today: 설정할 날짜 (YYYY-MM-DD 형식)
        skip_validation: 날짜 범위 검증 생략 여부 (기본값: False)

    Returns:
        dict: {'success': bool, 'today': str, 'message': str} 또는 에러 정보
    """
    try:
        if not skip_validation:
            m_range = get_row(
                engine,
                "SELECT to_char(max(statdate), 'yyyy-mm-dd') as max_stat_day, to_char(min(statdate), 'yyyy-mm-dd') as min_stat_day FROM movie_stat"
            )

            if today < m_range['min_stat_day'] or today > m_range['max_stat_day']:
                logger.warning(f"Invalid today value: {today}. Valid range: {m_range['min_stat_day']} ~ {m_range['max_stat_day']}")
                return {
                    'success': False,
                    'error': f"today 값은 {m_range['min_stat_day']}와 {m_range['max_stat_day']} 사이여야 합니다.",
                    'min_stat_day': m_range['min_stat_day'],
                    'max_stat_day': m_range['max_stat_day']
                }

        old_today = today_state.value
        today_state.value = today
        logger.info(f"Updated today from {old_today} to {today}")
        try:
            ml_msg = ml_handler.rebuild_candi(today).message
        except Exception as e:
            logger.warning(f"ml_api SetToday failed: {e}")
            ml_msg = f'ml_api 반영 실패: {e}'

        return {
            'success': True,
            'today': today,
            'message': f'today가 성공적으로 변경되었습니다. ({ml_msg})'
        }

    except Exception as e:
        logger.error(f"Error in set_cluster_today: {e}")
        return {
            'success': False,
            'error': f'Internal error: {str(e)}'
        }


@router.get(
    "/cluster",
    response_model=ClusterStatus,
    operation_id="cluster_get",
    summary="클러스터의 현재 상태 정보를 반환합니다.",
    description=(
        "클러스터 전체의 today 설정값과 영화 통계 데이터의 범위를 조회합니다. "
        "ml_api 의 모델 상태와 기준 날짜도 함께 반환합니다."
    ),
)
def get_cluster_status(
    engine=Depends(get_engine),
    ml_handler=Depends(get_ml_handler),
    today_state: TodayState = Depends(get_today_state),
):
    try:
        m_range = get_row(
            engine,
            "SELECT to_char(max(statdate), 'yyyy-mm-dd') as max_stat_day, to_char(min(statdate), 'yyyy-mm-dd') as min_stat_day FROM movie_stat"
        )

        ml_info = {'candi': None, 'candi_model_list': [], 'status': None, 'ml_api_today': None}
        try:
            st = ml_handler.status()
            ml_info.update(
                candi=st.current_model or None, candi_model_list=list(st.available_models),
                status=st.status, ml_api_today=st.today,
            )
        except Exception as e:
            logger.warning(f"ml_api status failed: {e}")

        return {
            'today': today_state.value,
            'today_source': 'local',
            'max_stat_day': m_range['max_stat_day'],
            'min_stat_day': m_range['min_stat_day'],
            'ml_models': ml_info
        }

    except Exception as e:
        logger.error(f"Error in GET /api/v1/cluster: {str(e)}")
        raise HTTPException(status_code=500, detail={'error': 'Internal server error'})


@router.put(
    "/cluster",
    response_model=ClusterPutResponse,
    operation_id="cluster_put",
    summary="클러스터 전체의 기준 날짜를 설정합니다.",
    description=(
        "쿼리 파라미터를 통해 today 값을 전달받아 클러스터 전체에 적용합니다. "
        "web 의 today_state 를 바꾸고 ml_api 에 SetToday 로 전달합니다. "
        "today 값은 영화 통계 데이터의 범위(min_stat_day ~ max_stat_day) 내에 있어야 합니다."
    ),
)
def put_cluster_today(
    today: str = Query(..., description="설정할 기준 날짜 (YYYY-MM-DD 형식)"),
    engine=Depends(get_engine),
    ml_handler=Depends(get_ml_handler),
    today_state: TodayState = Depends(get_today_state),
):
    try:
        result = set_cluster_today(engine, today_state, ml_handler, today, skip_validation=False)

        if result['success']:
            return result

        if 'min_stat_day' in result:
            raise HTTPException(status_code=400, detail=result)
        raise HTTPException(status_code=500, detail=result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in PUT /api/v1/cluster: {str(e)}")
        raise HTTPException(status_code=500, detail={'error': 'Internal server error'})
