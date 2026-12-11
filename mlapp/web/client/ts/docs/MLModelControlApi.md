# MLModelControlApi

All URIs are relative to *http://localhost*

|Method | HTTP request | Description|
|------------- | ------------- | -------------|
|[**mlModelModelTypeDelete**](#mlmodelmodeltypedelete) | **DELETE** /api/v1/ml-model/{model_type} | 모델을 언로드합니다.|
|[**mlModelModelTypeGet**](#mlmodelmodeltypeget) | **GET** /api/v1/ml-model/{model_type} | 현재 활성화된 모델을 조회합니다.|
|[**mlModelModelTypePut**](#mlmodelmodeltypeput) | **PUT** /api/v1/ml-model/{model_type} | 모델을 변경합니다.|

# **mlModelModelTypeDelete**
> MLModelActionResponse mlModelModelTypeDelete()


### Example

```typescript
import {
    MLModelControlApi,
    Configuration
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new MLModelControlApi(configuration);

let modelType: string; //모델 타입 (candi) (default to undefined)

const { status, data } = await apiInstance.mlModelModelTypeDelete(
    modelType
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **modelType** | [**string**] | 모델 타입 (candi) | defaults to undefined|


### Return type

**MLModelActionResponse**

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

# **mlModelModelTypeGet**
> MLModelInfo mlModelModelTypeGet()


### Example

```typescript
import {
    MLModelControlApi,
    Configuration
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new MLModelControlApi(configuration);

let modelType: string; //모델 타입 (candi) (default to undefined)

const { status, data } = await apiInstance.mlModelModelTypeGet(
    modelType
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **modelType** | [**string**] | 모델 타입 (candi) | defaults to undefined|


### Return type

**MLModelInfo**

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

# **mlModelModelTypePut**
> MLModelActionResponse mlModelModelTypePut(mLModelChangeBody)

ml_api 에 모델 로드를 요청합니다 (비동기). 기존 모델은 ml_api 가 언로드합니다.

### Example

```typescript
import {
    MLModelControlApi,
    Configuration,
    MLModelChangeBody
} from 'standalone_api_ts';

const configuration = new Configuration();
const apiInstance = new MLModelControlApi(configuration);

let modelType: string; //모델 타입 (candi) (default to undefined)
let mLModelChangeBody: MLModelChangeBody; //

const { status, data } = await apiInstance.mlModelModelTypePut(
    modelType,
    mLModelChangeBody
);
```

### Parameters

|Name | Type | Description  | Notes|
|------------- | ------------- | ------------- | -------------|
| **mLModelChangeBody** | **MLModelChangeBody**|  | |
| **modelType** | [**string**] | 모델 타입 (candi) | defaults to undefined|


### Return type

**MLModelActionResponse**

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

