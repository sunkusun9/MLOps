# ClusterStatus


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**today** | **string** | 클러스터의 현재 기준 날짜 | [optional] [default to undefined]
**today_source** | **string** | today 값의 출처 (\&#39;local\&#39;: web 프로세스) | [default to undefined]
**max_stat_day** | **string** | 가장 최신 통계 날짜 | [optional] [default to undefined]
**min_stat_day** | **string** | 가장 오래된 통계 날짜 | [optional] [default to undefined]
**ml_models** | [**MLModelsInfo**](MLModelsInfo.md) |  | [default to undefined]

## Example

```typescript
import { ClusterStatus } from 'standalone_api_ts';

const instance: ClusterStatus = {
    today,
    today_source,
    max_stat_day,
    min_stat_day,
    ml_models,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
