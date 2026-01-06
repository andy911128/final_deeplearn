/**
 * API 服務 - 虛擬家教 + 語音功能
 */
import axios from 'axios';

// 從環境變數獲取 API URL，默認為 localhost:8001
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://192.168.0.7:8001';

// 創建 axios 實例
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: parseInt(process.env.REACT_APP_API_TIMEOUT) || 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 請求攔截器
apiClient.interceptors.request.use(
  (config) => {
    if (process.env.REACT_APP_DEBUG === 'true') {
      console.log('🚀 API Request:', config.method?.toUpperCase(), config.url, config.data);
    }
    return config;
  },
  (error) => {
    console.error('❌ API Request Error:', error);
    return Promise.reject(error);
  }
);

// 響應攔截器
apiClient.interceptors.response.use(
  (response) => {
    if (process.env.REACT_APP_DEBUG === 'true') {
      console.log('✅ API Response:', response.status, response.data);
    }
    return response;
  },
  (error) => {
    console.error('❌ API Response Error:', error.response?.status, error.response?.data || error.message);
    
    if (error.response?.status === 404) {
      throw new Error('API 端點未找到');
    } else if (error.response?.status === 500) {
      throw new Error('服務器內部錯誤');
    } else if (error.code === 'ECONNREFUSED') {
      throw new Error('無法連接到服務器，請確認後端服務是否運行');
    }
    
    return Promise.reject(error);
  }
);

/**
 * API 服務類
 */
class ApiService {
  /**
   * 測試 API 連接
   */
  static async testConnection() {
    try {
      const response = await apiClient.get('/health');
      return {
        success: true,
        data: response.data,
        message: 'API 連接正常'
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
        message: 'API 連接失敗'
      };
    }
  }

  // ===== 虛擬家教相關 API =====

/**
 * 向家教提問
 * @param {Object} tutorData - 家教問答數據
 * @param {string} tutorData.message - 學生問題
 * @param {string} tutorData.session_id - 會話ID
 * @param {string} tutorData.subject - 學科 (chinese/english/math/social/science) - 修正參數名
 * @param {string} tutorData.level - 程度 (elementary/junior/senior) - 修正參數名
 */
static async askTutor(tutorData) {
  try {
    console.log('📤 發送家教請求:', tutorData);
    const response = await apiClient.post('/api/tutor/ask', tutorData);
    console.log('📥 家教 API 響應:', response.data);
    return {
      success: true,
      data: response.data
    };
  } catch (error) {
    console.error('❌ 家教 API 錯誤:', error);
    throw new Error(`家教問答失敗: ${error.message}`);
  }
}

  /**
   * 獲取可用學科列表
   */
  static async getTutorSubjects() {
    try {
      const response = await apiClient.get('/api/tutor/subjects');
      return {
        success: true,
        data: response.data
      };
    } catch (error) {
      throw new Error(`獲取學科列表失敗: ${error.message}`);
    }
  }

  /**
   * 獲取學習進度
   * @param {string} sessionId - 會話ID
   */
  static async getLearningProgress(sessionId) {
    try {
      const response = await apiClient.get(`/api/tutor/progress/${sessionId}`);
      return {
        success: true,
        data: response.data
      };
    } catch (error) {
      throw new Error(`獲取學習進度失敗: ${error.message}`);
    }
  }

  /**
   * 獲取學習建議
   * @param {string} subject - 學科
   * @param {string} level - 程度
   */
  static async getLearningTips(subject, level) {
    try {
      const response = await apiClient.get(`/api/tutor/tips/${subject}/${level}`);
      return {
        success: true,
        data: response.data
      };
    } catch (error) {
      throw new Error(`獲取學習建議失敗: ${error.message}`);
    }
  }

  /**
   * 清除家教會話
   * @param {string} sessionId - 會話ID
   */
  static async clearTutorSession(sessionId) {
    try {
      const response = await apiClient.delete(`/api/tutor/session/${sessionId}`);
      return {
        success: true,
        data: response.data
      };
    } catch (error) {
      throw new Error(`清除家教會話失敗: ${error.message}`);
    }
  }

  /**
   * 切換學科和程度
   * @param {string} sessionId - 會話ID
   * @param {string} subject - 學科
   * @param {string} level - 程度
   */
  static async changeTutorSubject(sessionId, subject, level) {
    try {
      const response = await apiClient.post('/api/tutor/change-subject', {
        session_id: sessionId,
        subject,
        level
      });
      return {
        success: true,
        data: response.data
      };
    } catch (error) {
      throw new Error(`切換學科失敗: ${error.message}`);
    }
  }

  // ===== 語音功能相關 API =====

  /**
   * 語音轉文字
   * @param {File} audioFile - 音頻文件
   */
  static async transcribeAudio(audioFile) {
    try {
      const formData = new FormData();
      formData.append('audio', audioFile);

      const response = await apiClient.post('/api/voice/transcribe', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      console.log('🔊 語音 API 響應:', response.data);
      return response.data;
      
    } catch (error) {
      console.error('語音 API 調用錯誤:', error);
      throw new Error(`語音轉文字失敗: ${error.message}`);
    }
  }

  /**
   * 文字轉語音
   * @param {string} text - 要轉換的文字
   * @param {string} language - 語言 (zh/en)
   */
  static async textToSpeech(text, language = 'zh') {
    try {
      const formData = new FormData();
      formData.append('text', text);
      formData.append('language', language);

      const response = await apiClient.post('/api/voice/tts', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      return {
        success: true,
        data: response.data
      };
    } catch (error) {
      throw new Error(`文字轉語音失敗: ${error.message}`);
    }
  }

  /**
   * 獲取語音服務狀態
   */
  static async getVoiceStatus() {
    try {
      const response = await apiClient.get('/api/voice/status');
      return {
        success: true,
        data: response.data
      };
    } catch (error) {
      throw new Error(`獲取語音狀態失敗: ${error.message}`);
    }
  }
}

/**
 * 延遲函數
 * @param {number} ms - 延遲毫秒數
 */
const delay = (ms) => new Promise(resolve => setTimeout(resolve, ms));

/**
 * 工具函數
 */
export const ApiUtils = {
  /**
   * 生成會話ID
   */
  generateSessionId: () => {
    return `tutor_session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  },

  /**
   * 格式化錯誤消息
   * @param {Error} error - 錯誤對象
   */
  formatError: (error) => {
    if (error.response?.data?.detail) {
      return error.response.data.detail;
    } else if (error.message) {
      return error.message;
    } else {
      return '發生未知錯誤';
    }
  },

  /**
   * 檢查 API 是否可用
   */
  isApiAvailable: async () => {
    try {
      const result = await ApiService.testConnection();
      return result.success;
    } catch {
      return false;
    }
  },

  /**
   * 重試機制
   * @param {Function} apiCall - API 調用函數
   * @param {number} maxRetries - 最大重試次數
   * @param {number} initialDelay - 初始重試延遲（毫秒）
   */
  withRetry: async (apiCall, maxRetries = 3, initialDelay = 1000) => {
    let lastError;
    
    for (let attempt = 0; attempt < maxRetries; attempt++) {
      try {
        return await apiCall();
      } catch (error) {
        lastError = error;
        
        if (attempt < maxRetries - 1) {
          const delayTime = initialDelay * Math.pow(2, attempt);
          console.warn(`API 調用失敗，${delayTime}ms 後重試... (${attempt + 1}/${maxRetries})`);
          await delay(delayTime);
        }
      }
    }
    
    throw lastError;
  }
};

export default ApiService;