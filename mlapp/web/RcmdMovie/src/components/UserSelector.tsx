import { useState, useEffect } from 'react';
import {
  Drawer,
  Box,
  Typography,
  IconButton,
  List,
  ListItem,
  ListItemButton,
  ListItemText,
  Divider,
  CircularProgress,
  Alert,
  Chip
} from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import PersonIcon from '@mui/icons-material/Person';
import { userApi } from '../api/clients';

interface User {
  user_id: number;
  rating_count: number;
}

interface UserSelectorProps {
  open: boolean;
  onClose: () => void;
  onUserSelect: (userId: number) => void;
  selectedUserId?: number;
}

const UserSelector = ({ open, onClose, onUserSelect, selectedUserId }: UserSelectorProps) => {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      fetchActiveUsers();
    }
  }, [open]);

  const fetchActiveUsers = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await userApi.userRecentGet();
      setUsers(response.data as User[]);
    } catch (err: any) {
      console.error('Failed to fetch active users:', err);
      setError(err.response?.data?.message || '사용자 목록을 불러올 수 없습니다.');
    } finally {
      setLoading(false);
    }
  };

  const handleUserClick = (userId: number) => {
    onUserSelect(userId);
    onClose();
  };

  return (
    <Drawer
      anchor="right"
      open={open}
      onClose={onClose}
      sx={{
        '& .MuiDrawer-paper': {
          width: { xs: '80%', sm: 350 },
          maxWidth: '100%'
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
            p: 3,
            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            color: 'white',
            boxShadow: '0 4px 20px rgba(102, 126, 234, 0.3)'
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
            <PersonIcon sx={{ fontSize: 28 }} />
            <Typography variant="h6" sx={{ fontWeight: 700 }}>
              사용자 선택
            </Typography>
          </Box>
          <IconButton
            edge="end"
            sx={{
              color: 'white',
              '&:hover': {
                bgcolor: 'rgba(255, 255, 255, 0.1)',
                transform: 'rotate(90deg)',
              },
              transition: 'all 0.3s ease'
            }}
            onClick={onClose}
            aria-label="close"
          >
            <CloseIcon />
          </IconButton>
        </Box>

        <Divider sx={{ borderColor: 'rgba(0, 0, 0, 0.08)' }} />

        {/* Content */}
        <Box sx={{ flex: 1, overflow: 'auto', p: 2 }}>
          <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
            최근 활동이 많은 사용자 (최대 30명)
          </Typography>

          {loading && (
            <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
              <CircularProgress />
            </Box>
          )}

          {error && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {error}
            </Alert>
          )}

          {!loading && !error && users.length === 0 && (
            <Alert severity="info">
              활동 중인 사용자가 없습니다.
            </Alert>
          )}

          {!loading && !error && users.length > 0 && (
            <List sx={{ px: 1 }}>
              {users.map((user, index) => (
                <ListItem
                  key={user.user_id}
                  disablePadding
                  sx={{ mb: 1 }}
                  secondaryAction={
                    <Chip
                      label={`${user.rating_count}개`}
                      size="small"
                      sx={{
                        background: selectedUserId === user.user_id
                          ? 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)'
                          : 'rgba(0, 0, 0, 0.08)',
                        color: selectedUserId === user.user_id ? 'white' : 'inherit',
                        fontWeight: 600
                      }}
                    />
                  }
                >
                  <ListItemButton
                    selected={selectedUserId === user.user_id}
                    onClick={() => handleUserClick(user.user_id)}
                    sx={{
                      borderRadius: 2,
                      transition: 'all 0.3s ease',
                      '&.Mui-selected': {
                        background: 'linear-gradient(135deg, rgba(102, 126, 234, 0.15) 0%, rgba(118, 75, 162, 0.15) 100%)',
                        border: '2px solid rgba(102, 126, 234, 0.5)',
                        '&:hover': {
                          background: 'linear-gradient(135deg, rgba(102, 126, 234, 0.2) 0%, rgba(118, 75, 162, 0.2) 100%)',
                        }
                      },
                      '&:hover': {
                        transform: 'translateX(4px)',
                        bgcolor: 'rgba(102, 126, 234, 0.05)',
                      }
                    }}
                  >
                    <ListItemText
                      primary={
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                          <Chip
                            label={`#${index + 1}`}
                            size="small"
                            sx={{
                              minWidth: 45,
                              background: selectedUserId === user.user_id
                                ? 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)'
                                : 'rgba(0, 0, 0, 0.08)',
                              color: selectedUserId === user.user_id ? 'white' : 'inherit',
                              fontWeight: 600,
                              border: 'none'
                            }}
                          />
                          <Typography variant="body1" fontWeight="600" color={selectedUserId === user.user_id ? '#667eea' : 'inherit'}>
                            사용자 {user.user_id}
                          </Typography>
                        </Box>
                      }
                      secondary={`평점 ${user.rating_count}개 등록`}
                    />
                  </ListItemButton>
                </ListItem>
              ))}
            </List>
          )}
        </Box>
      </Box>
    </Drawer>
  );
};

export default UserSelector;
