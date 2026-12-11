# UserApi

All URIs are relative to *http://localhost*

|Method | HTTP request | Description|
|------------- | ------------- | -------------|
|[**userRecentGet**](#userrecentget) | **GET** /api/v1/user/recent | 최근 활동이 많은 사용자 목록 조회|
|[**userUserIdRecentMoviesGet**](#useruseridrecentmoviesget) | **GET** /api/v1/user/{user_id}/recent_movies | 사용자의 최근 평점을 매긴 영화 목록 조회|

# **userRecentGet**
> Array<ActiveUser> userRecentGet()

today를 기준으로 평점을 많이 매긴 사용자 상위 n명을 rating_count 내림차순으로 반환합니다.

### Example

```typescript
import {
    UserApi,
    Configuration
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new UserApi(configuration);

let n: number; //반환할 사용자 수 (최소 1, 최대 500) (optional) (default to 50)

const { status, data } = await apiInstance.userRecentGet(
    n
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **n** | [**number**] | 반환할 사용자 수 (최소 1, 최대 500) | (optional) defaults to 50|


### Return type

**Array<ActiveUser>**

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

# **userUserIdRecentMoviesGet**
> Array<UserRecentMovie> userUserIdRecentMoviesGet()

today를 기준으로 사용자가 최근에 평점을 매긴 영화들의 movie_id, rating, regtime을 최신순으로 반환합니다.

### Example

```typescript
import {
    UserApi,
    Configuration
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new UserApi(configuration);

let userId: number; //사용자 ID (default to undefined)
let n: number; //반환할 영화 개수 (최대 100) (optional) (default to 10)

const { status, data } = await apiInstance.userUserIdRecentMoviesGet(
    userId,
    n
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **userId** | [**number**] | 사용자 ID | defaults to undefined|
| **n** | [**number**] | 반환할 영화 개수 (최대 100) | (optional) defaults to 10|


### Return type

**Array<UserRecentMovie>**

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

