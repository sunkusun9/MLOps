# ClusterManagementApi

All URIs are relative to *http://localhost*

|Method | HTTP request | Description|
|------------- | ------------- | -------------|
|[**clusterGet**](#clusterget) | **GET** /api/v1/cluster | 클러스터의 현재 상태 정보를 반환합니다.|
|[**clusterPut**](#clusterput) | **PUT** /api/v1/cluster | 클러스터 전체의 기준 날짜를 설정합니다.|

# **clusterGet**
> ClusterStatus clusterGet()

클러스터 전체의 today 설정값과 영화 통계 데이터의 범위를 조회합니다. ml_api 의 모델 상태와 기준 날짜도 함께 반환합니다.

### Example

```typescript
import {
    ClusterManagementApi,
    Configuration
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new ClusterManagementApi(configuration);

const { status, data } = await apiInstance.clusterGet();
```

### Parameters
This endpoint does not have any parameters.


### Return type

**ClusterStatus**

### Authorization

No authorization required

### HTTP request headers

 - **Content-Type**: Not defined
 - **Accept**: application/json


### HTTP response details
| Status code | Description | Response headers |
|-------------|-------------|------------------|
|**200** | Successful Response |  -  |

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

# **clusterPut**
> ClusterPutResponse clusterPut()

쿼리 파라미터를 통해 today 값을 전달받아 클러스터 전체에 적용합니다. web 의 today_state 를 바꾸고 ml_api 에 SetToday 로 전달합니다. today 값은 영화 통계 데이터의 범위(min_stat_day ~ max_stat_day) 내에 있어야 합니다.

### Example

```typescript
import {
    ClusterManagementApi,
    Configuration
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new ClusterManagementApi(configuration);

let today: string; //설정할 기준 날짜 (YYYY-MM-DD 형식) (default to undefined)

const { status, data } = await apiInstance.clusterPut(
    today
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **today** | [**string**] | 설정할 기준 날짜 (YYYY-MM-DD 형식) | defaults to undefined|


### Return type

**ClusterPutResponse**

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

