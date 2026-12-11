# MLModelStatusApi

All URIs are relative to *http://localhost*

|Method | HTTP request | Description|
|------------- | ------------- | -------------|
|[**mlModelStatusModelTypeGet**](#mlmodelstatusmodeltypeget) | **GET** /api/v1/ml-model-status/{model_type} | ML 모델의 반영 상태를 모니터링합니다|

# **mlModelStatusModelTypeGet**
> MLModelStatusResponse mlModelStatusModelTypeGet()

ml_api 의 현재 모델, 로드 상태, 모델 버전, 서비스 중인 영화 벡터 세트를 조회합니다.

### Example

```typescript
import {
    MLModelStatusApi,
    Configuration
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new MLModelStatusApi(configuration);

let modelType: string; //모델 타입 (candi) (default to undefined)

const { status, data } = await apiInstance.mlModelStatusModelTypeGet(
    modelType
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **modelType** | [**string**] | 모델 타입 (candi) | defaults to undefined|


### Return type

**MLModelStatusResponse**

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

