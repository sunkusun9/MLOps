# MovieInfoApi

All URIs are relative to *http://localhost*

|Method | HTTP request | Description|
|------------- | ------------- | -------------|
|[**movieInfoMovieIdGet**](#movieinfomovieidget) | **GET** /api/v1/movie/info/{movie_id} | 영화 상세 정보 조회|
|[**movieInfoPost**](#movieinfopost) | **POST** /api/v1/movie/info | 여러 영화 정보 일괄 조회|

# **movieInfoMovieIdGet**
> MovieDetail movieInfoMovieIdGet()

영화 ID를 받아서 해당 영화의 상세 정보를 장르, 시리즈 정보와 함께 반환합니다.

### Example

```typescript
import {
    MovieInfoApi,
    Configuration
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new MovieInfoApi(configuration);

let movieId: number; //조회할 영화 ID (default to undefined)

const { status, data } = await apiInstance.movieInfoMovieIdGet(
    movieId
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **movieId** | [**number**] | 조회할 영화 ID | defaults to undefined|


### Return type

**MovieDetail**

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

# **movieInfoPost**
> Array<MovieInfo> movieInfoPost(movieInfoListBody)

영화 ID 리스트를 받아서 해당 영화들의 상세 정보를 반환합니다.

### Example

```typescript
import {
    MovieInfoApi,
    Configuration,
    MovieInfoListBody
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new MovieInfoApi(configuration);

let movieInfoListBody: MovieInfoListBody; //

const { status, data } = await apiInstance.movieInfoPost(
    movieInfoListBody
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **movieInfoListBody** | **MovieInfoListBody**|  | |


### Return type

**Array<MovieInfo>**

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

