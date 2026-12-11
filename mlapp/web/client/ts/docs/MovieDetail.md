# MovieDetail


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**movie_id** | **number** |  | [default to undefined]
**movie_title** | **string** |  | [default to undefined]
**original_language** | **string** |  | [optional] [default to undefined]
**original_title** | **string** |  | [optional] [default to undefined]
**poster_path** | **string** |  | [optional] [default to undefined]
**overview** | **string** |  | [optional] [default to undefined]
**release_date** | **string** |  | [optional] [default to undefined]
**runtime** | **number** |  | [optional] [default to undefined]
**tagline** | **string** |  | [optional] [default to undefined]
**imdb_id** | **string** |  | [optional] [default to undefined]
**adult** | **string** |  | [optional] [default to undefined]
**useyn** | **string** |  | [optional] [default to undefined]
**regtime** | **string** |  | [optional] [default to undefined]
**genres** | [**Array&lt;Genre&gt;**](Genre.md) |  | [optional] [default to undefined]
**series** | [**SeriesInfo**](SeriesInfo.md) |  | [optional] [default to undefined]

## Example

```typescript
import { MovieDetail } from 'standalone_api_ts';

const instance: MovieDetail = {
    movie_id,
    movie_title,
    original_language,
    original_title,
    poster_path,
    overview,
    release_date,
    runtime,
    tagline,
    imdb_id,
    adult,
    useyn,
    regtime,
    genres,
    series,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
