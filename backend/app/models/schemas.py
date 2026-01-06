"""
Pydantic 數據模型定義
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

# 聊天相關模型
class ChatRequest(BaseModel):
    """聊天請求模型"""
    message: str = Field(..., description="用戶消息")
    session_id: str = Field(..., description="會話ID")
    scenario: str = Field(default="casual", description="對話場景")
    difficulty: str = Field(default="beginner", description="難度級別")
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "你好，我想練習英語對話",
                "session_id": "session_123",
                "scenario": "business",
                "difficulty": "intermediate"
            }
        }

class ChatResponse(BaseModel):
    """聊天響應模型"""
    response: str = Field(..., description="AI 回復")
    session_id: str = Field(..., description="會話ID")
    scenario: str = Field(..., description="當前場景")
    suggestions: List[str] = Field(default=[], description="建議回復")
    timestamp: datetime = Field(default_factory=datetime.now)
    
    class Config:
        json_schema_extra = {
            "example": {
                "response": "Hello! I'd be happy to help you practice English conversation.",
                "session_id": "session_123",
                "scenario": "business",
                "suggestions": ["Tell me about your work", "What's your hobby?"],
                "timestamp": "2024-01-01T12:00:00"
            }
        }

# 語音相關模型
class TranscriptionRequest(BaseModel):
    """語音轉錄請求模型"""
    audio_format: str = Field(default="wav", description="音頻格式")
    language: str = Field(default="zh-TW", description="語言代碼")
    
    class Config:
        json_schema_extra = {
            "example": {
                "audio_format": "wav",
                "language": "zh-TW"
            }
        }

class TranscriptionResponse(BaseModel):
    """語音轉錄響應模型"""
    transcription: str = Field(..., description="轉錄文字")
    confidence: float = Field(..., description="置信度")
    language_detected: Optional[str] = Field(None, description="檢測到的語言")
    
    class Config:
        json_schema_extra = {
            "example": {
                "transcription": "你好，我想練習英語對話",
                "confidence": 0.95,
                "language_detected": "zh-TW"
            }
        }

class TTSRequest(BaseModel):
    """文字轉語音請求模型"""
    text: str = Field(..., description="要轉換的文字")
    voice: str = Field(default="default", description="語音類型")
    speed: float = Field(default=1.0, description="語速", ge=0.5, le=2.0)
    
    class Config:
        json_schema_extra = {
            "example": {
                "text": "Hello, how are you today?",
                "voice": "female",
                "speed": 1.0
            }
        }

# 場景相關模型
class ScenarioChangeRequest(BaseModel):
    """場景切換請求模型"""
    session_id: str = Field(..., description="會話ID")
    scenario: str = Field(..., description="新場景")
    difficulty: str = Field(..., description="難度級別")
    
    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "session_123",
                "scenario": "restaurant",
                "difficulty": "intermediate"
            }
        }

class Scenario(BaseModel):
    """場景模型"""
    id: str = Field(..., description="場景ID")
    name: str = Field(..., description="場景名稱")
    description: str = Field(..., description="場景描述")
    difficulties: List[str] = Field(..., description="可用難度級別")
    sample_conversations: List[str] = Field(default=[], description="示例對話")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "restaurant",
                "name": "餐廳對話",
                "description": "在餐廳用餐時的對話練習",
                "difficulties": ["beginner", "intermediate", "advanced"],
                "sample_conversations": [
                    "I'd like to make a reservation",
                    "What do you recommend?"
                ]
            }
        }

# 會話相關模型
class ConversationHistory(BaseModel):
    """對話歷史模型"""
    session_id: str = Field(..., description="會話ID")
    messages: List[Dict[str, Any]] = Field(..., description="消息列表")
    scenario: str = Field(..., description="場景")
    difficulty: str = Field(..., description="難度")
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

class Message(BaseModel):
    """消息模型"""
    role: str = Field(..., description="角色 (user/assistant)")
    content: str = Field(..., description="消息內容")
    timestamp: datetime = Field(default_factory=datetime.now)
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="額外元數據")

# 系統狀態模型
class SystemStatus(BaseModel):
    """系統狀態模型"""
    status: str = Field(..., description="系統狀態")
    services: Dict[str, bool] = Field(..., description="服務狀態")
    version: str = Field(..., description="版本號")
    uptime: Optional[str] = Field(None, description="運行時間")

class ModelInfo(BaseModel):
    """模型信息"""
    current_model: str = Field(..., description="當前模型")
    available_models: List[str] = Field(..., description="可用模型")
    provider: str = Field(..., description="提供商")

# 錯誤響應模型
class ErrorResponse(BaseModel):
    """錯誤響應模型"""
    error: str = Field(..., description="錯誤類型")
    message: str = Field(..., description="錯誤消息")
    details: Optional[Dict[str, Any]] = Field(None, description="錯誤詳情")
    timestamp: datetime = Field(default_factory=datetime.now)
    
    class Config:
        json_schema_extra = {
            "example": {
                "error": "ValidationError",
                "message": "請求參數無效",
                "details": {"field": "message", "issue": "不能為空"},
                "timestamp": "2024-01-01T12:00:00"
            }
        }

# 配置模型
class AppConfig(BaseModel):
    """應用配置模型"""
    max_message_length: int = Field(default=1000, description="最大消息長度")
    max_history_length: int = Field(default=50, description="最大歷史記錄長度")
    default_scenario: str = Field(default="casual", description="默認場景")
    default_difficulty: str = Field(default="beginner", description="默認難度")
    supported_languages: List[str] = Field(
        default=["zh-TW", "zh-CN", "en-US"], 
        description="支持的語言"
    )