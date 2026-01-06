import whisper
import torch
import speech_recognition as sr
import numpy as np
import tempfile
import os
import logging
import pyttsx3
from typing import Optional
import wave
import asyncio
from concurrent.futures import ThreadPoolExecutor
from pydub import AudioSegment
import io
import re

logger = logging.getLogger(__name__)

class WhisperVoiceService:
    def __init__(self, model_name: str = "small", language: str = "zh"):
        """
        初始化語音處理器
        
        Args:
            model_name: Whisper 模型名稱 (tiny, base, small, medium, large)
            language: 語言代碼 (zh, en, etc.)
        """
        self.model_name = model_name
        self.language = language
        self.whisper_model = None
        self.tts_engine = None
        self.recognizer = sr.Recognizer()
        self.executor = ThreadPoolExecutor(max_workers=2)
        self.available = False
        
        # 常見的 Whisper 幻覺模式
        self.hallucination_patterns = [
            "字幕by索兰娅",
            "字幕by",
            "索兰娅",
            "字幕製作",
            "翻譯",
            "subtitle",
            "感謝觀看",
            "請訂閱",
            "謝謝大家",
            "請關注",
            "下次見",
            "拜拜"
        ]
        
        # 初始化組件
        self._load_whisper_model()
        self._init_tts_engine()
        
    def _load_whisper_model(self):
        """載入 Whisper 模型"""
        try:
            logger.info(f"載入 Whisper 模型: {self.model_name}")
            
            # 檢查是否有 GPU 可用
            device = "cuda" if torch.cuda.is_available() else "cpu"
            logger.info(f"使用設備: {device}")
            
            # 載入模型
            self.whisper_model = whisper.load_model(self.model_name, device=device)
            logger.info("✅ Whisper 模型載入成功")
            self.available = True
            
        except Exception as e:
            logger.error(f"載入 Whisper 模型失敗: {e}")
            # 降級到更小的模型
            try:
                logger.info("嘗試載入 base 模型作為備選...")
                self.whisper_model = whisper.load_model("base")
                self.model_name = "base"
                logger.info("✅ 備選模型載入成功")
                self.available = True
            except Exception as e2:
                logger.error(f"載入備選模型也失敗: {e2}")
                self.available = False
    
    def _init_tts_engine(self):
        """初始化 TTS 引擎"""
        try:
            self.tts_engine = pyttsx3.init()
            
            # 設定語音速度
            self.tts_engine.setProperty('rate', 180)
            
            # 設定音量
            self.tts_engine.setProperty('volume', 0.8)
            
            # 設定中文語音
            voices = self.tts_engine.getProperty('voices')
            chinese_voice = None
            
            for voice in voices:
                # 尋找中文語音
                if any(keyword in voice.name.lower() for keyword in 
                      ['chinese', 'mandarin', 'taiwan', 'hanhan', 'zhiwei']):
                    chinese_voice = voice
                    break
            
            if chinese_voice:
                self.tts_engine.setProperty('voice', chinese_voice.id)
                logger.info(f"設定中文語音: {chinese_voice.name}")
            else:
                logger.warning("未找到中文語音，使用預設語音")
            
            logger.info("✅ TTS 引擎初始化成功")
            
        except Exception as e:
            logger.error(f"TTS 引擎初始化失敗: {e}")
            self.tts_engine = None
    
    def _is_hallucination(self, text: str) -> bool:
        """檢測是否為 Whisper 幻覺"""
        if not text or len(text.strip()) == 0:
            return True
        
        text_lower = text.lower().strip()
        
        # 檢查常見幻覺模式
        for pattern in self.hallucination_patterns:
            if pattern.lower() in text_lower:
                logger.warning(f"檢測到幻覺模式: {pattern} in {text}")
                return True
        
        # 檢查重複字符（另一種幻覺模式）
        if len(set(text.replace(' ', ''))) < 3 and len(text) > 10:
            logger.warning(f"檢測到重複字符幻覺: {text}")
            return True
        
        # 檢查純符號或無意義內容
        if re.match(r'^[^\w\s]*$', text) or len(text.strip()) < 2:
            logger.warning(f"檢測到無意義內容: {text}")
            return True
        
        return False
    
    def speech_to_text(self, audio_file_path: str) -> Optional[str]:
        """
        語音轉文字 (採用參考代碼的成功配置)
        """
        try:
            logger.info(f"開始語音識別: {audio_file_path}")
            
            if not os.path.exists(audio_file_path):
                logger.error(f"音訊檔案不存在: {audio_file_path}")
                return None
            
            # 使用參考代碼的成功配置
            result = self.whisper_model.transcribe(
                audio_file_path,
                language=None,  # 🔥 關鍵：自動檢測語言
                word_timestamps=True,
                initial_prompt="以下是中文普通話的對話內容。",  # 🔥 關鍵：有效提示
                temperature=0.0,
                beam_size=5,
                best_of=5,
                fp16=torch.cuda.is_available(),
                # 🔥 不使用過於嚴格的限制參數
            )
            
            text = result["text"].strip()
            detected_language = result.get("language", "unknown")
            
            logger.info(f"檢測到語言: {detected_language}")
            logger.info(f"原始識別結果: '{text}'")
            
            # 簡化的幻覺檢測
            if self._is_simple_hallucination(text):
                logger.warning("檢測到明顯幻覺")
                return "請說得更清楚一些"
            
            logger.info(f"✅ 語音識別成功: '{text}'")
            return text
            
        except Exception as e:
            logger.error(f"語音識別失敗: {e}")
            return None

    def _is_simple_hallucination(self, text: str) -> bool:
            """簡化的幻覺檢測 - 只檢測最明顯的"""
            if not text or len(text.strip()) == 0:
                return True
            
            # 只檢測最明顯的幻覺
            obvious_hallucinations = [
                "字幕by索兰娅",
                "感謝觀看",
                "請訂閱"
            ]
            
            text_lower = text.lower()
            return any(h.lower() in text_lower for h in obvious_hallucinations)


    async def transcribe_audio_data(self, audio_data: bytes, content_type: str = None) -> Optional[str]:
            """
            轉錄音頻數據 (異步版本 - 改進版)
            
            Args:
                audio_data: 音頻數據
                content_type: 內容類型
                
            Returns:
                識別的文字
            """
            try:
                if not self.available or not self.whisper_model:
                    logger.error("Whisper 服務不可用")
                    return "語音識別服務不可用"
                
                logger.info(f"開始處理音頻數據: {len(audio_data)} bytes")
                
                # 檢查音頻數據大小
                if len(audio_data) < 500:
                    logger.warning("音頻數據太小")
                    return "錄音時間太短，請說更多內容"
                
                # 準備音頻文件
                temp_file_path = await self._prepare_audio_file(audio_data, content_type)
                
                if not temp_file_path:
                    return "音頻文件處理失敗"
                
                # 在線程池中執行轉錄
                loop = asyncio.get_event_loop()
                text = await loop.run_in_executor(
                    self.executor, 
                    self.speech_to_text, 
                    temp_file_path
                )
                
                # 清理臨時文件
                try:
                    os.unlink(temp_file_path)
                except:
                    pass
                
                return text or "沒有識別到語音內容"
                
            except Exception as e:
                logger.error(f"音頻轉錄失敗: {e}")
                return f"語音識別失敗: {str(e)}"

    async def _prepare_audio_file(self, audio_data: bytes, content_type: str = None) -> Optional[str]:
        """準備音頻文件 - 改進版"""
        try:
            # 創建臨時文件
            suffix = '.webm' if content_type and 'webm' in content_type else '.wav'
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
            temp_file.write(audio_data)
            temp_file.close()
            temp_file_path = temp_file.name
            
            logger.info(f"創建臨時文件: {temp_file_path}")
            
            # 如果是 WebM 格式，轉換為 WAV
            if content_type and 'webm' in content_type:
                try:
                    wav_path = temp_file_path.replace('.webm', '.wav')
                    
                    logger.info("轉換 WebM 到 WAV...")
                    audio = AudioSegment.from_file(temp_file_path, format="webm")
                    
                    # 改善音頻質量 - 參考代碼的設置
                    audio = audio.set_frame_rate(16000).set_channels(1)
                    
                    # 檢查音頻長度
                    duration_ms = len(audio)
                    logger.info(f"音頻長度: {duration_ms}ms")
                    
                    if duration_ms < 300:  # 少於 0.3 秒
                        logger.warning("音頻太短，識別可能不準確")
                    
                    # 標準化音量
                    audio = audio.normalize()
                    
                    # 檢查音量
                    if audio.max_dBFS < -30:  # 音量太小
                        logger.warning("音頻音量較小，可能影響識別")
                        # 增加音量
                        audio = audio + (abs(audio.max_dBFS) - 20)
                    
                    audio.export(wav_path, format="wav")
                    
                    # 清理原文件
                    os.unlink(temp_file_path)
                    temp_file_path = wav_path
                    
                    logger.info(f"✅ 轉換成功: {wav_path}")
                    
                except Exception as e:
                    logger.warning(f"⚠️ WebM 轉換失敗，使用原文件: {e}")
            
            return temp_file_path
            
        except Exception as e:
            logger.error(f"準備音頻文件失敗: {e}")
            return None
    
    def text_to_speech(self, text: str) -> bool:
        """
        文字轉語音 - 改進版
        
        Args:
            text: 要轉換的文字
            
        Returns:
            是否成功
        """
        try:
            if not self.tts_engine:
                logger.error("TTS 引擎未初始化")
                return False
            
            logger.info(f"開始文字轉語音: {text[:50]}...")
            
            # 清理文字（移除特殊字符）
            clean_text = self._clean_text_for_tts(text)
            
            # 執行語音合成
            self.tts_engine.say(clean_text)
            self.tts_engine.runAndWait()
            
            logger.info("✅ 語音合成完成")
            return True
            
        except Exception as e:
            logger.error(f"語音合成失敗: {e}")
            return False
    
    def _clean_text_for_tts(self, text: str) -> str:
        """清理文字以適合 TTS - 改進版"""
        # 移除 Markdown 格式
        text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)  # 粗體
        text = re.sub(r'\*(.+?)\*', r'\1', text)  # 斜體
        text = re.sub(r'`(.+?)`', r'\1', text)  # 代碼
        text = re.sub(r'#{1,6}\s*', '', text)  # 標題
        text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)  # 連結
        
        # 移除多餘的空白和換行
        text = re.sub(r'\n+', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        
        # 移除特殊符號但保留標點符號
        text = re.sub(r'[^\w\s\u4e00-\u9fff，。！？；：""''（）【】]', '', text)
        
        return text.strip()

    async def text_to_speech_async(self, text: str) -> Optional[str]:
        """異步文字轉語音（生成文件）"""
        try:
            # 這裡可以實現異步 TTS，暫時返回 None
            # 因為 pyttsx3 不支持生成文件，只能直接播放
            logger.warning("text_to_speech_async 尚未完全實現")
            return None
        except Exception as e:
            logger.error(f"異步語音合成失敗: {e}")
            return None

    def get_model_info(self):
        """獲取模型信息"""
        return {
            "model_name": self.model_name,
            "language": self.language,
            "available": self.available,
            "device": "cuda" if torch.cuda.is_available() else "cpu",
            "hallucination_detection": True
        }
    
    def __del__(self):
        """清理資源"""
        if self.tts_engine:
            try:
                self.tts_engine.stop()
            except:
                pass
        
        if self.executor:
            try:
                self.executor.shutdown(wait=False)
            except:
                pass
