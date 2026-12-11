# DeploymentStatus


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**status** | **string** | no_model, loading, deployed, error 중 하나 | [default to undefined]
**message** | **string** |  | [default to undefined]
**progress** | **string** | 0/1 또는 1/1 | [default to undefined]

## Example

```typescript
import { DeploymentStatus } from 'standalone_api_ts';

const instance: DeploymentStatus = {
    status,
    message,
    progress,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
