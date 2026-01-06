import React, { useState, useRef, useCallback } from 'react';
import { IconButton, Tooltip, Box, Typography, Alert } from '@mui/material';
import {
  Mic as MicIcon,
  Stop as StopIcon,
  MicOff as MicOffIcon
} from '@mui/icons-material';

const VoiceRecorder = ({ onRecordingComplete, disabled = false }) => {
  const [isRecording, setIsRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [error, setError] = useState(null);
  const [isProcessing, setIsProcessing] = useState(false);

  const mediaRecorderRef = useRef(null);
  const streamRef = useRef(null);
  const timerRef = useRef(null);  
  const chunksRef = useRef([]);

  // 檢測虛擬機環境
  const detectVirtualMachine = () => {
    const userAgent = navigator.userAgent.toLowerCase();
    const isVM = userAgent.includes('virtualbox') || 
                 userAgent.includes('vmware') || 
                 userAgent.includes('qemu') ||
                 navigator.hardwareConcurrency <= 2; // 簡單的虛擬機檢測
    return isVM;
  };

  // 轉換音頻格式（虛擬機兼容性）
  const convertAudioForVM = async (audioBlob) => {
    try {
      // 創建音頻上下文
      const audioContext = new (window.AudioContext || window.webkitAudioContext)();
      
      // 讀取音頻數據
      const arrayBuffer = await audioBlob.arrayBuffer();
      const audioBuffer = await audioContext.decodeAudioData(arrayBuffer);
      
      // 轉換為 WAV 格式
      const wavBlob = await audioBufferToWav(audioBuffer);
      return wavBlob;
    } catch (err) {
      console.warn('音頻轉換失敗，使用原始格式:', err);
      return audioBlob;
    }
  };

  // 將 AudioBuffer 轉換為 WAV 格式
  const audioBufferToWav = (audioBuffer) => {
    const length = audioBuffer.length;
    const sampleRate = audioBuffer.sampleRate;
    const numberOfChannels = audioBuffer.numberOfChannels;
    
    // 創建 WAV 文件頭
    const buffer = new ArrayBuffer(44 + length * numberOfChannels * 2);
    const view = new DataView(buffer);
    
    // WAV 文件頭
    const writeString = (offset, string) => {
      for (let i = 0; i < string.length; i++) {
        view.setUint8(offset + i, string.charCodeAt(i));
      }
    };
    
    writeString(0, 'RIFF');
    view.setUint32(4, 36 + length * numberOfChannels * 2, true);
    writeString(8, 'WAVE');
    writeString(12, 'fmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, numberOfChannels, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * numberOfChannels * 2, true);
    view.setUint16(32, numberOfChannels * 2, true);
    view.setUint16(34, 16, true);
    writeString(36, 'data');
    view.setUint32(40, length * numberOfChannels * 2, true);
    
    // 寫入音頻數據
    let offset = 44;
    for (let i = 0; i < length; i++) {
      for (let channel = 0; channel < numberOfChannels; channel++) {
        const sample = Math.max(-1, Math.min(1, audioBuffer.getChannelData(channel)[i]));
        view.setInt16(offset, sample < 0 ? sample * 0x8000 : sample * 0x7FFF, true);
        offset += 2;
      }
    }
    
    return new Blob([buffer], { type: 'audio/wav' });
  };

  // 開始錄音
  const startRecording = useCallback(async () => {
    try {
      setError(null);
      setIsProcessing(false);
      
      console.log('嘗試開始錄音...');
      
      // 檢查瀏覽器支持
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        throw new Error('您的瀏覽器不支援語音錄製功能');
      }
      
      // 請求麥克風權限（虛擬機優化設置）
      const constraints = {
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
          sampleRate: 16000, // 降低採樣率以提高兼容性
          channelCount: 1     // 單聲道
        }
      };
      
      console.log('請求麥克風權限...');
      const stream = await navigator.mediaDevices.getUserMedia(constraints);
      streamRef.current = stream;
      chunksRef.current = [];

      // 檢查支持的 MIME 類型
      let mimeType = 'audio/webm;codecs=opus';
      if (!MediaRecorder.isTypeSupported(mimeType)) {
        mimeType = 'audio/webm';
        if (!MediaRecorder.isTypeSupported(mimeType)) {
          mimeType = 'audio/ogg';
          if (!MediaRecorder.isTypeSupported(mimeType)) {
            mimeType = ''; // 使用默認格式
          }
        }
      }
      
      console.log('使用 MIME 類型:', mimeType);

      // 創建 MediaRecorder
      const mediaRecorder = new MediaRecorder(stream, 
        mimeType ? { mimeType } : undefined
      );
      mediaRecorderRef.current = mediaRecorder;

      // 處理數據
      mediaRecorder.ondataavailable = (event) => {
        console.log('收到音頻數據:', event.data.size, 'bytes');
        if (event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      // 錄音結束處理
      mediaRecorder.onstop = async () => {
        console.log('錄音停止，處理音頻數據...');
        setIsProcessing(true);
        
        try {
          let audioBlob = new Blob(chunksRef.current, {
            type: mimeType || 'audio/webm'
          });
          
          console.log('原始音頻 Blob 大小:', audioBlob.size, 'bytes');
          
          // 如果檢測到虛擬機環境，嘗試轉換格式
          if (detectVirtualMachine()) {
            console.log('檢測到虛擬機環境，嘗試格式轉換...');
            try {
              audioBlob = await convertAudioForVM(audioBlob);
              console.log('轉換後音頻 Blob 大小:', audioBlob.size, 'bytes');
            } catch (convertError) {
              console.warn('格式轉換失敗，使用原始格式:', convertError);
            }
          }
          
          if (onRecordingComplete) {
            await onRecordingComplete(audioBlob);
          }
        } catch (processError) {
          console.error('處理錄音數據失敗:', processError);
          setError('處理錄音數據失敗');
        } finally {
          setIsProcessing(false);
          // 清理資源
          if (streamRef.current) {
            streamRef.current.getTracks().forEach(track => track.stop());
            streamRef.current = null;
          }
        }
      };

      // 開始錄音
      mediaRecorder.start(100); // 每100ms收集一次數據
      setIsRecording(true);
      setRecordingTime(0);

      console.log('錄音已開始');

      // 開始計時
      timerRef.current = setInterval(() => {
        setRecordingTime(prev => prev + 1);
      }, 1000);

    } catch (err) {
      console.error('開始錄音失敗:', err);
      let errorMessage = '無法訪問麥克風';
      
      if (err.name === 'NotAllowedError') {
        errorMessage = '麥克風權限被拒絕，請在瀏覽器設置中允許麥克風訪問';
      } else if (err.name === 'NotFoundError') {
        errorMessage = '未找到麥克風設備，請檢查麥克風是否正確連接';
      } else if (err.name === 'NotSupportedError') {
        errorMessage = '瀏覽器不支援錄音功能';
      }
      
      setError(errorMessage);
    }
  }, [onRecordingComplete]);

  // 停止錄音
  const stopRecording = useCallback(() => {
    console.log('停止錄音...');
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      
      // 清理計時器
      if (timerRef.current) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
    }
  }, [isRecording]);

  // 格式化錄音時間
  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  // 組件卸載時清理資源
  React.useEffect(() => {
    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
      }
    };
  }, []);

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 1 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        <Tooltip title={
          isRecording ? '停止錄音' : 
          disabled ? '錄音不可用' : 
          isProcessing ? '處理中...' : '開始錄音'
        }>
          <span>
            <IconButton
              onClick={isRecording ? stopRecording : startRecording}
              disabled={disabled || isProcessing}
              color={isRecording ? 'error' : 'primary'}
              sx={{
                bgcolor: isRecording ? 'error.light' : 'transparent',
                '&:hover': {
                  bgcolor: isRecording ? 'error.main' : 'primary.light'
                },
                ...(isRecording && {
                  animation: 'pulse 1.5s infinite'
                })
              }}
            >
              {disabled ? (
                <MicOffIcon />
              ) : isRecording ? (
                <StopIcon />
              ) : (
                <MicIcon />
              )}
            </IconButton>
          </span>
        </Tooltip>

        {/* 錄音時間顯示 */}
        {isRecording && (
          <Typography
            variant="caption"
            sx={{
              color: 'error.main',
              fontWeight: 'bold',
              minWidth: '40px'
            }}
          >
            {formatTime(recordingTime)}
          </Typography>
        )}

        {/* 處理狀態 */}
        {isProcessing && (
          <Typography
            variant="caption"
            sx={{
              color: 'primary.main',
              fontSize: '0.7rem'
            }}
          >
            處理中...
          </Typography>
        )}
      </Box>

      {/* 錯誤提示 */}
      {error && (
        <Alert severity="warning" sx={{ fontSize: '0.75rem', py: 0 }}>
          {error}
        </Alert>
      )}

      {/* 虛擬機提示 */}
      {detectVirtualMachine() && (
        <Typography
          variant="caption"
          sx={{
            color: 'warning.main',
            fontSize: '0.65rem',
            textAlign: 'center',
            maxWidth: '200px'
          }}
        >
          💡 檢測到虛擬機環境，如遇問題請嘗試使用文字輸入
        </Typography>
      )}

      <style jsx>{`
        @keyframes pulse {
          0% { transform: scale(1); }
          50% { transform: scale(1.1); }
          100% { transform: scale(1); }
        }
      `}</style>
    </Box>
  );
};

export default VoiceRecorder;