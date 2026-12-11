# MLModelsInfo


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**candi** | **string** | 현재 활성화된 모델 이름 (후보 생성·랭킹 겸용) | [optional] [default to undefined]
**candi_model_list** | **Array&lt;string&gt;** | 사용 가능한 모델 목록 | [optional] [default to undefined]
**status** | **string** | ml_api 모델 상태 (none/loading/loaded/error), 연결 실패 시 null | [optional] [default to undefined]
**ml_api_today** | **string** | ml_api 의 기준 날짜 | [optional] [default to undefined]

## Example

```typescript
import { MLModelsInfo } from 'standalone_api_ts';

const instance: MLModelsInfo = {
    candi,
    candi_model_list,
    status,
    ml_api_today,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
