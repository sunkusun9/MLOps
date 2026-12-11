import { useState, useEffect, useCallback, createContext, useContext, ReactNode } from 'react';
import { userApi } from '../api/clients';

export interface RatedMovie {
  movie_id: number;
  rating: number;
  regtime: string;
}

export interface UserContext {
  userId: number;
  ratedMovies: RatedMovie[];  // 최근 평가한 영화 (최대 8개)
  viewHistory: number[];      // 상세 페이지 조회 이력 (최대 8개, movie_id만)
}

interface UserContextValue {
  selectedUserId: number | undefined;
  userContext: UserContext | null;
  isLoadingRecentMovies: boolean;
  selectUser: (userId: number) => void;
  deselectUser: () => void;
  addRatedMovie: (movie: RatedMovie) => void;
  addViewHistory: (movieId: number) => void;
}

const STORAGE_KEY = 'user_context';  // 단일 키 사용
const MAX_ITEMS = 8;

// Context 생성
const UserContextContext = createContext<UserContextValue | undefined>(undefined);

/**
 * UserContextProvider: 전역 상태 관리
 * 하나의 인스턴스만 생성되어 모든 컴포넌트가 공유
 */
export const UserContextProvider = ({ children }: { children: ReactNode }) => {
  console.log("UserContextProvider rendered");

  const [selectedUserId, setSelectedUserId] = useState<number | undefined>(() => {
    // 초기화 시 localStorage에서 로드
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) {
      try {
        const parsed = JSON.parse(stored) as UserContext;
        console.log('localStorage에서 userId 복원:', parsed.userId);
        return parsed.userId;
      } catch (error) {
        console.error('Failed to parse user context:', error);
        return undefined;
      }
    }
    return undefined;
  });

  const [userContext, setUserContext] = useState<UserContext | null>(() => {
    // 초기화 시 localStorage에서 로드
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) {
      try {
        const parsed = JSON.parse(stored) as UserContext;
        console.log('localStorage에서 userContext 복원:', parsed);
        return parsed;
      } catch (error) {
        console.error('Failed to parse user context:', error);
        return null;
      }
    }
    return null;
  });

  // API 호출 로딩 상태
  const [isLoadingRecentMovies, setIsLoadingRecentMovies] = useState(false);

  // userId가 변경될 때 API에서 최근 영화 로드
  useEffect(() => {
    if (!selectedUserId) {
      setIsLoadingRecentMovies(false);
      return;
    }

    // 이미 데이터가 있으면 API 호출 스킵
    if (userContext && userContext.ratedMovies.length > 0) {
      console.log('이미 데이터가 있음, API 호출 스킵');
      return;
    }

    setIsLoadingRecentMovies(true);
    console.log('API에서 최근 영화 로드:', selectedUserId);

    userApi.userUserIdRecentMoviesGet(selectedUserId, 8)
      .then((response) => {
        console.log('User rated movies API response:', response.data);

        setUserContext(prev => {
          if (!prev) return prev;

          const updated = { ...prev };
          updated.ratedMovies = (response.data as any).slice(0, MAX_ITEMS);
          updated.viewHistory = (response.data as any).slice(0, MAX_ITEMS).map((m: any) => m.movie_id);

          localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
          return updated;
        });

        setIsLoadingRecentMovies(false);
      })
      .catch((error) => {
        console.error('Failed to load user rated movies:', error);
        setIsLoadingRecentMovies(false);
      });
  }, [selectedUserId]);

  // userId 변경 함수
  const selectUser = useCallback((userId: number) => {
    console.log('사용자 선택:', userId);
    setSelectedUserId(userId);

    // 새 컨텍스트 생성
    const newContext: UserContext = {
      userId,
      ratedMovies: [],
      viewHistory: []
    };
    setUserContext(newContext);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(newContext));
  }, []);

  // userId 선택 해제 함수
  const deselectUser = useCallback(() => {
    console.log('사용자 선택 해제');
    setSelectedUserId(undefined);
    setUserContext(null);
    setIsLoadingRecentMovies(false);
    localStorage.removeItem(STORAGE_KEY);
  }, []);

  // 평가한 영화 추가
  const addRatedMovie = useCallback((movie: RatedMovie) => {
    setUserContext(prev => {
      if (!prev) return prev;

      const updated = { ...prev };

      // 이미 존재하는 영화는 업데이트
      const existingIndex = updated.ratedMovies.findIndex(
        m => m.movie_id === movie.movie_id
      );

      if (existingIndex >= 0) {
        updated.ratedMovies[existingIndex] = movie;
      } else {
        // 새로운 영화 추가 (최신순으로 앞에 추가)
        updated.ratedMovies.unshift(movie);
        // 최대 8개까지만 유지
        if (updated.ratedMovies.length > MAX_ITEMS) {
          updated.ratedMovies = updated.ratedMovies.slice(0, MAX_ITEMS);
        }
      }
      localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
      return updated;
    });
  }, []);

  // 조회 이력 추가
  const addViewHistory = useCallback((movieId: number) => {
    setUserContext(prev => {
      if (!prev) return prev;

      const updated = { ...prev };

      // 이미 존재하면 제거 (맨 앞으로 이동하기 위해)
      updated.viewHistory = updated.viewHistory.filter(id => id !== movieId);

      // 맨 앞에 추가
      updated.viewHistory.unshift(movieId);

      // 최대 8개까지만 유지
      if (updated.viewHistory.length > MAX_ITEMS) {
        updated.viewHistory = updated.viewHistory.slice(0, MAX_ITEMS);
      }
      localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
      return updated;
    });
  }, []);

  const value: UserContextValue = {
    selectedUserId,
    userContext,
    isLoadingRecentMovies,
    selectUser,
    deselectUser,
    addRatedMovie,
    addViewHistory
  };

  return (
    <UserContextContext.Provider value={value}>
      {children}
    </UserContextContext.Provider>
  );
};

/**
 * useUserContext: Context를 소비하는 커스텀 훅
 * 모든 컴포넌트가 동일한 상태 인스턴스를 공유
 */
export const useUserContext = () => {
  const context = useContext(UserContextContext);
  if (context === undefined) {
    throw new Error('useUserContext must be used within a UserContextProvider');
  }
  return context;
};
