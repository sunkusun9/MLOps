"""
ML Model Resource 모듈

ML 모델 변경/언로드 제어 API
/api/v1/ml-model/{model_type} 엔드포인트
/api/v1/ml-model-status/{model_type} 엔드포인트

원본(standalone)은 MLHandler 를 직접 호출했다. 여기서는 gRPC ml_api 의 관리 RPC
(LoadModel/UnloadModel/GetModelStatus)를 호출한다. 모델은 하나이며 model_type 은 'candi' 만 허용한다.
LoadModel 은 비동기다: 요청 후 /ml-model-status 로 loading → deployed 를 확인한다.
"""
import logging

import grpc
from fastapi import APIRouter, Body, Depends, HTTPException, Path

from dependencies import get_ml_handler
from schemas import MLModelActionResponse, MLModelChangeBody, MLModelInfo, MLModelStatusResponse

router = APIRouter()
logger = logging.getLogger("MLModelResource")

MODEL_TYPES = ('candi',)


def _validate_model_type(model_type: str):
    if model_type not in MODEL_TYPES:
        raise HTTPException(status_code=400, detail={'error': 'model_type must be "candi" (단일 모델)'})


def _ml_api_error(e: Exception, where: str) -> HTTPException:
    if isinstance(e, grpc.RpcError):
        logger.error(f"{where}: ml_api unavailable: {e.code()} {e.details()}")
        return HTTPException(status_code=503, detail={'error': f'ml_api 연결 실패: {e.code().name}'})
    logger.error(f"{where}: {e}")
    return HTTPException(status_code=500, detail={'error': f'Internal server error: {e}'})


@router.get(
    "/ml-model/{model_type}",
    response_model=MLModelInfo,
    tags=["ML Model Control"],
    operation_id="ml_model_model_type_get",
    summary="현재 활성화된 모델을 조회합니다.",
)
def get_ml_model(
    model_type: str = Path(..., description="모델 타입 (candi)"),
    ml_handler=Depends(get_ml_handler),
):
    _validate_model_type(model_type)
    try:
        return {'model_type': model_type, 'model_name': ml_handler.get_current_model(model_type) or None}
    except Exception as e:
        raise _ml_api_error(e, f"GET /ml-model/{model_type}")


@router.put(
    "/ml-model/{model_type}",
    response_model=MLModelActionResponse,
    tags=["ML Model Control"],
    operation_id="ml_model_model_type_put",
    summary="모델을 변경합니다.",
    description="ml_api 에 모델 로드를 요청합니다 (비동기). 기존 모델은 ml_api 가 언로드합니다.",
)
def put_ml_model(
    model_type: str = Path(..., description="모델 타입 (candi)"),
    body: MLModelChangeBody = Body(...),
    ml_handler=Depends(get_ml_handler),
):
    _validate_model_type(model_type)
    try:
        r = ml_handler.load_model(model_type, body.model_name)
        return {'success': True, 'message': r.message}
    except ValueError as e:
        raise HTTPException(status_code=400, detail={'error': str(e)})
    except Exception as e:
        raise _ml_api_error(e, f"PUT /ml-model/{model_type}")


@router.delete(
    "/ml-model/{model_type}",
    response_model=MLModelActionResponse,
    tags=["ML Model Control"],
    operation_id="ml_model_model_type_delete",
    summary="모델을 언로드합니다.",
)
def delete_ml_model(
    model_type: str = Path(..., description="모델 타입 (candi)"),
    ml_handler=Depends(get_ml_handler),
):
    _validate_model_type(model_type)
    try:
        r = ml_handler.unload_model(model_type)
        return {'success': True, 'message': r.message}
    except ValueError as e:
        raise HTTPException(status_code=400, detail={'error': str(e)})
    except Exception as e:
        raise _ml_api_error(e, f"DELETE /ml-model/{model_type}")


_DEPLOYMENT = {
    'none': ('no_model', '활성화된 모델이 없습니다.', '0/1'),
    'loading': ('loading', '모델을 로딩중 입니다.', '0/1'),
    'loaded': ('deployed', '모델이 로드되었습니다.', '1/1'),
    'error': ('error', '모델 로드에 실패했습니다.', '0/1'),
}


@router.get(
    "/ml-model-status/{model_type}",
    response_model=MLModelStatusResponse,
    tags=["ML Model Status"],
    operation_id="ml_model_status_model_type_get",
    summary="ML 모델의 반영 상태를 모니터링합니다",
    description="ml_api 의 현재 모델, 로드 상태, 모델 버전, 서비스 중인 영화 벡터 세트를 조회합니다.",
)
def get_ml_model_status(
    model_type: str = Path(..., description="모델 타입 (candi)"),
    ml_handler=Depends(get_ml_handler),
):
    _validate_model_type(model_type)
    try:
        st = ml_handler.status()
    except Exception as e:
        raise _ml_api_error(e, f"GET /ml-model-status/{model_type}")
    status, default_msg, progress = _DEPLOYMENT.get(st.status, ('error', st.status, '0/1'))
    return {
        'model_type': model_type,
        'current_model': st.current_model or None,
        'model_version': st.model_version or None,
        'item_emb_set_id': st.item_emb_set_id or None,
        'deployment_status': {'status': status, 'message': st.message or default_msg, 'progress': progress},
        'ongoing_operation': {'operation': 'change' if st.status == 'loading' else 'N/A',
                              'target_model': st.current_model or None},
        'servers': {},
        'server_type': 'grpc',
        'total_servers': 1,
    }
