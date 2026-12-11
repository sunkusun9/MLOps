import { useParams, Link } from 'react-router-dom';
import { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardMedia,
  Typography,
  Button,
  Chip,
  CircularProgress,
  Container,
  Rating,
  Paper
} from '@mui/material';
import { movieInfoApi } from '../api/clients';
import MovieSlider from './MovieSlider';
import { useUserContext } from '../hooks/useUserContext';

type MovieParams = {
  id: string;
}

type Genre = {
  genre_id: number;
  genre: string;
};

type Series = {
  series_id: number;
  series_title: string;
};

type MovieDetail = {
  movie_id: number;
  movie_title: string;
  original_title: string;
  original_language: string;
  poster_path?: string;
  overview?: string;
  release_date?: string;
  runtime?: number;
  tagline?: string;
  imdb_id?: string;
  adult: string;
  genres: Genre[];
  series?: Series | null;
};

export default function MovieDetail() {
  const { id } = useParams<MovieParams>();
  const [movie, setMovie] = useState<MovieDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // 사용자 컨텍스트 훅
  const { selectedUserId, userContext, addViewHistory, addRatedMovie } = useUserContext();

  // 현재 영화의 평점 상태
  const [currentRating, setCurrentRating] = useState<number | null>(null);

  // userContext에서 현재 영화의 기존 평점 확인
  useEffect(() => {
    if (movie && userContext) {
      const existingRating = userContext.ratedMovies.find(
        (r) => r.movie_id === movie.movie_id
      );
      if (existingRating) {
        setCurrentRating(existingRating.rating);
        console.log('기존 평점 로드:', existingRating.rating);
      } else {
        setCurrentRating(null);
      }
    }
  }, [movie, userContext]);

  // 포스터 이미지 URL 생성
  const getPosterUrl = (posterPath?: string) => {
    if (!posterPath) return '/placeholder-movie.jpg';
    return `https://image.tmdb.org/t/p/w500${posterPath}`;
  };

  // 개봉일 포맷팅
  const formatReleaseDate = (dateString?: string) => {
    if (!dateString) return '미상';
    try {
      const date = new Date(dateString);
      return date.getFullYear() + '년';
    } catch {
      return '미상';
    }
  };

  // 평점 변경 핸들러
  const handleRatingChange = (event: React.SyntheticEvent, newValue: number | null) => {
    if (!movie || !selectedUserId || newValue === null) return;

    setCurrentRating(newValue);

    // addRatedMovie 호출 (기존 평점이 있으면 업데이트, 없으면 추가)
    addRatedMovie({
      movie_id: movie.movie_id,
      rating: newValue,
      regtime: new Date().toISOString()
    });

    console.log('평점 저장:', { movie_id: movie.movie_id, rating: newValue });
  };

  useEffect(() => {
    const fetchMovieDetail = async () => {
      if (!id) {
        setError('영화 ID가 없습니다.');
        setLoading(false);
        return;
      }

      try {
        setLoading(true);
        const movieId = parseInt(id);
        const response = await movieInfoApi.movieInfoMovieIdGet(movieId);
        setMovie(response.data as any);
        setError(null);

        // 사용자가 선택된 경우 조회 이력 추가
        if (selectedUserId) {
          addViewHistory(movieId);
          console.log('조회 이력 추가:', { userId: selectedUserId, movieId });
        }
      } catch (err) {
        console.error('영화 상세 정보 로딩 실패:', err);
        setError('영화 정보를 불러오는데 실패했습니다.');
      } finally {
        setLoading(false);
      }
    };

    fetchMovieDetail();
  }, [id]);

  if (loading) {
    return (
      <Container sx={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '50vh' }}>
        <CircularProgress />
      </Container>
    );
  }

  if (error) {
    return (
      <Container sx={{ textAlign: 'center', py: 4 }}>
        <Typography color="error" variant="h6">{error}</Typography>
        <Button component={Link} to="/" variant="contained" sx={{ mt: 2 }}>
          홈으로 돌아가기
        </Button>
      </Container>
    );
  }

  if (!movie) {
    return (
      <Container sx={{ textAlign: 'center', py: 4 }}>
        <Typography variant="h6">영화를 찾을 수 없습니다.</Typography>
        <Button component={Link} to="/" variant="contained" sx={{ mt: 2 }}>
          홈으로 돌아가기
        </Button>
      </Container>
    );
  }

  return (
    <Box
      sx={{
        minHeight: '100vh',
        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        py: 4
      }}
    >
      <Container maxWidth="lg">
        {/* 뒤로가기 버튼 */}
        <Button
          component={Link}
          to="/"
          variant="contained"
          sx={{
            mb: 3,
            background: 'rgba(255, 255, 255, 0.95)',
            color: '#667eea',
            fontWeight: 600,
            px: 3,
            py: 1,
            borderRadius: 2,
            boxShadow: '0 4px 15px rgba(0, 0, 0, 0.1)',
            '&:hover': {
              background: 'white',
              transform: 'translateY(-2px)',
              boxShadow: '0 6px 20px rgba(0, 0, 0, 0.15)',
            },
            transition: 'all 0.3s ease'
          }}
        >
          ← 목록으로 돌아가기
        </Button>

        <Paper
          elevation={0}
          sx={{
            background: 'rgba(255, 255, 255, 0.95)',
            backdropFilter: 'blur(10px)',
            borderRadius: 4,
            p: { xs: 3, md: 4 },
            boxShadow: '0 8px 32px rgba(0, 0, 0, 0.1)'
          }}
        >
          <Box
            sx={{
              display: 'flex',
              flexDirection: { xs: 'column', md: 'row' },
              gap: 4,
              alignItems: 'flex-start'
            }}
          >
            {/* 포스터 이미지 및 평점 */}
            <Box
              sx={{
                width: { xs: '100%', md: '40%' },
                flexShrink: 0
              }}
            >
                <Card
                  elevation={0}
                  sx={{
                    borderRadius: 3,
                    overflow: 'hidden',
                    boxShadow: '0 8px 24px rgba(0, 0, 0, 0.12)',
                    mb: 3,
                    display: "flex",
                    justifyContent: "center",   // 가로 가운데 정렬
                    backgroundColor: '#1a1a1a' // 빈 공간 배경색
                  }}
                >
                  <CardMedia
                    component="img"
                    image={getPosterUrl(movie.poster_path)}
                    alt={movie.movie_title}
                    sx={{
                      width: {xs: 300, md: 500},
                      height: { xs: 447, md: 745 },
                      objectFit: 'contain' // cover에서 contain으로 변경 - 이미지 잘리지 않음
                    }}
                    onError={(e) => {
                      (e.target as HTMLImageElement).src = '/placeholder-movie.jpg';
                    }}
                  />
                </Card>

                {/* 평점 섹션 - 포스터 아래 */}
                {selectedUserId && (
                  <Paper
                    elevation={0}
                    sx={{
                      p: 3,
                      background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                      borderRadius: 3,
                      boxShadow: '0 4px 20px rgba(102, 126, 234, 0.3)'
                    }}
                  >
                    <Box sx={{ display: 'flex', flexDirection: 'row', gap: 2 }}>
                      <Typography variant="h6" sx={{ color: 'white', fontWeight: 600 }}>
                        내 평점:
                      </Typography>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, flexWrap: 'wrap' }}>
                        <Rating
                          value={currentRating}
                          onChange={handleRatingChange}
                          precision={0.5}
                          size="large"
                          sx={{
                            '& .MuiRating-iconFilled': {
                              color: '#ffd700',
                            },
                            '& .MuiRating-iconHover': {
                              color: '#ffed4e',
                            },
                          }}
                        />
                        {currentRating !== null && (
                          <Chip
                            label={`${Number(currentRating).toFixed(1)} / 5.0`}
                            sx={{
                              bgcolor: 'rgba(255, 255, 255, 0.2)',
                              color: 'white',
                              fontWeight: 600,
                              backdropFilter: 'blur(10px)'
                            }}
                            size="small"
                          />
                        )}
                      </Box>
                    </Box>
                    <Typography variant="caption" sx={{ color: 'rgba(255, 255, 255, 0.9)' }}>
                        {currentRating ? '평점을 수정하려면 별을 클릭하세요' : '별을 클릭하여 평점을 매겨보세요'}
                    </Typography>
                  </Paper>
                )}

                {!selectedUserId && (
                  <Paper
                    elevation={0}
                    sx={{
                      p: 2.5,
                      bgcolor: 'rgba(102, 126, 234, 0.08)',
                      borderRadius: 3,
                      border: '1px dashed rgba(102, 126, 234, 0.3)'
                    }}
                  >
                    <Typography variant="body2" sx={{ color: '#667eea', fontWeight: 500 }}>
                      평점을 매기려면 사용자를 선택해주세요
                    </Typography>
                  </Paper>
                )}
            </Box>

            {/* 영화 정보 - 데스크톱 */}
            <Box
              sx={{
                flex: 1,
                display: { xs: 'none', md: 'block' }
              }}
            >
                {/* 제목 */}
                <Typography
                  variant="h3"
                  component="h1"
                  gutterBottom
                  sx={{
                    fontWeight: 700,
                    color: '#2d3748',
                    letterSpacing: '-0.02em'
                  }}
                >
                  {movie.movie_title}
                </Typography>

                {/* 원제 */}
                {movie.original_title !== movie.movie_title && (
                  <Typography
                    variant="h5"
                    color="text.secondary"
                    gutterBottom
                    sx={{ fontWeight: 400 }}
                  >
                    {movie.original_title}
                  </Typography>
                )}

                {/* 태그라인 */}
                {movie.tagline && (
                  <Typography
                    variant="subtitle1"
                    sx={{
                      fontStyle: 'italic',
                      mb: 3,
                      color: '#4a5568',
                      fontSize: '1.1rem'
                    }}
                  >
                    "{movie.tagline}"
                  </Typography>
                )}

                {/* 기본 정보 */}
                <Box
                  sx={{
                    display: 'flex',
                    flexWrap: 'wrap',
                    gap: 2,
                    mb: 3
                  }}
                >
                  <Box sx={{ flex: '1 1 45%', minWidth: '120px' }}>
                    <Typography variant="body2" color="text.secondary">
                      개봉년도
                    </Typography>
                    <Typography variant="body1">
                      {formatReleaseDate(movie.release_date)}
                    </Typography>
                  </Box>

                  {movie.runtime && (
                    <Box sx={{ flex: '1 1 45%', minWidth: '120px' }}>
                      <Typography variant="body2" color="text.secondary">
                        상영시간
                      </Typography>
                      <Typography variant="body1">
                        {movie.runtime}분
                      </Typography>
                    </Box>
                  )}

                  <Box sx={{ flex: '1 1 45%', minWidth: '120px' }}>
                    <Typography variant="body2" color="text.secondary">
                      언어
                    </Typography>
                    <Typography variant="body1">
                      {movie.original_language.toUpperCase()}
                    </Typography>
                  </Box>

                  <Box sx={{ flex: '1 1 45%', minWidth: '120px' }}>
                    <Typography variant="body2" color="text.secondary">
                      연령등급
                    </Typography>
                    <Typography variant="body1">
                      {movie.adult === 'Y' ? '성인' : '전체관람가'}
                    </Typography>
                  </Box>
                </Box>

            {/* 장르 */}
            {movie.genres && movie.genres.length > 0 && (
              <Box sx={{ mb: 3 }}>
                <Typography variant="body2" color="text.secondary" gutterBottom>
                  장르
                </Typography>
                <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                  {movie.genres.map((genre) => (
                    <Chip
                      key={genre.genre_id}
                      label={genre.genre}
                      variant="outlined"
                      size="small"
                    />
                  ))}
                </Box>
              </Box>
            )}

            {/* 시리즈 정보 */}
            {movie.series && (
              <Box sx={{ mb: 3 }}>
                <Typography variant="body2" color="text.secondary" gutterBottom>
                  시리즈
                </Typography>
                <Chip label={movie.series.series_title} color="primary" variant="outlined" />
              </Box>
            )}

            {/* 줄거리 */}
            {movie.overview && (
              <Box sx={{ mb: 3 }}>
                <Typography variant="h6" gutterBottom>
                  줄거리
                </Typography>
                <Typography variant="body1" sx={{ lineHeight: 1.7 }}>
                  {movie.overview}
                </Typography>
              </Box>
            )}

                {/* IMDB 링크 */}
                {movie.imdb_id && (
                  <Box sx={{ mt: 3 }}>
                    <Button
                      variant="contained"
                      href={`https://www.imdb.com/title/${movie.imdb_id}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      sx={{
                        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                        color: 'white',
                        fontWeight: 600,
                        px: 3,
                        py: 1.5,
                        borderRadius: 2,
                        boxShadow: '0 4px 15px rgba(102, 126, 234, 0.3)',
                        '&:hover': {
                          background: 'linear-gradient(135deg, #764ba2 0%, #667eea 100%)',
                          transform: 'translateY(-2px)',
                          boxShadow: '0 6px 20px rgba(102, 126, 234, 0.4)',
                        },
                        transition: 'all 0.3s ease'
                      }}
                    >
                      IMDB에서 보기
                    </Button>
                  </Box>
                )}
            </Box>
          </Box>

          {/* 영화 정보 - 모바일 */}
          <Box
            sx={{
              display: { xs: 'block', md: 'none' },
              mt: 4
            }}
          >
                {/* 제목 */}
                <Typography
                  variant="h3"
                  component="h1"
                  gutterBottom
                  sx={{
                    fontWeight: 700,
                    color: '#2d3748',
                    letterSpacing: '-0.02em',
                    fontSize: { xs: '1.75rem', sm: '2rem' }
                  }}
                >
                  {movie.movie_title}
                </Typography>

                {/* 원제 */}
                {movie.original_title !== movie.movie_title && (
                  <Typography
                    variant="h5"
                    color="text.secondary"
                    gutterBottom
                    sx={{ fontWeight: 400, fontSize: { xs: '1.25rem', sm: '1.5rem' } }}
                  >
                    {movie.original_title}
                  </Typography>
                )}

                {/* 태그라인 */}
                {movie.tagline && (
                  <Typography
                    variant="subtitle1"
                    sx={{
                      fontStyle: 'italic',
                      mb: 3,
                      color: '#4a5568',
                      fontSize: '1.1rem'
                    }}
                  >
                    "{movie.tagline}"
                  </Typography>
                )}

                {/* 기본 정보 */}
                <Box
                  sx={{
                    display: 'flex',
                    flexWrap: 'wrap',
                    gap: 2,
                    mb: 3
                  }}
                >
                  <Box sx={{ flex: '1 1 45%', minWidth: '120px' }}>
                    <Typography variant="body2" color="text.secondary">
                      개봉년도
                    </Typography>
                    <Typography variant="body1">
                      {formatReleaseDate(movie.release_date)}
                    </Typography>
                  </Box>

                  {movie.runtime && (
                    <Box sx={{ flex: '1 1 45%', minWidth: '120px' }}>
                      <Typography variant="body2" color="text.secondary">
                        상영시간
                      </Typography>
                      <Typography variant="body1">
                        {movie.runtime}분
                      </Typography>
                    </Box>
                  )}

                  <Box sx={{ flex: '1 1 45%', minWidth: '120px' }}>
                    <Typography variant="body2" color="text.secondary">
                      언어
                    </Typography>
                    <Typography variant="body1">
                      {movie.original_language.toUpperCase()}
                    </Typography>
                  </Box>

                  <Box sx={{ flex: '1 1 45%', minWidth: '120px' }}>
                    <Typography variant="body2" color="text.secondary">
                      연령등급
                    </Typography>
                    <Typography variant="body1">
                      {movie.adult === 'Y' ? '성인' : '전체관람가'}
                    </Typography>
                  </Box>
                </Box>

                {/* 장르 */}
                {movie.genres && movie.genres.length > 0 && (
                  <Box sx={{ mb: 3 }}>
                    <Typography variant="body2" color="text.secondary" gutterBottom>
                      장르
                    </Typography>
                    <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                      {movie.genres.map((genre) => (
                        <Chip
                          key={genre.genre_id}
                          label={genre.genre}
                          variant="outlined"
                          size="small"
                        />
                      ))}
                    </Box>
                  </Box>
                )}

                {/* 시리즈 정보 */}
                {movie.series && (
                  <Box sx={{ mb: 3 }}>
                    <Typography variant="body2" color="text.secondary" gutterBottom>
                      시리즈
                    </Typography>
                    <Chip label={movie.series.series_title} color="primary" variant="outlined" />
                  </Box>
                )}

                {/* 줄거리 */}
                {movie.overview && (
                  <Box sx={{ mb: 3 }}>
                    <Typography variant="h6" gutterBottom>
                      줄거리
                    </Typography>
                    <Typography variant="body1" sx={{ lineHeight: 1.7 }}>
                      {movie.overview}
                    </Typography>
                  </Box>
                )}

                {/* IMDB 링크 */}
                {movie.imdb_id && (
                  <Box sx={{ mt: 3 }}>
                    <Button
                      variant="contained"
                      href={`https://www.imdb.com/title/${movie.imdb_id}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      sx={{
                        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                        color: 'white',
                        fontWeight: 600,
                        px: 3,
                        py: 1.5,
                        borderRadius: 2,
                        boxShadow: '0 4px 15px rgba(102, 126, 234, 0.3)',
                        '&:hover': {
                          background: 'linear-gradient(135deg, #764ba2 0%, #667eea 100%)',
                          transform: 'translateY(-2px)',
                          boxShadow: '0 6px 20px rgba(102, 126, 234, 0.4)',
                        },
                        transition: 'all 0.3s ease'
                      }}
                    >
                      IMDB에서 보기
                    </Button>
                  </Box>
                )}
          </Box>
        </Paper>

        {/* 관련 영화 추천 */}
        <Box sx={{ mt: 5 }}>
          <MovieSlider
            title="🎯 이 영화와 비슷한 영화들"
            type="movie"
            movieId={movie.movie_id}
            fetchCount={12}
          />
        </Box>
      </Container>
    </Box>
  );
}