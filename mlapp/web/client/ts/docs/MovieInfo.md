# MovieInfo


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**movie_id** | **number** | 영화 ID | [default to undefined]
**movie_title** | **string** | 영화 제목 | [default to undefined]
**original_title** | **string** | 원제 | [optional] [default to undefined]
**poster_path** | **string** | 포스터 경로 (TMDB 이미지 경로) | [optional] [default to undefined]
**runtime** | **number** | 상영시간(분) | [optional] [default to undefined]
**adult** | **string** | 성인 여부 (Y/N) | [optional] [default to undefined]

## Example

```typescript
import { MovieInfo } from 'standalone_api_ts';

const instance: MovieInfo = {
    movie_id,
    movie_title,
    original_title,
    poster_path,
    runtime,
    adult,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
