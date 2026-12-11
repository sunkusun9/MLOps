# MovieListBody


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**user_context_b64** | **string** | base64로 인코딩된 사용자 컨텍스트 JSON. 디코딩하면 다음 구조를 가짐: {\&quot;user_id\&quot;: int, \&quot;prev_rated_id\&quot;: [int, ...], \&quot;prev_rating\&quot;: [float, ...], \&quot;prev_rated_ts\&quot;: [int, ...], \&quot;prev_view_id\&quot;: [int, ...], \&quot;prev_view_ts\&quot;: [int, ...]} | [optional] [default to undefined]

## Example

```typescript
import { MovieListBody } from 'standalone_api_ts';

const instance: MovieListBody = {
    user_context_b64,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
