import { Routes, Route } from 'react-router-dom';
import { Box, Container, Typography } from '@mui/material';
import MovieSlider from './components/MovieSlider';
import MovieDetail from './components/MovieDetail';
import { Dayjs } from 'dayjs';
import { useUserContext } from './hooks/useUserContext';
import './App.css'

type HomePageProps = {
  currentDate?: Dayjs | null; // 날짜가 변경될 때마다 새로고침
  candiModel?: string | null; // Candi 모델 (UI 업데이트 트리거용)
  rankingModel?: string | null; // Ranking 모델 (UI 업데이트 트리거용)
};

function HomePage({ currentDate, candiModel, rankingModel }: HomePageProps = {}) {
  // 사용자 컨텍스트 가져오기
  const { userContext } = useUserContext();

  // 사용자가 선택되어 있고 평가 이력이 있는지 확인
  const hasUserContext = userContext;

  return (
    <Box
      sx={{
        minHeight: '100vh',
        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        pb: 6
      }}
    >
      {/* Hero Header Section */}
      <Box
        sx={{
          background: 'linear-gradient(135deg, rgba(102, 126, 234, 0.95) 0%, rgba(118, 75, 162, 0.95) 100%)',
          backdropFilter: 'blur(10px)',
          py: { xs: 2, sm: 2.5, md: 3 },
          px: { xs: 1, sm: 1.5, md: 2 },
          mb: { xs: 1.5, sm: 2, md: 2.5 },
          borderRadius: '0 0 24px 24px',
          boxShadow: '0 10px 40px rgba(0, 0, 0, 0.2)'
        }}
      >
        <Container
          maxWidth={false}
          sx={{
            maxWidth: { xs: '100%', sm: '95%', md: '90%', lg: '85%', xl: '80%' },
            margin: '0 auto'
          }}
        >
          <Typography
            variant="h3"
            component="h1"
            sx={{
              fontSize: { xs: '1.5rem', sm: '1.75rem', md: '2rem', lg: '2.25rem' },
              fontWeight: 700,
              color: 'white',
              textAlign: 'center',
              mb: 0.5,
              textShadow: '0 2px 20px rgba(0, 0, 0, 0.3)',
              letterSpacing: '-0.02em'
            }}
          >
            🎬 영화 추천
          </Typography>
          <Typography
            variant="subtitle1"
            sx={{
              fontSize: { xs: '0.75rem', sm: '0.85rem', md: '0.9rem' },
              color: 'rgba(255, 255, 255, 0.9)',
              textAlign: 'center',
              fontWeight: 300
            }}
          >
            당신을 위한 특별한 영화를 찾아보세요
          </Typography>
        </Container>
      </Box>

      <Container
        maxWidth={false}
        sx={{
          px: { xs: 0, sm: 1, md: 2, lg: 3, xl: 4 },
          maxWidth: { xs: '100%', sm: '95%', md: '90%', lg: '85%', xl: '80%' },
          margin: '0 auto'
        }}
      >

      {/* 사용자가 선택되어 있으면 개인 맞춤 추천 표시 */}
      {hasUserContext && (
        <Box sx={{ mb: { xs: 2, sm: 3, md: 4 } }}>
          <MovieSlider
            title={`✨ ${userContext.userId}님을 위한 추천`}
            type="user"
            fetchCount={20}
            currentDate={currentDate?.format('YYYY-MM-DD')}
            candiModel={candiModel}
            rankingModel={rankingModel}
          />
        </Box>
      )}

      <Box sx={{ mb: { xs: 2, sm: 3, md: 4 } }}>
        <MovieSlider
          title={hasUserContext ? "🔥 당신이 좋아할 만한 최신 영화" : "🔥 최신 영화"}
          type="new"
          fetchCount={20}
          currentDate={currentDate?.format('YYYY-MM-DD')}
          candiModel={candiModel}
          rankingModel={rankingModel}
        />
      </Box>

      {/* 추후 다른 카테고리 추가 가능 */}
      {/*
      <Box sx={{ mb: 4 }}>
        <MovieSlider
          title="🏆 인기 영화"
          movies={popularMovies}
        />
      </Box>
      */}
      </Container>
    </Box>
  );
}

type AppProps = {
  currentDate?: Dayjs | null;
  candiModel?: string | null;
  rankingModel?: string | null;
};

function App({ currentDate, candiModel, rankingModel }: AppProps = {}) {
  return (
    <Routes>
      <Route path="/" element={<HomePage currentDate={currentDate} candiModel={candiModel} rankingModel={rankingModel} />} />
      <Route path="/movies/:id" element={<MovieDetail />} />
      <Route path="*" element={<p>Not Found</p>} />
    </Routes>
  );
}

export default App
