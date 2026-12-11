import { useState, useEffect, useRef } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  Box,
  Typography,
  LinearProgress,
  Chip,
  Alert,
  List,
  ListItem,
  ListItemText,
  ListItemIcon,
  Divider,
  CircularProgress
} from '@mui/material';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import ErrorIcon from '@mui/icons-material/Error';
import HourglassEmptyIcon from '@mui/icons-material/HourglassEmpty';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';
import CloudDoneIcon from '@mui/icons-material/CloudDone';
import { mlModelStatusApi, } from '../api/clients';
import { MLModelStatusResponse } from 'standalone_api_ts';

interface ModelDeploymentMonitorProps {
  open: boolean;
  modelType: 'candi' | 'ranking';
  targetModel: string;
  operation: 'change' | 'unload';
  onComplete: () => void;
  onError: (error: string) => void;
}

const STATUS_COLORS = {
  no_model: 'default',
  deployed: 'success',
  partial: 'warning',
  deploying: 'info',
  unloading: 'warning'
} as const;

const STATUS_ICONS = {
  no_model: <HourglassEmptyIcon />,
  deployed: <CloudDoneIcon />,
  partial: <ErrorIcon />,
  deploying: <CloudUploadIcon />,
  unloading: <HourglassEmptyIcon />
} as const;

export default function ModelDeploymentMonitor({
  open,
  modelType,
  targetModel,
  operation,
  onComplete,
  onError
}: ModelDeploymentMonitorProps) {
  const [status, setStatus] = useState<MLModelStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const pollingInterval = useRef<NodeJS.Timeout | null>(null);
  const [elapsedTime, setElapsedTime] = useState(0);
  const startTimeRef = useRef<number>(Date.now());
  const [failureCount, setFailureCount] = useState(0);
  // 모델 상태 조회
  const fetchStatus = async () => {
    try {
      const response = await mlModelStatusApi.mlModelStatusModelTypeGet(modelType as any);
      setStatus(response.data);
      setLoading(false);
      // 성공 시 실패 카운터 초기화
      setFailureCount(0);
      // 배포 완료 확인
      if (response.data.deployment_status) {
        const deploymentStatus = response.data.deployment_status.status;
        // 로드 실패 (ml_api status=error)
        if (deploymentStatus === 'error') {
          stopPolling();
          onError(response.data.deployment_status.message || '모델 로드에 실패했습니다.');
          return;
        }
        // 진행 중인 작업이 없고, 배포 상태가 deployed이면 완료
        if (deploymentStatus === 'deployed') {
          if (operation === 'change' && response.data.current_model === targetModel) {
            // 모델 변경 완료
            stopPolling();
            onComplete();
          }
        }

        // 진행 중인 작업이 없고, 모델이 없으면 언로드 완료
        if (!response.data.current_model && operation === 'unload') {
          stopPolling();
          onComplete();
        }
      }
    } catch (err: any) {
      console.error('Failed to fetch model status:', err);
      setFailureCount(prev => {
        const newCount = prev + 1;
        // 실패 회수가 3 이상이면 중지
        if (newCount >= 3) {
          setError(err.response?.data?.error || '상태 조회에 실패했습니다.');
          setLoading(false);
          stopPolling();
          onError(err.response?.data?.error || '상태 조회에 실패했습니다.');
        }
        return newCount;
      });
    }
  };

  // 폴링 시작
  const startPolling = () => {
    fetchStatus();
    pollingInterval.current = setInterval(fetchStatus, 2000); // 2초마다 폴링
  };

  // 폴링 중지
  const stopPolling = () => {
    if (pollingInterval.current) {
      clearInterval(pollingInterval.current);
      pollingInterval.current = null;
    }
  };

  // 경과 시간 업데이트
  useEffect(() => {
    if (!open) return;

    const timer = setInterval(() => {
      setElapsedTime(Math.floor((Date.now() - startTimeRef.current) / 1000));
    }, 1000);

    return () => clearInterval(timer);
  }, [open]);

  // 컴포넌트 마운트 시 폴링 시작
  useEffect(() => {
    if (open) {
      startTimeRef.current = Date.now();
      setElapsedTime(0);
      setLoading(true);
      setError(null);
      setFailureCount(0); // 실패 카운터 초기화
      startPolling();
    } else {
      stopPolling();
    }

    return () => {
      stopPolling();
    };
  }, [open, modelType, targetModel]);

  // 진행률 계산
  const getProgress = (): number => {
    if (!status?.deployment_status?.progress) return 0;

    const [completed, total] = status.deployment_status.progress.split('/').map(Number);
    if (total === 0) return 0;

    return (completed / total) * 100;
  };

  // 서버별 상태 표시
  const renderServerStatus = () => {
    if (!status?.servers) return null;

    const servers = Object.entries(status.servers);
    if (servers.length === 0) {
      return (
        <Alert severity="warning" sx={{ mt: 2 }}>
          등록된 ML API 서버가 없습니다.
        </Alert>
      );
    }

    return (
      <List dense sx={{ mt: 2 }}>
        {servers.map(([serverId, models]) => {
          const hasTargetModel = targetModel in models && models[targetModel] === 'on';
          const isComplete = operation === 'change' ? hasTargetModel : !hasTargetModel;

          return (
            <ListItem key={serverId}>
              <ListItemIcon>
                {isComplete ? (
                  <CheckCircleIcon color="success" />
                ) : (
                  <CircularProgress size={24} />
                )}
              </ListItemIcon>
              <ListItemText
                primary={
                  <Typography variant="body2" sx={{ fontFamily: 'monospace' }}>
                    {serverId.substring(0, 8)}...
                  </Typography>
                }
                secondary={
                  Object.entries(models)
                    .map(([modelName, modelStatus]) => `${modelName}: ${modelStatus}`)
                    .join(', ')
                }
              />
            </ListItem>
          );
        })}
      </List>
    );
  };

  return (
    <Dialog
      open={open}
      maxWidth="sm"
      fullWidth
      disableEscapeKeyDown
      onClose={(event, reason) => {
        // backdrop 클릭이나 ESC 키로 닫기 방지
        if (reason === 'backdropClick' || reason === 'escapeKeyDown') {
          return;
        }
      }}
    >
      <DialogTitle>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <Typography variant="h6">
            {operation === 'change' ? '모델 배포 중' : '모델 언로드 중'}
          </Typography>
          <Chip
            label={`${Math.floor(elapsedTime / 60)}:${(elapsedTime % 60).toString().padStart(2, '0')}`}
            size="small"
            color="primary"
          />
        </Box>
      </DialogTitle>
      <DialogContent>
        {loading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
            <CircularProgress />
          </Box>
        ) : error ? (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        ) : (
          <>
            {/* 현재 상태 */}
            <Box sx={{ mb: 3 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <Typography variant="subtitle2" sx={{ mr: 2 }}>
                  모델 타입:
                </Typography>
                <Chip label={modelType} size="small" color="primary" />
              </Box>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <Typography variant="subtitle2" sx={{ mr: 2 }}>
                  대상 모델:
                </Typography>
                <Chip label={targetModel} size="small" color="secondary" />
              </Box>
              {status?.current_model && (
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                  <Typography variant="subtitle2" sx={{ mr: 2 }}>
                    현재 모델:
                  </Typography>
                  <Chip label={status.current_model} size="small" />
                </Box>
              )}
            </Box>

            <Divider sx={{ my: 2 }} />

            {/* 배포 상태 */}
            {status?.deployment_status && (
              <Box sx={{ mb: 3 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                  <Box sx={{ mr: 2 }}>
                    {STATUS_ICONS[status.deployment_status.status as keyof typeof STATUS_ICONS]}
                  </Box>
                  <Chip
                    label={status.deployment_status.status}
                    color={STATUS_COLORS[status.deployment_status.status as keyof typeof STATUS_COLORS] as any}
                    size="small"
                  />
                </Box>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                  {status.deployment_status.message}
                </Typography>
                <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
                  <Box sx={{ flex: 1, mr: 2 }}>
                    <LinearProgress
                      variant="determinate"
                      value={getProgress()}
                      sx={{
                        height: 8,
                        borderRadius: 1,
                        backgroundColor: 'rgba(0, 0, 0, 0.1)',
                        '& .MuiLinearProgress-bar': {
                          borderRadius: 1
                        }
                      }}
                    />
                  </Box>
                  <Typography variant="body2" sx={{ minWidth: 50 }}>
                    {status.deployment_status.progress}
                  </Typography>
                </Box>
              </Box>
            )}

            <Divider sx={{ my: 2 }} />

            {/* 서버별 상태 */}
            <Typography variant="subtitle2" sx={{ mb: 1 }}>
              서버별 상태 ({status?.total_servers || 0}개 서버)
            </Typography>
            {renderServerStatus()}

            {/* 진행 중인 작업 */}
            {status?.ongoing_operation && (
              <Alert severity="info" sx={{ mt: 2 }}>
                진행 중: {status.ongoing_operation.operation} - {status.ongoing_operation.target_model}
              </Alert>
            )}
          </>
        )}
      </DialogContent>
    </Dialog>
  );
}
