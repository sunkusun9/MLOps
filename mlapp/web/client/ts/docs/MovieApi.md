# MovieApi

All URIs are relative to *http://localhost*

|Method | HTTP request | Description|
|------------- | ------------- | -------------|
|[**movieGet**](#movieget) | **GET** /api/v1/movie | 영화 목록을 가져옵니다.|
|[**moviePost**](#moviepost) | **POST** /api/v1/movie | 사용자 컨텍스트 기반 영화 목록 조회|

# **movieGet**
> Array<MovieInfo> movieGet()

영화 목록을 조회하는 API입니다.  `type=new`을 설정하면, 추천 시스템 기준일(today) 기준으로 최신 개봉 영화 목록을 가져옵니다. `type=series`와 `series_id`를 설정하면 특정 시리즈의 영화 목록을 가져옵니다. `type=genre`와 `genre_id`를 설정하면 특정 장르의 영화 목록을 가져옵니다. `type=movie`와 `movie_id`를 설정하면 해당 영화와 유사한 영화 목록을 가져옵니다. 기본적으로 최근 30편을 반환하며, `fetch` 파라미터를 통해 개수를 조절할 수 있습니다.

### Example

```typescript
import {
    MovieApi,
    Configuration
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new MovieApi(configuration);

let type: string; //조회할 영화 종류 (optional) (default to undefined)
let seriesId: number; //시리즈 ID (type=series일 때 필수) (optional) (default to undefined)
let genreId: number; //장르 ID (type=genre일 때 필수) (optional) (default to undefined)
let movieId: number; //영화 ID (type=movie일 때 필수) (optional) (default to undefined)
let fetch: number; //가져올 영화 개수 (optional) (default to 30)

const { status, data } = await apiInstance.movieGet(
    type,
    seriesId,
    genreId,
    movieId,
    fetch
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **type** | [**string**] | 조회할 영화 종류 | (optional) defaults to undefined|
| **seriesId** | [**number**] | 시리즈 ID (type&#x3D;series일 때 필수) | (optional) defaults to undefined|
| **genreId** | [**number**] | 장르 ID (type&#x3D;genre일 때 필수) | (optional) defaults to undefined|
| **movieId** | [**number**] | 영화 ID (type&#x3D;movie일 때 필수) | (optional) defaults to undefined|
| **fetch** | [**number**] | 가져올 영화 개수 | (optional) defaults to 30|


### Return type

**Array<MovieInfo>**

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

# **moviePost**
> Array<MovieInfo> moviePost()

사용자의 평가 이력과 조회 이력을 포함한 컨텍스트를 base64로 인코딩하여 전달받아 개인화된 영화 목록을 반환합니다. GET 메서드와 동일한 type 파라미터를 지원하며, 추가로 \'user\' 타입을 사용할 수 있습니다.

### Example

```typescript
import {
    MovieApi,
    Configuration,
    MovieListBody
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new MovieApi(configuration);

let type: string; //조회할 영화 종류 (optional) (default to undefined)
let seriesId: number; //시리즈 ID (type=series일 때 필수) (optional) (default to undefined)
let genreId: number; //장르 ID (type=genre일 때 필수) (optional) (default to undefined)
let movieId: number; //영화 ID (type=movie일 때 필수) (optional) (default to undefined)
let fetch: number; //가져올 영화 개수 (optional) (default to 30)
let movieListBody: MovieListBody; // (optional)

const { status, data } = await apiInstance.moviePost(
    type,
    seriesId,
    genreId,
    movieId,
    fetch,
    movieListBody
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **movieListBody** | **MovieListBody**|  | |
| **type** | [**string**] | 조회할 영화 종류 | (optional) defaults to undefined|
| **seriesId** | [**number**] | 시리즈 ID (type&#x3D;series일 때 필수) | (optional) defaults to undefined|
| **genreId** | [**number**] | 장르 ID (type&#x3D;genre일 때 필수) | (optional) defaults to undefined|
| **movieId** | [**number**] | 영화 ID (type&#x3D;movie일 때 필수) | (optional) defaults to undefined|
| **fetch** | [**number**] | 가져올 영화 개수 | (optional) defaults to 30|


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

