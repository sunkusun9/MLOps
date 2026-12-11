import {
  Drawer,
  Box,
  Typography,
  IconButton,
  Tabs,
  Tab,
  List,
  ListItem,
  ListItemText,
  Chip,
  Divider,
  Paper,
  Rating,
  Avatar,
  ListItemAvatar,
  CircularProgress
} from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import HistoryIcon from '@mui/icons-material/History';
import StarIcon from '@mui/icons-material/Star';
import MovieIcon from '@mui/icons-material/Movie';
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useUserContext } from '../hooks/useUserContext';
import { movieInfoApi } from '../api/clients';

interface UserContextViewerProps {
  open: boolean;
  onClose: () => void;
}

interface MovieInfo {
  movie_id: number;
  title?: string;
  poster_path?: string;
  release_date?: string;
  vote_average?: number;
}

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`context-tabpanel-${index}`}
      aria-labelledby={`context-tab-${index}`}
      {...other}
    >
      {value === index && <Box sx={{ p: 2 }}>{children}</Box>}
    </div>
  );
}

const UserContextViewer = ({ open, onClose }: UserContextViewerProps) => {
  // useUserContext에서 직접 userContext 가져오기
  const { userContext } = useUserContext();
  const navigate = useNavigate();

  const [tabValue, setTabValue] = useState(0);
  const [movieInfoMap, setMovieInfoMap] = useState<Map<number, MovieInfo>>(new Map());
  const [loadingMovies, setLoadingMovies] = useState(false);

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  const handleMovieClick = (movieId: number) => {
    navigate(`/movies/${movieId}`);
    onClose(); // 상세 화면으로 이동할 때 Drawer를 닫음
  };

  // userContext가 변경되면 영화 정보 로드
  useEffect(() => {
    console.log('UserContext changed:', userContext);
    if (!userContext || !open) return;

    const loadMovieInfo = async () => {
      setLoadingMovies(true);

      // 평가한 영화 ID와 조회 이력 ID를 합쳐서 중복 제거
      const allMovieIds = Array.from(new Set<number>([
        ...userContext.ratedMovies.map(m => m.movie_id),
        ...userContext.viewHistory
      ]));

      console.log('Loading movie info for IDs:', allMovieIds);

      if (allMovieIds.length === 0) {
        setLoadingMovies(false);
        return;
      }

      const newMovieInfoMap = new Map<number, MovieInfo>();

      try {
        // MovieInfoList POST API를 사용하여 일괄 조회
        const response = await movieInfoApi.movieInfoPost({ movie_ids: allMovieIds } as any);

        console.log('Movie info batch response:', response.data);

        if (response.data && Array.isArray(response.data)) {
          // 응답 데이터를 Map으로 변환
          (response.data as any[]).forEach((movieInfo: any) => {
            if (movieInfo.movie_id) {
              newMovieInfoMap.set(movieInfo.movie_id, {
                movie_id: movieInfo.movie_id,
                title: movieInfo.movie_title || movieInfo.original_title,
                poster_path: movieInfo.poster_path,
                release_date: movieInfo.release_date,
                vote_average: movieInfo.vote_average
              });
            }
          });

          // 응답에 없는 영화는 기본 정보로 추가
          allMovieIds.forEach(movieId => {
            if (!newMovieInfoMap.has(movieId)) {
              console.warn(`Movie ${movieId} not found in response`);
              newMovieInfoMap.set(movieId, {
                movie_id: movieId,
                title: `영화 ${movieId}`
              });
            }
          });
        }
      } catch (error) {
        console.error('Failed to load movie info batch:', error);
        // 에러 발생 시 모든 영화에 대해 기본 정보 설정
        allMovieIds.forEach(movieId => {
          newMovieInfoMap.set(movieId, {
            movie_id: movieId,
            title: `영화 ${movieId}`
          });
        });
      }

      console.log('Movie info map loaded:', newMovieInfoMap);
      setMovieInfoMap(newMovieInfoMap);
      setLoadingMovies(false);
    };

    loadMovieInfo();
  }, [userContext, open]);
  if (!userContext) {
    return null;
  }

  return (
    <Drawer
      anchor="left"
      open={open}
      onClose={onClose}
      sx={{
        '& .MuiDrawer-paper': {
          width: { xs: '85%', sm: '400px', md: '450px' },
          maxWidth: '500px',
          borderTopRightRadius: 16,
          borderBottomRightRadius: 16
        }
      }}
    >
      <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
        {/* Header */}
        <Box
          sx={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            p: 2,
            bgcolor: 'primary.main',
            color: 'white',
            borderTopRightRadius: 16
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <HistoryIcon />
            <Typography variant="h6">
              사용자 {userContext.userId}의 컨텍스트
            </Typography>
          </Box>
          <IconButton
            edge="end"
            color="inherit"
            onClick={onClose}
            aria-label="close"
          >
            <CloseIcon />
          </IconButton>
        </Box>

        {/* Tabs */}
        <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
          <Tabs value={tabValue} onChange={handleTabChange} aria-label="context tabs">
            <Tab
              label="최근 평가한 영화"
              icon={<StarIcon />}
              iconPosition="start"
            />
            <Tab
              label="조회 이력"
              icon={<HistoryIcon />}
              iconPosition="start"
            />
          </Tabs>
        </Box>

        {/* Tab Content */}
        <Box sx={{ flex: 1, overflow: 'auto' }}>
          {/* 평가한 영화 */}
          <TabPanel value={tabValue} index={0}>
            {loadingMovies ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
                <CircularProgress />
              </Box>
            ) : userContext.ratedMovies.length === 0 ? (
              <Paper
                elevation={0}
                sx={{
                  p: 3,
                  textAlign: 'center',
                  bgcolor: 'grey.100'
                }}
              >
                <Typography color="text.secondary">
                  평가한 영화가 없습니다.
                </Typography>
              </Paper>
            ) : (
              <List>
                {userContext.ratedMovies.map((movie, index) => {
                  const movieInfo = movieInfoMap.get(movie.movie_id);
                  const posterUrl = movieInfo?.poster_path
                    ? `https://image.tmdb.org/t/p/w92${movieInfo.poster_path}`
                    : undefined;

                  return (
                    <Box key={`${movie.movie_id}-${index}`}>
                      <ListItem
                        alignItems="flex-start"
                        component="div"
                        onClick={() => handleMovieClick(movie.movie_id)}
                        sx={{
                          cursor: 'pointer',
                          '&:hover': {
                            bgcolor: 'action.hover'
                          }
                        }}
                      >
                        <ListItemAvatar>
                          <Avatar
                            src={posterUrl}
                            variant="rounded"
                            sx={{ width: 56, height: 84 }}
                          >
                            <MovieIcon />
                          </Avatar>
                        </ListItemAvatar>
                        <ListItemText
                          primary={
                            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 0.5 }}>
                              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                                <Chip
                                  label={`#${index + 1}`}
                                  size="small"
                                  color="primary"
                                  variant="outlined"
                                />
                                <Typography variant="body1" fontWeight="medium">
                                  {movieInfo?.title || `영화 ${movie.movie_id}`}
                                </Typography>
                              </Box>
                              <Rating
                                value={movie.rating}
                                precision={0.5}
                                readOnly
                                size="small"
                              />
                            </Box>
                          }
                          secondary={
                            <Box component="span" sx={{ display: 'block' }}>
                              <Typography variant="caption" color="text.secondary" component="span" display="block">
                                영화 ID: {movie.movie_id}
                              </Typography>
                              {movieInfo?.release_date && (
                                <Typography variant="caption" color="text.secondary" component="span" display="block">
                                  개봉일: {movieInfo.release_date}
                                </Typography>
                              )}
                              <Typography variant="caption" color="text.secondary" component="span" display="block">
                                평가 시점: {new Date(movie.regtime).toLocaleString('ko-KR')}
                              </Typography>
                            </Box>
                          }
                        />
                      </ListItem>
                      {index < userContext.ratedMovies.length - 1 && <Divider variant="inset" component="li" />}
                    </Box>
                  );
                })}
              </List>
            )}
          </TabPanel>

          {/* 조회 이력 */}
          <TabPanel value={tabValue} index={1}>
            {loadingMovies ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', p: 3 }}>
                <CircularProgress />
              </Box>
            ) : userContext.viewHistory.length === 0 ? (
              <Paper
                elevation={0}
                sx={{
                  p: 3,
                  textAlign: 'center',
                  bgcolor: 'grey.100'
                }}
              >
                <Typography color="text.secondary">
                  조회 이력이 없습니다.
                </Typography>
              </Paper>
            ) : (
              <List>
                {userContext.viewHistory.map((movieId, index) => {
                  const movieInfo = movieInfoMap.get(movieId);
                  const posterUrl = movieInfo?.poster_path
                    ? `https://image.tmdb.org/t/p/w92${movieInfo.poster_path}`
                    : undefined;

                  return (
                    <Box key={`${movieId}-${index}`}>
                      <ListItem
                        alignItems="flex-start"
                        component="div"
                        onClick={() => handleMovieClick(movieId)}
                        sx={{
                          cursor: 'pointer',
                          '&:hover': {
                            bgcolor: 'action.hover'
                          }
                        }}
                      >
                        <ListItemAvatar>
                          <Avatar
                            src={posterUrl}
                            variant="rounded"
                            sx={{ width: 56, height: 84 }}
                          >
                            <MovieIcon />
                          </Avatar>
                        </ListItemAvatar>
                        <ListItemText
                          primary={
                            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                              <Chip
                                label={`#${index + 1}`}
                                size="small"
                                variant="outlined"
                              />
                              <Typography variant="body1" fontWeight="medium">
                                {movieInfo?.title || `영화 ${movieId}`}
                              </Typography>
                            </Box>
                          }
                          secondary={
                            <Box component="span" sx={{ display: 'block' }}>
                              <Typography variant="caption" color="text.secondary" component="span" display="block">
                                영화 ID: {movieId}
                              </Typography>
                              {movieInfo?.release_date && (
                                <Typography variant="caption" color="text.secondary" component="span" display="block">
                                  개봉일: {movieInfo.release_date}
                                </Typography>
                              )}
                              {movieInfo?.vote_average && (
                                <Box component="span" sx={{ display: 'flex', alignItems: 'center', gap: 0.5, mt: 0.5 }}>
                                  <StarIcon sx={{ fontSize: 14, color: 'warning.main' }} />
                                  <Typography variant="caption" color="text.secondary" component="span">
                                    평균 평점: {movieInfo.vote_average.toFixed(1)}
                                  </Typography>
                                </Box>
                              )}
                            </Box>
                          }
                        />
                      </ListItem>
                      {index < userContext.viewHistory.length - 1 && <Divider variant="inset" component="li" />}
                    </Box>
                  );
                })}
              </List>
            )}
          </TabPanel>
        </Box>
      </Box>
    </Drawer>
  );
};

export default UserContextViewer;
