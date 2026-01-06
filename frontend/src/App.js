import React, { useState, useEffect } from 'react';
import {
  Container,
  Paper,
  Typography,
  Box,
  Alert,
  Snackbar,
  AppBar,
  Toolbar,
  Chip
} from '@mui/material';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';

// 導入組件
import TutorChatInterface from './components/TutorChatInterface';
import SubjectSelector from './components/SubjectSelector';
import ApiService, { ApiUtils } from './services/api';

// 創建主題
const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: '#2e7d32', // 綠色主題 - 教育感
    },
    secondary: {
      main: '#1976d2',
    },
    background: {
      default: '#f5f5f5',
    },
  },
});

function App() {
  // 狀態管理
  const [sessionId, setSessionId] = useState('');
  const [apiStatus, setApiStatus] = useState('checking');
  const [voiceStatus, setVoiceStatus] = useState('checking');
  const [error, setError] = useState('');

  // 家教狀態
  const [currentSubject, setCurrentSubject] = useState('chinese');
  const [currentLevel, setCurrentLevel] = useState('junior');
  const [subjects, setSubjects] = useState({});

  // 初始化
  useEffect(() => {
    initializeApp();
  }, []);

  const initializeApp = async () => {
    try {
      // 生成會話ID
      const newSessionId = ApiUtils.generateSessionId();
      setSessionId(newSessionId);
      console.log('生成會話ID:', newSessionId);

      // 檢查 API 連接
      console.log('檢查 API 連接...');
      const isAvailable = await ApiUtils.isApiAvailable();
      setApiStatus(isAvailable ? 'connected' : 'disconnected');

      if (isAvailable) {
        console.log('API 連接成功');
        
        // 載入學科列表
        try {
          const subjectsResult = await ApiService.getTutorSubjects();
          if (subjectsResult.success && subjectsResult.data.data) {
            setSubjects(subjectsResult.data.data.subjects || {});
            console.log('學科列表載入成功');
          }
        } catch (error) {
          console.warn('載入學科列表失敗:', error.message);
        }

        // 檢查語音服務狀態
        try {
          const voiceResult = await ApiService.getVoiceStatus();
          setVoiceStatus(voiceResult.success ? 'available' : 'unavailable');
          console.log('語音服務狀態:', voiceResult.success ? '可用' : '不可用');
        } catch (error) {
          console.warn('語音服務檢查失敗:', error.message);
          setVoiceStatus('unavailable');
        }
      } else {
        console.warn('API 連接失敗');
        setError('無法連接到後端服務，請確認服務是否運行');
      }
    } catch (error) {
      console.error('初始化失敗:', error);
      setApiStatus('error');
      setError('應用初始化失敗: ' + error.message);
    }
  };

  // 處理學科切換
  const handleSubjectChange = async (subject, level) => {
    try {
      console.log(`切換學科: ${subject} (${level})`);
      setCurrentSubject(subject);
      setCurrentLevel(level);

      // 調用 API 切換學科
      if (apiStatus === 'connected') {
        await ApiService.changeTutorSubject(sessionId, subject, level);
        console.log('學科切換成功');
      }
    } catch (error) {
      console.error('切換學科失敗:', error);
      setError('切換學科失敗: ' + error.message);
    }
  };

  // 關閉錯誤提示
  const handleCloseError = () => {
    setError('');
  };

  // 獲取學科和程度的中文名稱
  const getSubjectName = (subjectId) => {
    return subjects[subjectId]?.name || subjectId;
  };

  const getLevelName = (levelId) => {
    const levelNames = {
      'elementary': '國小',
      'junior': '國中',
      'senior': '高中'
    };
    return levelNames[levelId] || levelId;
  };

  // 獲取狀態指示器
  const getStatusIndicator = () => {
    if (apiStatus === 'connected') {
      return (
        <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>

        </Box>
      );
    } else if (apiStatus === 'disconnected') {
      return (
        <Chip 
          label="服務未連接" 
          color="error" 
          size="small" 
        />
      );
    } else {
      return (
        <Chip 
          label="檢查中..." 
          color="default" 
          size="small" 
        />
      );
    }
  };

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Box sx={{ flexGrow: 1, minHeight: '100vh' }}>
        {/* 頂部導航欄 */}
        <AppBar position="static" elevation={2}>
          <Toolbar>
            <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
              AI 虛擬家教
            </Typography>
            
            {/* 狀態指示器 */}
            <Box sx={{ mr: 2 }}>
              {getStatusIndicator()}
            </Box>
          </Toolbar>
        </AppBar>

        {/* 主要內容區域 */}
        <Container maxWidth="lg" sx={{ py: 3 }}>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3 }}>
            {/* 歡迎信息 */}
            <Paper 
              elevation={3} 
              sx={{ 
                p: 4, 
                textAlign: 'center', 
                background: 'linear-gradient(135deg, #2e7d32 0%, #4caf50 100%)', 
                color: 'white',
                borderRadius: 2
              }}
            >
              <Typography variant="h3" gutterBottom sx={{ fontWeight: 'bold' }}>
                AI 虛擬家教
              </Typography>
              <Typography variant="h6" sx={{ mb: 2, opacity: 0.9 }}>
                專業的學科輔導，支援語音互動
              </Typography>
              <Typography variant="body1" sx={{ opacity: 0.8 }}>
                選擇學科和程度，開始你的學習之旅！支援國文、英文、數學、社會、自然五大學科
              </Typography>
              
              {/* 當前設置顯示 */}
              <Box sx={{ mt: 2, display: 'flex', justifyContent: 'center', gap: 2, flexWrap: 'wrap' }}>
                <Chip 
                  label={`學科: ${getSubjectName(currentSubject)}`}
                  sx={{ 
                    bgcolor: 'rgba(255,255,255,0.2)', 
                    color: 'white',
                    fontWeight: 'bold'
                  }}
                />
                <Chip 
                  label={`程度: ${getLevelName(currentLevel)}`}
                  sx={{ 
                    bgcolor: 'rgba(255,255,255,0.2)', 
                    color: 'white',
                    fontWeight: 'bold'
                  }}
                />
              </Box>
            </Paper>

            {/* 學科選擇器 */}
            <Paper elevation={2} sx={{ p: 3, borderRadius: 2 }}>
              <Typography 
                variant="h6" 
                gutterBottom 
                sx={{ 
                  color: 'primary.main',
                  fontWeight: 'bold'
                }}
              >
                學科設置
              </Typography>
              <SubjectSelector
                currentSubject={currentSubject}
                currentLevel={currentLevel}
                onSubjectChange={handleSubjectChange}
                subjects={subjects}
              />
            </Paper>

            {/* 家教聊天界面 */}
            <TutorChatInterface
              sessionId={sessionId}
              subject={currentSubject}
              level={currentLevel}
              subjectName={getSubjectName(currentSubject)}
              levelName={getLevelName(currentLevel)}
              apiStatus={apiStatus}
              voiceStatus={voiceStatus}
            />

            {/* 功能說明 */}
            {apiStatus === 'disconnected' && (
              <Paper elevation={1} sx={{ p: 3, borderRadius: 2 }}>
                <Alert severity="info">
                  <Typography variant="h6" gutterBottom>
                    離線模式說明
                  </Typography>
                  <Typography variant="body2">
                    當前處於離線模式，您仍然可以：
                  </Typography>
                  <Box component="ul" sx={{ mt: 1, pl: 2 }}>
                    <li>瀏覽學科設置</li>
                    <li>查看界面功能</li>
                    <li>測試語音錄製（如果瀏覽器支援）</li>
                  </Box>
                  <Typography variant="body2" sx={{ mt: 1 }}>
                    請啟動後端服務以使用完整的 AI 家教功能。
                  </Typography>
                </Alert>
              </Paper>
            )}
          </Box>
        </Container>

        {/* 錯誤提示 */}
        <Snackbar
          open={!!error}
          autoHideDuration={6000}
          onClose={handleCloseError}
          anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
        >
          <Alert
            onClose={handleCloseError}
            severity="error"
            variant="filled"
            sx={{ width: '100%' }}
          >
            {error}
          </Alert>
        </Snackbar>
      </Box>
    </ThemeProvider>
  );
}

export default App;