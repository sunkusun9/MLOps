import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import './index.css'
import App from './App.tsx'
import { Badge, Chip, Box as MuiBox, CircularProgress, IconButton } from '@mui/material'
import PersonIcon from '@mui/icons-material/Person'
import PersonOffIcon from '@mui/icons-material/PersonOff'
import HistoryIcon from '@mui/icons-material/History'
import SettingsIcon from '@mui/icons-material/Settings'
import SettingsMenu from './components/SettingsMenu';
import UserSelector from './components/UserSelector';
import UserContextViewer from './components/UserContextViewer';
import { UserContextProvider, useUserContext } from './hooks/useUserContext';
import dayjs, { Dayjs } from 'dayjs';
import { clusterApi } from './api/clients';

const Main = () => {
  const [currentDate, setCurrentDate] = useState<Dayjs | null>(null);
  const [dateRange, setDateRange] = useState<{ min: string, max: string } | null>(null);
  const [userSelectorOpen, setUserSelectorOpen] = useState(false);
  const [contextViewerOpen, setContextViewerOpen] = useState(false);
  const [isLoadingUserContext, setIsLoadingUserContext] = useState(false);
  const [settingsOpen, setSettingsOpen] = useState(false);

  // ML 모델 상태 관리
  const [candiModel, setCandiModel] = useState<string | null>(null);
  const [rankingModel, setRankingModel] = useState<string | null>(null);

  // 사용자 컨텍스트 훅 (selectedUserId 관리 및 API 호출 포함)
  const {
    selectedUserId,
    userContext,
    isLoadingRecentMovies,
    selectUser,
    deselectUser,
    addRatedMovie,
    addViewHistory
  } = useUserContext();

  // 컴포넌트 마운트 시 클러스터 상태 조회
  useEffect(() => {
    clusterApi.clusterGet()
      .then((response) => {
        console.log('Cluster status:', response.data);
        setCurrentDate(dayjs(response.data.today));
        setDateRange({
          min: response.data.min_stat_day || '',
          max: response.data.max_stat_day || ''
        });
      })
      .catch((error) => {
        console.error('클러스터 상태 조회 실패:', error);
      });
  }, []);

  // hook의 로딩 상태를 UI 로딩 상태와 동기화
  useEffect(() => {
    setIsLoadingUserContext(isLoadingRecentMovies);
  }, [isLoadingRecentMovies]);

  // 설정 변경 이벤트 핸들러 (날짜 또는 모델 변경 시)
  const handleSettingsChange = (
    newDate: Dayjs | null,
    newCandiModel: string | null,
    newRankingModel: string | null
  ) => {
    console.log('설정이 변경되었습니다:', {
      date: newDate?.format('YYYY-MM-DD'),
      candi: newCandiModel,
      ranking: newRankingModel
    });

    // 날짜 변경 여부 확인
    const dateChanged = newDate && newDate.format('YYYY-MM-DD') !== currentDate?.format('YYYY-MM-DD');

    // 모델 변경 여부 확인
    const candiChanged = newCandiModel !== candiModel;
    const rankingChanged = newRankingModel !== rankingModel;

    // 날짜가 변경된 경우 API 호출
    if (dateChanged) {
      clusterApi.clusterPut(newDate.format('YYYY-MM-DD'))
        .then((response) => {
          console.log('클러스터 today 업데이트 완료:', response.data);
          setCurrentDate(newDate);
        })
        .catch((error) => {
          console.error('Today 업데이트 실패:', error);
          if (error.response) {
            alert(`Today 변경 실패: ${error.response.data.error || '알 수 없는 오류'}`);
          }
        });
    } else if (candiChanged || rankingChanged) {
      // 날짜 변경 없이 모델만 변경된 경우
      // 날짜를 새 객체로 만들어서 React가 변경을 감지하도록 함
      console.log('모델만 변경됨. 화면 새로고침');
      if (currentDate) {
        setCurrentDate(dayjs(currentDate));
      }
    }

    // 모델 상태 업데이트
    if (candiChanged) {
      setCandiModel(newCandiModel);
    }
    if (rankingChanged) {
      setRankingModel(newRankingModel);
    }
  };

  // 사용자 선택 이벤트 핸들러
  const handleUserSelect = (userId: number) => {
    selectUser(userId);
  };

  // 사용자 선택 해제 핸들러
  const handleUserDeselect = () => {
    deselectUser();
    setContextViewerOpen(false);
    setIsLoadingUserContext(false);
  };

  return (
    <>
      <App currentDate={currentDate} candiModel={candiModel} rankingModel={rankingModel} />

      {/* 우측 상단 버튼 그룹 */}
      <MuiBox
        sx={{
          position: 'fixed',
          top: 20,
          right: 20,
          zIndex: 1100,
          display: 'flex',
          flexDirection: 'row',
          alignItems: 'center',
          gap: 1.5,
          background: 'rgba(255, 255, 255, 0.95)',
          backdropFilter: 'blur(10px)',
          borderRadius: 5,
          padding: 1,
          boxShadow: '0 4px 20px rgba(0, 0, 0, 0.15)'
        }}
      >
        {/* 1. 선택된 사용자 표시 Chip */}
        {selectedUserId && (
          <Chip
            label={`사용자 ${selectedUserId}`}
            sx={{
              background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
              color: 'white',
              fontWeight: 600,
              border: 'none',
              height: 40
            }}
          />
        )}

        {/* 2. 사용자 히스토리 버튼 */}
        {selectedUserId && (
          isLoadingUserContext ? (
            <IconButton
              disabled
              sx={{
                bgcolor: 'rgba(0, 0, 0, 0.05)',
                width: 40,
                height: 40
              }}
            >
              <CircularProgress size={20} sx={{ color: '#667eea' }} />
            </IconButton>
          ) : userContext && (
            <Badge
              badgeContent={userContext.ratedMovies.length || 0}
              sx={{
                '& .MuiBadge-badge': {
                  bgcolor: '#f5576c',
                  color: 'white',
                  fontWeight: 600,
                  boxShadow: '0 2px 10px rgba(245, 87, 108, 0.4)'
                }
              }}
            >
              <IconButton
                onClick={() => setContextViewerOpen(true)}
                sx={{
                  background: 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)',
                  color: 'white',
                  width: 40,
                  height: 40,
                  '&:hover': {
                    background: 'linear-gradient(135deg, #00f2fe 0%, #4facfe 100%)',
                    transform: 'scale(1.05)',
                  },
                  transition: 'all 0.3s ease'
                }}
              >
                <HistoryIcon fontSize="small" />
              </IconButton>
            </Badge>
          )
        )}

        {/* 3. 사용자 해제 버튼 */}
        {selectedUserId && (
          <IconButton
            onClick={handleUserDeselect}
            sx={{
              background: 'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)',
              color: 'white',
              width: 40,
              height: 40,
              '&:hover': {
                background: 'linear-gradient(135deg, #f5576c 0%, #f093fb 100%)',
                transform: 'scale(1.05)',
              },
              transition: 'all 0.3s ease'
            }}
          >
            <PersonOffIcon fontSize="small" />
          </IconButton>
        )}

        {/* 4. 사용자 선택 버튼 */}
        <IconButton
          onClick={() => setUserSelectorOpen(true)}
          sx={{
            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            color: 'white',
            width: 48,
            height: 48,
            '&:hover': {
              background: 'linear-gradient(135deg, #764ba2 0%, #667eea 100%)',
              transform: 'scale(1.05)',
            },
            transition: 'all 0.3s ease'
          }}
        >
          <PersonIcon />
        </IconButton>

        {/* 5. 설정 버튼 */}
        <IconButton
          onClick={() => setSettingsOpen(!settingsOpen)}
          sx={{
            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            color: 'white',
            width: 48,
            height: 48,
            '&:hover': {
              background: 'linear-gradient(135deg, #764ba2 0%, #667eea 100%)',
              transform: 'rotate(45deg) scale(1.05)',
            },
            transition: 'all 0.3s ease'
          }}
        >
          <SettingsIcon />
        </IconButton>
      </MuiBox>

      {/* 사용자 선택 Drawer */}
      <UserSelector
        open={userSelectorOpen}
        onClose={() => setUserSelectorOpen(false)}
        onUserSelect={handleUserSelect}
        selectedUserId={selectedUserId}
      />

      {/* 사용자 컨텍스트 조회 Drawer (하단 팝업) */}
      <UserContextViewer
        open={contextViewerOpen}
        onClose={() => setContextViewerOpen(false)}
      />

      {/* 설정 메뉴 */}
      {currentDate && (
        <SettingsMenu
          defaultDate={currentDate}
          open={settingsOpen}
          onClose={() => setSettingsOpen(false)}
          onSettingsChange={handleSettingsChange}
        />
      )}
    </>
  );
};

// {defaultDate && <SettingsMenu defaultDate={defaultDate} />}
createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <UserContextProvider>
        <Main />
      </UserContextProvider>
    </BrowserRouter>
  </StrictMode>,
)
