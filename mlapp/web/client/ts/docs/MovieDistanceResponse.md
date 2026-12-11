# MovieDistanceResponse


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**movie_ids** | **Array&lt;number&gt;** | 거리 오름차순으로 정렬된 영화 ID 리스트 (유사도 높은 순) | [default to undefined]
**distances** | **Array&lt;number&gt;** | 각 영화 ID에 대응하는 거리 값 리스트 (오름차순) | [default to undefined]

## Example

```typescript
import { MovieDistanceResponse } from 'standalone_api_ts';

const instance: MovieDistanceResponse = {
    movie_ids,
    distances,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
