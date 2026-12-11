import { useState, useEffect } from 'react';
import {
  Box,
  Fade,
  Typography,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Chip,
  CircularProgress,
  Alert,
  SelectChangeEvent,
  Divider,
  Backdrop,
  IconButton
} from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDayjs } from '@mui/x-date-pickers/AdapterDayjs';
import dayjs, { Dayjs } from 'dayjs';
import { mlModelApi } from '../api/clients';
import ModelDeploymentMonitor from './ModelDeploymentMonitor';

type SettingsMenuProp = {
  defaultDate: Dayjs | null;
  open: boolean;
  onClose: () => void;
  onSettingsChange?: (
    newDate: Dayjs | null,
    candiModel: string | null,
    rankingModel: string | null
  ) => void; // 설정 변경 시 날짜와 모델 정보를 함께 전달
};

interface MLModelState {
  candi: string | null;
  ranking: string | null;
}

// 모델은 하나: 후보 생성 모델이 랭킹까지 수행한다 (원본의 ranking 모델 nn3 제거)
const CANDI_MODEL_LIST = ['mf', 'mf2', 'mf2_2', 'mf3', 'ns2'];

export default function SettingsMenu({defaultDate, open, onClose, onSettingsChange}: SettingsMenuProp) {
  const [selectedDate, setSelectedDate] = useState<Dayjs | null>(dayjs(defaultDate));
  const [mlModels, setMlModels] = useState<MLModelState>({ candi: null, ranking: null });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 설정 변경 추적
  const [dateChanged, setDateChanged] = useState(false);
  const [modelChanged, setModelChanged] = useState(false);

  // 모니터링 상태
  const [monitorOpen, setMonitorOpen] = useState(false);
  const [monitorModelType, setMonitorModelType] = useState<'candi' | 'ranking'>('candi');
  const [monitorTargetModel, setMonitorTargetModel] = useState('');
  const [monitorOperation, setMonitorOperation] = useState<'change' | 'unload'>('change');

  // ML 모델 상태 조회
  const fetchMLModels = async () => {
    try {
      const candiResponse = await mlModelApi.mlModelModelTypeGet('candi' as any);

      setMlModels({
        candi: candiResponse.data.model_name || null,
        ranking: null
      });
    } catch (err) {
      console.error('Failed to fetch ML models:', err);
      setError('ML 모델 정보를 불러오는데 실패했습니다.');
    }
  };

  // 컴포넌트 마운트 시 ML 모델 정보 조회
  useEffect(() => {
    fetchMLModels();
  }, []);

  // 메뉴가 열릴 때마다 최신 정보 조회
  useEffect(() => {
    if (open) {
      fetchMLModels();
    }
  }, [open]);

  // 모델 변경 핸들러
  const handleModelChange = async (modelType: 'candi' | 'ranking', modelName: string) => {
    //setLoading(true);
    setError(null);

    try {
      const operation = modelName === '' ? 'unload' : 'change';

      if (modelName === '') {
        // 빈 문자열이면 언로드 (DELETE)
        mlModelApi.mlModelModelTypeDelete(modelType as any);
      } else {
        // 모델명이 있으면 변경 (PUT)
        mlModelApi.mlModelModelTypePut(
          modelType as any,
          { model_name: modelName }
        );
      }

      // 변경 명령 발행 후 모니터링 시작
      setMonitorModelType(modelType);
      setMonitorTargetModel(modelName || mlModels[modelType] || '');
      setMonitorOperation(operation);
      setMonitorOpen(true);

    } catch (err: any) {
      console.error(`Failed to change ${modelType} model:`, err);
      setError(err.response?.data?.error || `${modelType} 모델 변경에 실패했습니다.`);
      setLoading(false);
    }
  };

  // 모니터링 완료 핸들러
  const handleMonitorComplete = () => {
    setMonitorOpen(false);
    setLoading(false);
    setModelChanged(true); // 모델 변경 완료 시 설정 변경으로 표시
    fetchMLModels();
  };

  // 모니터링 에러 핸들러
  const handleMonitorError = (errorMsg: string) => {
    setMonitorOpen(false);
    setLoading(false);
    setError(errorMsg);
    fetchMLModels();
  };

  // 설정 메뉴 닫기 핸들러
  const handleClose = () => {
    // 설정이 변경되었으면 콜백 호출
    if ((dateChanged || modelChanged) && onSettingsChange) {
      onSettingsChange(selectedDate, mlModels.candi, mlModels.ranking);
      setDateChanged(false);
      setModelChanged(false);
    }
    onClose();
  };

  // 메뉴가 열릴 때마다 상태 초기화
  useEffect(() => {
    if (open) {
      setSelectedDate(dayjs(defaultDate));
      setDateChanged(false);
      setModelChanged(false);
    }
  }, [open, defaultDate]);

  return (
    <LocalizationProvider dateAdapter={AdapterDayjs}>
      {/* Backdrop - 외부 클릭 시 닫기 */}
      <Backdrop
        open={open}
        onClick={handleClose}
        sx={{ zIndex: 1098 }}
      />

      <Box sx={{ position: 'fixed', top: 80, right: 20, zIndex: 1099 }}>
        <Fade in={open} unmountOnExit>
          <Box sx={{
            background: 'rgba(255, 255, 255, 0.95)',
            backdropFilter: 'blur(10px)',
            p: 4,
            borderRadius: 4,
            boxShadow: '0 8px 32px rgba(0, 0, 0, 0.15)',
            minWidth: 420,
            maxWidth: 500,
            position: 'relative'
          }}
          onClick={(e) => e.stopPropagation()} // 메뉴 내부 클릭 시 이벤트 전파 중지
          >
            {/* 닫기 버튼 */}
            <IconButton
              onClick={handleClose}
              sx={{
                position: 'absolute',
                top: 8,
                right: 8,
                color: '#666'
              }}
            >
              <CloseIcon />
            </IconButton>

            {/* 에러 메시지 */}
            {error && (
              <Alert severity="error" onClose={() => setError(null)} sx={{ mb: 2 }}>
                {error}
              </Alert>
            )}

            {/* 날짜 설정 */}
            <Typography
              variant="h6"
              gutterBottom
              sx={{
                fontWeight: 700,
                color: '#2d3748',
                mb: 2
              }}
            >
              📅 날짜 설정
            </Typography>
            <DatePicker
              label="기준 날짜"
              value={selectedDate}
              onChange={(newValue) => {
                setSelectedDate(newValue);
                setDateChanged(true); // 날짜 변경 시 플래그 설정
              }}
              sx={{
                width: '100%',
                mb: 3,
                '& .MuiOutlinedInput-root': {
                  borderRadius: 2,
                  '&:hover fieldset': {
                    borderColor: '#667eea',
                  },
                  '&.Mui-focused fieldset': {
                    borderColor: '#667eea',
                  },
                }
              }}
            />

            <Divider sx={{ my: 3, borderColor: 'rgba(0, 0, 0, 0.08)' }} />

            {/* ML 모델 설정 */}
            <Typography
              variant="h6"
              gutterBottom
              sx={{
                mt: 2,
                fontWeight: 700,
                color: '#2d3748',
                mb: 2
              }}
            >
              🤖 추천 모델 설정
            </Typography>

            {loading && (
              <Box sx={{ display: 'flex', justifyContent: 'center', my: 2 }}>
                <CircularProgress size={24} />
              </Box>
            )}

            {/* Candi 모델 */}
            <Box sx={{ mb: 3 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                <Typography variant="subtitle2" sx={{ mr: 1 }}>
                  추천 모델 (후보 생성 + 랭킹)
                </Typography>
                {mlModels.candi && (
                  <Chip
                    label={mlModels.candi}
                    color="primary"
                    size="small"
                  />
                )}
              </Box>

              <FormControl fullWidth size="small">
                <InputLabel>모델 선택</InputLabel>
                <Select
                  value={mlModels.candi || ''}
                  label="모델 선택"
                  onChange={(event: SelectChangeEvent) =>
                    handleModelChange('candi', event.target.value)
                  }
                  disabled={loading}
                >
                  <MenuItem value="">
                    <em>모델 없음</em>
                  </MenuItem>
                  {CANDI_MODEL_LIST.map((model) => (
                    <MenuItem key={model} value={model}>
                      {model}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Box>

            {/* 모델 정보 설명 */}
            <Box
              sx={{
                mt: 3,
                p: 3,
                background: 'linear-gradient(135deg, rgba(102, 126, 234, 0.08) 0%, rgba(118, 75, 162, 0.08) 100%)',
                borderRadius: 3,
                border: '1px solid rgba(102, 126, 234, 0.2)'
              }}
            >
              <Typography
                variant="caption"
                sx={{
                  color: '#4a5568',
                  display: 'block',
                  fontWeight: 600,
                  mb: 1
                }}
              >
                <strong style={{ color: '#667eea' }}>추천 모델:</strong> 사용자 벡터와 영화 벡터의 내적으로 후보를 만들고 그 점수로 순위를 정합니다.
                영화 벡터는 pgvector 에서 검색합니다.
              </Typography>
            </Box>
          </Box>
        </Fade>
      </Box>

      {/* 모델 배포 모니터링 모달 */}
      <ModelDeploymentMonitor
        open={monitorOpen}
        modelType={monitorModelType}
        targetModel={monitorTargetModel}
        operation={monitorOperation}
        onComplete={handleMonitorComplete}
        onError={handleMonitorError}
      />
    </LocalizationProvider>
  );
}
