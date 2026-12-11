# MovieDistanceApi

All URIs are relative to *http://localhost*

|Method | HTTP request | Description|
|------------- | ------------- | -------------|
|[**movieMovieIdDistancePost**](#moviemovieiddistancepost) | **POST** /api/v1/movie/{movie_id}/distance | 영화 간 벡터 거리를 계산합니다.|
|[**movieMovieIdNearestGet**](#moviemovieidnearestget) | **GET** /api/v1/movie/{movie_id}/nearest | 콘텐츠 기반 유사 영화 검색|

# **movieMovieIdDistancePost**
> MovieDistanceResponse movieMovieIdDistancePost(movieDistanceBody)

기준 영화 ID와 비교할 영화 ID 리스트를 받아서 콘텐츠 기반 벡터 거리를 계산하여 반환합니다. 거리가 클수록 콘텐츠가 다르며, 작을수록 유사합니다.

### Example

```typescript
import {
    MovieDistanceApi,
    Configuration,
    MovieDistanceBody
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new MovieDistanceApi(configuration);

let movieId: number; //기준이 되는 영화 ID (default to undefined)
let movieDistanceBody: MovieDistanceBody; //

const { status, data } = await apiInstance.movieMovieIdDistancePost(
    movieId,
    movieDistanceBody
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **movieDistanceBody** | **MovieDistanceBody**|  | |
| **movieId** | [**number**] | 기준이 되는 영화 ID | defaults to undefined|


### Return type

**MovieDistanceResponse**

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: application/json
 - **Accept**: application/json


### HTTP response details
| Status code | Description | Response headers |
|-------------|-------------|------------------|
|**200** | Successful Response |  -  |
|**422** | Validation Error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **movieMovieIdNearestGet**
> SimilarMoviesResponse movieMovieIdNearestGet()

주어진 영화 ID를 기준으로 콘텐츠 벡터 거리가 가까운 영화들의 ID 리스트를 반환합니다.

### Example

```typescript
import {
    MovieDistanceApi,
    Configuration
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new MovieDistanceApi(configuration);

let movieId: number; //거리 계산 기준이 되는 영화 ID (default to undefined)
let num: number; //반환할 유사 영화 개수 (optional) (default to 10)

const { status, data } = await apiInstance.movieMovieIdNearestGet(
    movieId,
    num
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **movieId** | [**number**] | 거리 계산 기준이 되는 영화 ID | defaults to undefined|
| **num** | [**number**] | 반환할 유사 영화 개수 | (optional) defaults to 10|


### Return type

**SimilarMoviesResponse**

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json


### HTTP response details
| Status code | Description | Response headers |
|-------------|-------------|------------------|
|**200** | Successful Response |  -  |
|**422** | Validation Error |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

