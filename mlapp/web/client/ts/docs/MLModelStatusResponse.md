# MLModelStatusResponse


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**model_type** | **string** |  | [default to undefined]
**current_model** | **string** |  | [optional] [default to undefined]
**model_version** | **string** | 모델 버전 (모델 파일 sha256 앞 12자리) | [optional] [default to undefined]
**item_emb_set_id** | **number** | 서비스 중인 pgvector 영화 벡터 세트 ID | [optional] [default to undefined]
**deployment_status** | [**DeploymentStatus**](DeploymentStatus.md) |  | [default to undefined]
**ongoing_operation** | [**OngoingOperation**](OngoingOperation.md) |  | [optional] [default to undefined]
**servers** | **{ [key: string]: { [key: string]: string; }; }** | 서버 ID별 모델 상태 (원본 main_api 와 형태 통일, 현재 빈 dict) | [optional] [default to undefined]
**server_type** | **string** | 서버 타입 표시 | [optional] [default to 'grpc']
**total_servers** | **number** | 호환성 유지용 | [optional] [default to 1]

## Example

```typescript
import { MLModelStatusResponse } from 'standalone_api_ts';

const instance: MLModelStatusResponse = {
    model_type,
    current_model,
    model_version,
    item_emb_set_id,
    deployment_status,
    ongoing_operation,
    servers,
    server_type,
    total_servers,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
