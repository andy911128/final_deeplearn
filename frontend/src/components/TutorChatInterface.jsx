import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Box,
  Paper,
  TextField,
  Button,
  Typography,
  List,
  ListItem,
  Divider,
  Alert,
  CircularProgress,
  IconButton,
  Tooltip
} from '@mui/material';
import {
  Send as SendIcon,
  Clear as ClearIcon,
  Settings as SettingsIcon
} from '@mui/icons-material';
import { useTheme } from '@mui/material/styles';

import ApiService, { ApiUtils } from '../services/api';
import VoiceRecorder from './VoiceRecorder';

const TutorChatInterface = ({ 
  sessionId, 
  currentSubject = 'chinese',
  currentLevel = 'junior',
  subjectName = '國文',
  levelName = '國中',
  onQuestionAsked
}) => {
  const theme = useTheme();
  
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [isConnected, setIsConnected] = useState(false);

  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  // 安全的內容提取函數
  const safeExtractContent = useCallback((content) => {
    console.log('🔍 提取內容:', typeof content, content);
    
    // 如果已經是字符串，直接返回
    if (typeof content === 'string') {
      return content;
    }
    
    // 如果是對象，嘗試提取文本內容
    if (content && typeof content === 'object') {
      // 嘗試各種可能的字段
      if (content.response && typeof content.response === 'string') {
        return content.response;
      }
      if (content.content && typeof content.content === 'string') {
        return content.content;
      }
      if (content.text && typeof content.text === 'string') {
        return content.text;
      }
      if (content.message && typeof content.message === 'string') {
        return content.message;
      }
      
      // 如果對象中有嵌套的 response 對象
      if (content.response && typeof content.response === 'object') {
        return safeExtractContent(content.response);
      }
      
      console.warn('⚠️ 無法從對象中提取文本內容:', content);
      return '抱歉，無法顯示回復內容';
    }
    
    // 其他情況轉換為字符串
    return String(content || '');
  }, []);

  // 安全的錯誤設置函數
  const safeSetError = useCallback((errorValue) => {
    if (!errorValue) {
      setError(null);
      return;
    }
    
    let errorMessage = '';
    if (typeof errorValue === 'string') {
      errorMessage = errorValue;
    } else if (errorValue && typeof errorValue === 'object') {
      errorMessage = errorValue.message || errorValue.error || JSON.stringify(errorValue);
    } else {
      errorMessage = String(errorValue);
    }
    
    setError(errorMessage);
  }, []);

  // 添加歡迎消息
  useEffect(() => {
    const welcomeMessage = {
      id: Date.now(),
      role: 'assistant',
      content: `你好！我是你的${subjectName}老師 \n\n我可以幫你解答${levelName}程度的${subjectName}問題，包括：\n• 概念解釋\n• 解題指導\n• 作業輔導\n• 學習建議\n\n有什麼問題儘管問我吧！`,
      timestamp: new Date().toLocaleTimeString()
    };

    setMessages([welcomeMessage]);
  }, [currentSubject, currentLevel, subjectName, levelName]);

  // 當消息更新時滾動到底部
  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  // 檢查 API 連接
  useEffect(() => {
    const checkConnection = async () => {
      console.log('🔍 開始檢查 API 連接...');
      
      try {
        const result = await ApiService.testConnection();
        console.log('🌐 連接測試結果:', result);
        
        setIsConnected(result.success);
        
        if (!result.success) {
          const errorMsg = '無法連接到後端服務，請確認服務器是否運行';
          console.log('❌ 連接失敗:', errorMsg);
          safeSetError(errorMsg);
        } else {
          console.log('✅ API 連接正常');
          safeSetError(null);
        }
      } catch (err) {
        console.error('💥 連接檢查出錯:', err);
        setIsConnected(false);
        safeSetError('API 連接檢查失敗');
      }
    };

    checkConnection();
    const interval = setInterval(() => {
      console.log('⏰ 定期檢查 API 連接...');
      checkConnection();
    }, 30000);
    
    return () => {
      console.log('🧹 清理連接檢查定時器');
      clearInterval(interval);
    };
  }, [safeSetError]);

  // 發送消息
  const handleSendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage = inputMessage.trim();
    console.log('🚀 開始發送消息流程');
    console.log('輸入消息:', userMessage);
    console.log('當前狀態:', { isLoading, isConnected, sessionId, currentSubject, currentLevel });

    setInputMessage('');
    safeSetError(null);
    setIsLoading(true);

    const newUserMessage = {
      id: Date.now(),
      role: 'user',
      content: userMessage,
      timestamp: new Date().toLocaleTimeString()
    };

    console.log('📝 添加用戶消息:', newUserMessage);
    setMessages(prev => [...prev, newUserMessage]);

    try {
      console.log('🌐 準備調用 API...');
      
      // 修正 API 請求參數
      const requestData = {
        message: userMessage,
        session_id: sessionId,
        subject: currentSubject,  // 使用 subject 而不是 scenario
        level: currentLevel       // 使用 level 而不是 difficulty
      };
      
      console.log('📤 API 請求數據:', requestData);

      // 使用 ApiService 調用家教 API
      const result = await ApiService.askTutor(requestData);

      console.log('📥 API 響應:', result);
      console.log('📊 響應數據結構:', JSON.stringify(result, null, 2));

      if (result.success && result.data) {
        console.log('✅ API 調用成功');
        
        // 安全地提取響應數據
        let responseData = result.data;
        
        // 如果有嵌套的 data 字段
        if (responseData.data) {
          responseData = responseData.data;
        }
        
        console.log('🔍 處理後的響應數據:', responseData);
        console.log('🔍 響應數據類型:', typeof responseData);

        // 使用安全提取函數獲取 AI 回復
        let aiResponse = '';
        
        if (responseData.response) {
          aiResponse = safeExtractContent(responseData.response);
        } else if (responseData.content) {
          aiResponse = safeExtractContent(responseData.content);
        } else if (responseData.text) {
          aiResponse = safeExtractContent(responseData.text);
        } else {
          // 如果整個 responseData 就是回復內容
          aiResponse = safeExtractContent(responseData);
        }

        console.log('📝 最終 AI 回復:', aiResponse);
        console.log('📝 AI 回復類型:', typeof aiResponse);

        // 確保 AI 回復是字符串且不為空
        if (!aiResponse || typeof aiResponse !== 'string' || aiResponse.trim() === '') {
          console.error('❌ AI 回復內容無效:', aiResponse);
          aiResponse = '老師暫時無法回應，請稍後再試';
        }

        const aiMessage = {
          id: Date.now() + 1,
          role: 'assistant',
          content: aiResponse, // 確保這裡是字符串
          timestamp: new Date().toLocaleTimeString()
        };

        console.log('🤖 準備添加 AI 消息:', aiMessage);
        console.log('🤖 AI 消息內容類型:', typeof aiMessage.content);

        setMessages(prev => {
          const newMessages = [...prev, aiMessage];
          console.log('📋 更新後的消息列表:', newMessages);
          
          if (onQuestionAsked) {
            onQuestionAsked();
          }
          
          return newMessages;
        });
      } else {
        console.error('❌ API 調用失敗:', result);
        const errorMsg = result.message || result.error || 'API 調用失敗';
        throw new Error(errorMsg);
      }
    } catch (err) {
      console.error('💥 發送消息失敗:', err);
      safeSetError(ApiUtils.formatError(err));
      
      // 添加錯誤消息到聊天中
      const errorMessage = {
        id: Date.now() + 2,
        role: 'assistant',
        content: '抱歉，我現在無法回應您的問題。請稍後再試。',
        timestamp: new Date().toLocaleTimeString(),
        isError: true
      };
      
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      console.log('🏁 消息發送流程結束');
      setIsLoading(false);
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  };

  const handleKeyPress = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      handleSendMessage();
    }
  };

  const handleClearChat = async () => {
    try {
      const welcomeMessage = {
        id: Date.now(),
        role: 'assistant',
        content: `重新開始學習！我是你的${subjectName}老師，有什麼${subjectName}問題要問我嗎？ `,
        timestamp: new Date().toLocaleTimeString()
      };
      
      setMessages([welcomeMessage]);
      safeSetError(null);
    } catch (err) {
      safeSetError('清除聊天記錄失敗');
    }
  };

  const handleVoiceInput = async (audioBlob) => {
    try {
      console.log('🎤 開始處理語音輸入...');
      setIsLoading(true);
      safeSetError(null);

      const audioFile = new File([audioBlob], 'recording.webm', {
        type: 'audio/webm'
      });

      const result = await ApiService.transcribeAudio(audioFile);
      
      console.log('📥 語音 API 響應:', result);

      if (result.success && result.data) {
        const transcribedText = safeExtractContent(result.data.text || result.data);
        console.log('✅ 識別到的文字:', transcribedText);

        if (transcribedText && transcribedText.trim()) {
          setInputMessage(transcribedText.trim());
        } else {
          safeSetError('未識別到有效的語音內容，請重試');
        }
      } else {
        throw new Error(result.message || '語音識別失敗');
      }
    } catch (err) {
      console.error('💥 語音輸入失敗:', err);
      safeSetError(ApiUtils.formatError(err));
    } finally {
      setIsLoading(false);
    }
  };

  const getMessageStyles = (role, isError = false) => {
    const isDark = theme.palette.mode === 'dark';
    
    if (isError) {
      return {
        bgcolor: theme.palette.error.light,
        color: theme.palette.error.contrastText,
        borderRadius: '18px 18px 18px 4px',
        border: `1px solid ${theme.palette.error.main}`,
      };
    }
    
    if (role === 'user') {
      return {
        bgcolor: theme.palette.primary.main,
        color: theme.palette.primary.contrastText,
        borderRadius: '18px 18px 4px 18px',
      };
    } else {
      return {
        bgcolor: isDark ? theme.palette.grey[800] : theme.palette.grey[100],
        color: isDark ? theme.palette.grey[100] : theme.palette.grey[900],
        borderRadius: '18px 18px 18px 4px',
        border: isDark ? `1px solid ${theme.palette.grey[700]}` : `1px solid ${theme.palette.grey[300]}`,
      };
    }
  };

  const getTimestampStyles = (role, isError = false) => {
    const isDark = theme.palette.mode === 'dark';
    
    if (isError) {
      return {
        color: theme.palette.error.contrastText,
        opacity: 0.8
      };
    }
    
    if (role === 'user') {
      return {
        color: theme.palette.primary.contrastText,
        opacity: 0.8
      };
    } else {
      return {
        color: isDark ? theme.palette.grey[400] : theme.palette.grey[600],
        opacity: 0.9
      };
    }
  };

  const renderMessage = (message) => {
    // 確保消息內容是字符串
    const messageContent = safeExtractContent(message.content);
    
    console.log(' 渲染消息:', {
      id: message.id,
      role: message.role,
      contentType: typeof messageContent,
      content: messageContent
    });

    return (
      <ListItem
        key={message.id}
        sx={{
          flexDirection: 'column',
          alignItems: message.role === 'user' ? 'flex-end' : 'flex-start',
          mb: 2,
          px: 2
        }}
      >
        <Paper
          elevation={2}
          sx={{
            p: 2,
            maxWidth: '75%',
            minWidth: '120px',
            ...getMessageStyles(message.role, message.isError),
            boxShadow: theme.palette.mode === 'dark' 
              ? '0 2px 8px rgba(0,0,0,0.3)' 
              : '0 2px 8px rgba(0,0,0,0.1)',
          }}
        >
          <Typography
            variant="body1"
            sx={{
              wordBreak: 'break-word',
              lineHeight: 1.5,
              mb: 0.5,
              whiteSpace: 'pre-line'
            }}
          >
            {messageContent}
          </Typography>
          
          <Typography
            variant="caption"
            sx={{
              ...getTimestampStyles(message.role, message.isError),
              display: 'block',
              textAlign: message.role === 'user' ? 'right' : 'left',
              mt: 0.5
            }}
          >
            {message.timestamp}
          </Typography>
        </Paper>
      </ListItem>
    );
  };

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* 頭部狀態欄 */}
      <Paper 
        elevation={1} 
        sx={{ 
          p: 2, 
          mb: 2,
          bgcolor: theme.palette.mode === 'dark' ? theme.palette.grey[900] : theme.palette.grey[50],
          borderRadius: 2
        }}
      >
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Typography variant="h6" sx={{ fontWeight: 600 }}>
             {subjectName}老師 ({levelName})
          </Typography>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Typography 
              variant="body2" 
              sx={{ 
                color: theme.palette.text.secondary,
                bgcolor: theme.palette.mode === 'dark' ? theme.palette.grey[800] : theme.palette.grey[200],
                px: 1.5,
                py: 0.5,
                borderRadius: 1,
                fontSize: '0.75rem'
              }}
            >
              學科: {subjectName} | 程度: {levelName}
            </Typography>
            <Tooltip title="學科設置">
              <IconButton size="small">
                <SettingsIcon />
              </IconButton>
            </Tooltip>
            <Tooltip title="清除聊天">
              <IconButton onClick={handleClearChat} size="small">
                <ClearIcon />
              </IconButton>
            </Tooltip>
          </Box>
        </Box>
        
        {/* 連接狀態指示器 */}
        <Box sx={{ mt: 1 }}>
          <Typography
            variant="caption"
            sx={{
              color: isConnected ? theme.palette.success.main : theme.palette.error.main,
              display: 'flex',
              alignItems: 'center',
              gap: 0.5,
              fontWeight: 500
            }}
          >
            <Box
              sx={{
                width: 8,
                height: 8,
                borderRadius: '50%',
                bgcolor: isConnected ? theme.palette.success.main : theme.palette.error.main,
                boxShadow: `0 0 4px ${isConnected ? theme.palette.success.main : theme.palette.error.main}`
              }}
            />
            {isConnected ? '已連接' : '連接中斷'}
          </Typography>
        </Box>
      </Paper>

      {/* 錯誤提示 */}
      {error && (
        <Alert 
          severity="error" 
          sx={{ mb: 2, borderRadius: 2 }} 
          onClose={() => safeSetError(null)}
        >
          {error}
        </Alert>
      )}

      {/* 聊天消息區域 */}
      <Paper
        elevation={1}
        sx={{
          flex: 1,
          overflow: 'hidden',
          display: 'flex',
          flexDirection: 'column',
          borderRadius: 2,
          bgcolor: theme.palette.mode === 'dark' ? theme.palette.grey[900] : '#ffffff'
        }}
      >
        <Box 
          sx={{ 
            flex: 1, 
            overflow: 'auto', 
            py: 1,
            bgcolor: theme.palette.mode === 'dark' ? theme.palette.grey[900] : theme.palette.grey[50]
          }}
        >
          {messages.length === 0 ? (
            <Box
              sx={{
                display: 'flex',
                justifyContent: 'center',
                alignItems: 'center',
                height: '100%',
                color: theme.palette.text.secondary
              }}
            >
              <Box sx={{ textAlign: 'center' }}>
                <Typography variant="h6" sx={{ mb: 1, opacity: 0.7 }}>
                  💬
                </Typography>
                <Typography variant="body1">
                  向{subjectName}老師提問吧！
                </Typography>
                <Typography variant="body2" sx={{ mt: 1, opacity: 0.6 }}>
                  有任何{subjectName}問題都可以問我
                </Typography>
              </Box>
            </Box>
          ) : (
            <List sx={{ p: 0 }}>
              {messages.map(renderMessage)}
              <div ref={messagesEndRef} />
            </List>
          )}
        </Box>

        <Divider />

        {/* 輸入區域 */}
        <Box 
          sx={{ 
            p: 2,
            bgcolor: theme.palette.mode === 'dark' ? theme.palette.grey[800] : '#ffffff'
          }}
        >
          <Box sx={{ display: 'flex', gap: 1, alignItems: 'flex-end' }}>
            {/* 語音錄製按鈕 */}
            <VoiceRecorder
              onRecordingComplete={handleVoiceInput}
              disabled={isLoading || !isConnected}
            />

            {/* 文字輸入框 */}
            <TextField
              ref={inputRef}
              fullWidth
              multiline
              maxRows={4}
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder={`向${subjectName}老師提問...`}
              disabled={isLoading || !isConnected}
              variant="outlined"
              size="small"
              sx={{
                '& .MuiOutlinedInput-root': {
                  borderRadius: 3,
                  bgcolor: theme.palette.mode === 'dark' ? theme.palette.grey[700] : theme.palette.grey[50],
                }
              }}
            />

            {/* 發送按鈕 */}
            <Button
              variant="contained"
              onClick={handleSendMessage}
              disabled={!inputMessage.trim() || isLoading || !isConnected}
              sx={{ 
                minWidth: 'auto', 
                px: 2,
                borderRadius: 3,
                height: '40px'
              }}
            >
              {isLoading ? (
                <CircularProgress size={20} color="inherit" />
              ) : (
                <SendIcon />
              )}
            </Button>
          </Box>
        </Box>
      </Paper>
    </Box>
  );
};

export default TutorChatInterface;