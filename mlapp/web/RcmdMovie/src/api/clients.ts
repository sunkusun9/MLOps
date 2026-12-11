/**
 * API 클라이언트 Singleton 인스턴스
 *
 * 모든 API 클라이언트를 중앙에서 관리하여:
 * - 불필요한 인스턴스 재생성 방지
 * - URL 변경을 한 곳에서 관리
 * - 일관된 API 호출 패턴 유지
 */

import { MovieApi, UserApi, MovieInfoApi } from 'standalone_api_ts';
import { ClusterManagementApi, MLModelControlApi, MLModelStatusApi } from 'standalone_api_ts';
import { UserContext } from '../hooks/useUserContext';

// API 서버 URL 상수
// FastAPI 전환 이후 OpenAPI 스펙의 paths에 /api/v1이 그대로 포함되므로 basePath에는 넣지 않음
// 빌드 결과는 web(FastAPI)이 같은 오리진에서 서빙하므로 상대 경로("")를 쓴다.
// 다른 주소가 필요하면 VITE_API_BASE_URL 로 지정 (원본은 프로덕션 IP 하드코딩)
export const API_BASE_URLS: string = import.meta.env.VITE_API_BASE_URL
  ?? (import.meta.env.DEV ? "http://localhost:5001" : "");

// Movie API 클라이언트들 (영화 데이터 조회용)
export const movieApi = new MovieApi(undefined, API_BASE_URLS);
export const movieInfoApi = new MovieInfoApi(undefined, API_BASE_URLS);
export const userApi = new UserApi(undefined, API_BASE_URLS);
// export const serviceInfoApi = new ServiceInformationApi(undefined, API_BASE_URLS.MOVIE_API);

// Main API 클라이언트들 (클러스터 관리 및 ML 모델 제어용)
export const clusterApi = new ClusterManagementApi(undefined, API_BASE_URLS);
export const mlModelApi = new MLModelControlApi(undefined, API_BASE_URLS);
export const mlModelStatusApi = new MLModelStatusApi(undefined, API_BASE_URLS);
/**
 * 사용자 컨텍스트를 base64로 인코딩하여 백엔드에 전달하는 유틸리티 함수
 *
 * @param userContext 사용자 컨텍스트 (평가 이력, 조회 이력)
 * @returns base64로 인코딩된 사용자 컨텍스트 문자열
 */
export function encodeUserContext(userContext: UserContext): string {
  // 백엔드가 기대하는 형식으로 변환
  const contextData = {
    user_id: userContext.userId,
    prev_rated_id: userContext.ratedMovies.map(m => m.movie_id),
    prev_rating: userContext.ratedMovies.map(m => m.rating),
    prev_rated_ts: userContext.ratedMovies.map(m => Math.floor(new Date(m.regtime).getTime() / 1000)), // Unix timestamp (seconds)
    prev_view_id: userContext.viewHistory,
    prev_view_ts: userContext.viewHistory.map(() => Math.floor(Date.now() / 1000)) // 조회 시간은 현재 시간으로 (초 단위)
  };

  // JSON -> base64 인코딩
  const jsonString = JSON.stringify(contextData);
  return btoa(jsonString);
}
