import { useNavigate } from 'react-router-dom';
import { Box, Typography, CardMedia, IconButton, CircularProgress } from '@mui/material';
import { ChevronLeft, ChevronRight } from '@mui/icons-material';
import { useRef, useState, useEffect } from 'react';
import { movieApi, encodeUserContext } from '../api/clients';
import { useUserContext } from '../hooks/useUserContext';

type Movie = {
  movie_id: number;
  movie_title: string;
  original_title?: string;
  poster_path?: string;
  runtime?: number;
  adult?: string;
};

type MovieSliderProps = {
  title?: string;
  type?: 'new' | 'series' | 'genre' | 'movie' | 'user';
  seriesId?: number;
  genreId?: number;
  movieId?: number;
  fetchCount?: number;
  currentDate?: string; // 날짜 변경 시 새로고침용
  candiModel?: string | null; // Candi 모델 변경 시 새로고침용
  rankingModel?: string | null; // Ranking 모델 변경 시 새로고침용
};

function MovieItem(movie: Movie) {
  const navigate = useNavigate();

  // 포스터 이미지 URL 생성 (TMDB 이미지 서버 사용)
  const getPosterUrl = (posterPath?: string) => {
    if (!posterPath) {
      return '/placeholder-movie.jpg'; // 기본 이미지
    }
    return `https://image.tmdb.org/t/p/w500${posterPath}`;
  };

  return (
    <Box
      key={movie.movie_id}
      onClick={() => navigate(`/movies/${movie.movie_id}`)}
      sx={{
        flex: {
          xs: '0 0 calc((100% - 2 * 8px) / 3)',  // gap 8px, 3개
          sm: '0 0 calc((100% - 3 * 10px) / 4)', // gap 12px, 4개
          md: '0 0 calc((100% - 4 * 12px) / 5)', // gap 16px, 5개
          lg: '0 0 calc((100% - 5 * 14px) / 6)', // gap 20px, 6개
        },
        flexShrink: 0,
        cursor: 'pointer',
        transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
        '&:hover .poster-image': {
          transform: 'scale(1.08)'
        },
        '&:hover': {
          transform: 'translateY(-8px)',
        },
        '&:hover .movie-overlay': {
          opacity: 1
        }
      }}
    >
      {/* 포스터 이미지 영역 */}
      <Box
        sx={{
          position: 'relative',
          width: '100%',
          // ⬇ 카드 비율 유지 (2:3 예시)
          aspectRatio: '2 / 3',
          borderRadius: 3,
          overflow: 'hidden',
          boxShadow: '0 4px 20px rgba(0, 0, 0, 0.15)',
          backgroundColor: '#1a1a1a', // 빈 공간 배경색
          '&:hover': {
            boxShadow: '0 8px 30px rgba(0, 0, 0, 0.3)'
          }
        }}
      >
        <CardMedia
          component="img"
          className="poster-image"
          image={getPosterUrl(movie.poster_path)}
          alt={movie.movie_title}
          sx={{
            position: 'absolute',
            inset: 0,
            width: '100%',
            height: '100%',
            objectFit: 'contain', // cover에서 contain으로 변경 - 이미지 잘리지 않음
            transition: 'transform 0.3s ease',
            display: 'block'
          }}
          onError={(e) => {
            // 이미지 로드 실패 시 기본 이미지로 대체
            (e.target as HTMLImageElement).src = '/placeholder-movie.jpg';
          }}
        />

        {/* 호버 시 나타나는 오버레이 */}
        <Box
          className="movie-overlay"
          sx={{
            position: 'absolute',
            inset: 0,
            background:
              'linear-gradient(to top, rgba(0, 0, 0, 0.8) 0%, transparent 50%)',
            display: 'flex',
            alignItems: 'flex-end',
            justifyContent: 'center',
            opacity: 0,
            transition: 'opacity 0.3s ease',
            pb: 2,
          }}
        >
          <Typography
            variant="caption"
            sx={{
              color: 'white',
              fontWeight: 500,
              fontSize: { xs: '0.7rem', sm: '0.75rem' },
              textAlign: 'center',
              px: 1
            }}
          >
            자세히 보기
          </Typography>
        </Box>
      </Box>

      {/* 제목 영역 (항상 표시) */}
      <Box
        sx={{
          pt: 1.5,
          px: 0.5,
          textAlign: 'center'
        }}
      >
        <Typography
          variant="subtitle2"
          sx={{
            fontSize: { xs: '0.8rem', sm: '0.85rem', md: '0.9rem' },
            fontWeight: 500,
            lineHeight: 1.4,
            color: '#000000',
            mb: 0.5,
            display: '-webkit-box',
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            overflow: 'hidden',
            minHeight: { xs: '2rem', sm: '2.2rem', md: '2.4rem' },
            wordWrap: 'break-word',
          }}
          title={movie.movie_title}
        >
          {movie.movie_title}
        </Typography>
        {movie.runtime && (
          <Typography
            variant="caption"
            sx={{
              fontSize: { xs: '0.7rem', sm: '0.75rem', md: '0.8rem' },
              color: '#000000',
              display: 'block',
              fontWeight: 500,
            }}
          >
            {movie.runtime}분
          </Typography>
        )}
      </Box>
    </Box>
  );
}

export default function MovieSlider({
  title = "🎬 영화",
  type = 'new',
  seriesId,
  genreId,
  movieId,
  fetchCount = 20,
  currentDate,
  candiModel,
  rankingModel
}: MovieSliderProps) {
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const [movies, setMovies] = useState<Movie[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // 사용자 컨텍스트 가져오기
  const { userContext } = useUserContext();

  const getScrollDistance = () => {
    // 화면 크기에 따라 스크롤 거리 조정
    const width = window.innerWidth;
    if (width < 600) return 240; // xs
    if (width < 900) return 280; // sm
    if (width < 1200) return 320; // md
    if (width < 1536) return 360; // lg
    return 400; // xl
  };

  const scrollLeft = () => {
    if (scrollContainerRef.current) {
      scrollContainerRef.current.scrollBy({
        left: -getScrollDistance(),
        behavior: 'smooth'
      });
    }
  };

  const scrollRight = () => {
    if (scrollContainerRef.current) {
      scrollContainerRef.current.scrollBy({
        left: getScrollDistance(),
        behavior: 'smooth'
      });
    }
  };

  // API에서 영화 데이터 가져오기
  const fetchMovies = async () => {
    try {
      setLoading(true);

      // 사용자 컨텍스트가 있고, 평가 이력이 있으면 개인화 추천 사용
      const hasUserContext = userContext;

      let response;
      if (hasUserContext) {
        console.log('개인화 추천 요청:', { type, userId: userContext.userId, ratedCount: userContext.ratedMovies.length });

        // 사용자 컨텍스트를 base64로 인코딩
        const user_context_b64 = encodeUserContext(userContext);

        // movieApi.moviePost 사용 (movie_api_ts 생성 클라이언트)
        response = await movieApi.moviePost(
          type as any, // type enum
          seriesId,
          genreId,
          movieId,
          fetchCount,
          { user_context_b64 } // POST body
        );
      } else {
        // 사용자 컨텍스트가 없으면 일반 추천
        response = await movieApi.movieGet(type as any, seriesId, genreId, movieId, fetchCount);
      }

      setMovies(response.data || []);
      setError(null);
    } catch (err) {
      console.error('영화 데이터 로딩 실패:', err);
      setError('영화 데이터를 불러오는데 실패했습니다.');
      setMovies([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMovies();
  }, [type, seriesId, genreId, movieId, fetchCount, currentDate, candiModel, rankingModel, userContext]); // 모델 변경 시에도 새로고침

  // 로딩 상태
  if (loading) {
    return (
      <Box sx={{
        padding: { xs: 1, sm: 1.5, md: 2, lg: 2.5, xl: 3 },
        textAlign: 'center'
      }}>
        <Typography variant="h6" gutterBottom sx={{
          fontSize: { xs: '1.1rem', sm: '1.25rem', md: '1.3rem', lg: '1.4rem', xl: '1.5rem' }
        }}>
          {title}
        </Typography>
        <CircularProgress size={40} />
      </Box>
    );
  }

  // 에러 상태
  if (error) {
    return (
      <Box sx={{
        padding: { xs: 1, sm: 1.5, md: 2, lg: 2.5, xl: 3 },
        textAlign: 'center'
      }}>
        <Typography variant="h6" gutterBottom sx={{
          fontSize: { xs: '1.1rem', sm: '1.25rem', md: '1.3rem', lg: '1.4rem', xl: '1.5rem' }
        }}>
          {title}
        </Typography>
        <Typography color="error" variant="body2">
          {error}
        </Typography>
      </Box>
    );
  }

  // 영화가 없으면 아무것도 렌더링하지 않음
  if (!movies || movies.length === 0) {
    return null;
  }

  return (
    <Box
      sx={{
        padding: { xs: 2, sm: 2.5, md: 3, lg: 3.5, xl: 4 },
        position: 'relative',
        maxWidth: { xs: '100vw', sm: '95vw', md: '90vw', lg: '85vw', xl: '80vw' },
        margin: '0 auto',
        overflow: 'hidden',
        background: 'rgba(255, 255, 255, 0.95)',
        backdropFilter: 'blur(10px)',
        borderRadius: 4,
        boxShadow: '0 4px 20px rgba(0, 0, 0, 0.1)',
        mb: { xs: 2, sm: 3, md: 4 }
      }}
    >
      <Typography
        variant="h5"
        gutterBottom
        sx={{
          fontSize: { xs: '1.0rem', sm: '1.2rem', md: '1.35rem', lg: '1.5rem', xl: '1.6rem' },
          fontWeight: 500,
          marginBottom: { xs: 1.5, sm: 2, md: 2.5 },
          color: '#2d3748',
          letterSpacing: '-0.01em'
        }}
      >
        {title}
      </Typography>

      <Box sx={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
        {/* 왼쪽 네비게이션 버튼 */}
        <IconButton
          onClick={scrollLeft}
          sx={{
            position: 'absolute',
            left: { sm: -10, md: -15, lg: -20, xl: -25 },
            top: '50%',
            transform: 'translateY(-50%)',
            zIndex: 10,
            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            color: 'white',
            boxShadow: '0 4px 15px rgba(102, 126, 234, 0.4)',
            '&:hover': {
              background: 'linear-gradient(135deg, #764ba2 0%, #667eea 100%)',
              boxShadow: '0 6px 20px rgba(102, 126, 234, 0.6)',
              transform: 'translateY(-50%) scale(1.05)',
            },
            width: { sm: 44, md: 48, lg: 52, xl: 56 },
            height: { sm: 44, md: 48, lg: 52, xl: 56 },
            display: { xs: 'none', sm: 'flex' },
            transition: 'all 0.3s ease'
          }}
        >
          <ChevronLeft sx={{ fontSize: { sm: 24, md: 28, lg: 32, xl: 36 } }} />
        </IconButton>

        {/* 오른쪽 네비게이션 버튼 */}
        <IconButton
          onClick={scrollRight}
          sx={{
            position: 'absolute',
            right: { sm: -10, md: -15, lg: -20, xl: -25 },
            top: '50%',
            transform: 'translateY(-50%)',
            zIndex: 10,
            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            color: 'white',
            boxShadow: '0 4px 15px rgba(102, 126, 234, 0.4)',
            '&:hover': {
              background: 'linear-gradient(135deg, #764ba2 0%, #667eea 100%)',
              boxShadow: '0 6px 20px rgba(102, 126, 234, 0.6)',
              transform: 'translateY(-50%) scale(1.05)',
            },
            width: { sm: 44, md: 48, lg: 52, xl: 56 },
            height: { sm: 44, md: 48, lg: 52, xl: 56 },
            display: { xs: 'none', sm: 'flex' },
            transition: 'all 0.3s ease'
          }}
        >
          <ChevronRight sx={{ fontSize: { sm: 24, md: 28, lg: 32, xl: 36 } }} />
        </IconButton>

        {/* 영화 슬라이더 컨테이너 */}
        <Box
          ref={scrollContainerRef}
          sx={{
            display: 'flex',
            overflowX: 'auto',
            // ⬇ gap을 반응형 + 크기 비례(clamp)로 설정
            gap: {
              xs: 'clamp(6px, 2vw, 8px)',
              sm: 'clamp(8px, 1.5vw, 10px)',
              md: 'clamp(10px, 1.2vw, 12px)',
              lg: 'clamp(12px, 1vw, 14px)',
            },
            paddingY: { xs: 0.5, sm: 0.75, md: 1, lg: 1.25, xl: 1.5 },
            paddingX: { xs: 1, sm: 1.5, md: 0, lg: 0, xl: 0 },
            marginX: { xs: 0, sm: 6, md: 7, lg: 8, xl: 9 },
            scrollBehavior: 'smooth',
            '&::-webkit-scrollbar': { display: 'none' },
            msOverflowStyle: 'none',
            scrollbarWidth: 'none',
            scrollSnapType: 'x mandatory',
          }}
        >
          {movies.map((movie) => (
            <MovieItem key={movie.movie_id} {...movie} />
          ))}
        </Box>
      </Box>
    </Box>
  );
}