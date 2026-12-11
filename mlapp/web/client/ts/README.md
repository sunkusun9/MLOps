## standalone_api_ts@1.0.0

This generator creates TypeScript/JavaScript client that utilizes [axios](https://github.com/axios/axios). The generated Node module can be used in the following environments:

Environment
* Node.js
* Webpack
* Browserify

Language level
* ES5 - you must have a Promises/A+ library installed
* ES6

Module system
* CommonJS
* ES6 module system

It can be used in both TypeScript and JavaScript. In TypeScript, the definition will be automatically resolved via `package.json`. ([Reference](https://www.typescriptlang.org/docs/handbook/declaration-files/consumption.html))

### Building

To build and compile the typescript sources to javascript use:
```
npm install
npm run build
```

### Publishing

First build the package then run `npm publish`

### Consuming

navigate to the folder of your consuming project and run one of the following commands.

_published:_

```
npm install standalone_api_ts@1.0.0 --save
```

_unPublished (not recommended):_

```
npm install PATH_TO_GENERATED_PACKAGE --save
```

### Documentation for API Endpoints

All URIs are relative to *http://localhost*

Class | Method | HTTP request | Description
------------ | ------------- | ------------- | -------------
*ClusterManagementApi* | [**clusterGet**](docs/ClusterManagementApi.md#clusterget) | **GET** /api/v1/cluster | 클러스터의 현재 상태 정보를 반환합니다.
*ClusterManagementApi* | [**clusterPut**](docs/ClusterManagementApi.md#clusterput) | **PUT** /api/v1/cluster | 클러스터 전체의 기준 날짜를 설정합니다.
*HealthApi* | [**healthHealthGet**](docs/HealthApi.md#healthhealthget) | **GET** /health | 헬스체크
*MLModelControlApi* | [**mlModelModelTypeDelete**](docs/MLModelControlApi.md#mlmodelmodeltypedelete) | **DELETE** /api/v1/ml-model/{model_type} | 모델을 언로드합니다.
*MLModelControlApi* | [**mlModelModelTypeGet**](docs/MLModelControlApi.md#mlmodelmodeltypeget) | **GET** /api/v1/ml-model/{model_type} | 현재 활성화된 모델을 조회합니다.
*MLModelControlApi* | [**mlModelModelTypePut**](docs/MLModelControlApi.md#mlmodelmodeltypeput) | **PUT** /api/v1/ml-model/{model_type} | 모델을 변경합니다.
*MLModelStatusApi* | [**mlModelStatusModelTypeGet**](docs/MLModelStatusApi.md#mlmodelstatusmodeltypeget) | **GET** /api/v1/ml-model-status/{model_type} | ML 모델의 반영 상태를 모니터링합니다
*MovieApi* | [**movieGet**](docs/MovieApi.md#movieget) | **GET** /api/v1/movie | 영화 목록을 가져옵니다.
*MovieApi* | [**moviePost**](docs/MovieApi.md#moviepost) | **POST** /api/v1/movie | 사용자 컨텍스트 기반 영화 목록 조회
*MovieDistanceApi* | [**movieMovieIdDistancePost**](docs/MovieDistanceApi.md#moviemovieiddistancepost) | **POST** /api/v1/movie/{movie_id}/distance | 영화 간 벡터 거리를 계산합니다.
*MovieDistanceApi* | [**movieMovieIdNearestGet**](docs/MovieDistanceApi.md#moviemovieidnearestget) | **GET** /api/v1/movie/{movie_id}/nearest | 콘텐츠 기반 유사 영화 검색
*MovieInfoApi* | [**movieInfoMovieIdGet**](docs/MovieInfoApi.md#movieinfomovieidget) | **GET** /api/v1/movie/info/{movie_id} | 영화 상세 정보 조회
*MovieInfoApi* | [**movieInfoPost**](docs/MovieInfoApi.md#movieinfopost) | **POST** /api/v1/movie/info | 여러 영화 정보 일괄 조회
*UserApi* | [**userRecentGet**](docs/UserApi.md#userrecentget) | **GET** /api/v1/user/recent | 최근 활동이 많은 사용자 목록 조회
*UserApi* | [**userUserIdRecentMoviesGet**](docs/UserApi.md#useruseridrecentmoviesget) | **GET** /api/v1/user/{user_id}/recent_movies | 사용자의 최근 평점을 매긴 영화 목록 조회


### Documentation For Models

 - [ActiveUser](docs/ActiveUser.md)
 - [ClusterPutResponse](docs/ClusterPutResponse.md)
 - [ClusterStatus](docs/ClusterStatus.md)
 - [DeploymentStatus](docs/DeploymentStatus.md)
 - [Genre](docs/Genre.md)
 - [HTTPValidationError](docs/HTTPValidationError.md)
 - [LocationInner](docs/LocationInner.md)
 - [MLModelActionResponse](docs/MLModelActionResponse.md)
 - [MLModelChangeBody](docs/MLModelChangeBody.md)
 - [MLModelInfo](docs/MLModelInfo.md)
 - [MLModelStatusResponse](docs/MLModelStatusResponse.md)
 - [MLModelsInfo](docs/MLModelsInfo.md)
 - [MovieDetail](docs/MovieDetail.md)
 - [MovieDistanceBody](docs/MovieDistanceBody.md)
 - [MovieDistanceResponse](docs/MovieDistanceResponse.md)
 - [MovieInfo](docs/MovieInfo.md)
 - [MovieInfoListBody](docs/MovieInfoListBody.md)
 - [MovieListBody](docs/MovieListBody.md)
 - [OngoingOperation](docs/OngoingOperation.md)
 - [SeriesInfo](docs/SeriesInfo.md)
 - [SimilarMoviesResponse](docs/SimilarMoviesResponse.md)
 - [UserRecentMovie](docs/UserRecentMovie.md)
 - [ValidationError](docs/ValidationError.md)


<a id="documentation-for-authorization"></a>
## Documentation For Authorization

Endpoints do not require authorization.

