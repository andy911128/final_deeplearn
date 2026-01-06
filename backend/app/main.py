"""
虛擬家教 + 語音功能 API - 精簡版
"""
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import logging
import os
from datetime import datetime
from typing import List, Dict, Any
from dotenv import load_dotenv

# 載入環境變數
load_dotenv()

# 配置日誌
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 嘗試導入語音服務
try:
    from app.services.whisper_voice_service import WhisperVoiceService
    whisper_voice_service = WhisperVoiceService(model_name="base", language="zh")
    WHISPER_AVAILABLE = whisper_voice_service.available
    
    if WHISPER_AVAILABLE:
        logger.info("✅ Whisper 語音服務初始化成功")
    else:
        logger.warning("⚠️ Whisper 服務初始化失敗")
        
except Exception as e:
    logger.error(f"❌ Whisper 服務載入失敗: {e}")
    WHISPER_AVAILABLE = False
    whisper_voice_service = None

# 嘗試導入 AI 服務（可選）
try:
    from app.services.lm_service import LMService
    from app.services.conversation_service import ConversationService
    AI_SERVICE_AVAILABLE = True
except ImportError:
    AI_SERVICE_AVAILABLE = False
    logger.warning("⚠️ AI 服務不可用，將使用模擬模式")

# 全局服務實例
lm_service = None
conversation_service = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """應用生命週期管理"""
    global lm_service, conversation_service
    
    logger.info("🚀 初始化虛擬家教 + 語音服務...")
    
    try:
        if AI_SERVICE_AVAILABLE:
            lm_service = LMService(model_provider="auto")
            conversation_service = ConversationService(lm_service)
            logger.info("✅ AI 服務初始化完成")
        else:
            logger.info("📚 使用模擬家教模式")
            
    except Exception as e:
        logger.error(f"❌ 服務初始化失敗: {e}")
        logger.info("📚 切換到模擬家教模式")
        
    yield
    
    logger.info("🔄 清理服務資源...")

# 創建 FastAPI 應用
app = FastAPI(
    title="虛擬家教 + 語音 API",
    description="AI 虛擬家教系統 (含語音功能)",
    version="1.0.0",
    lifespan=lifespan
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 創建靜態文件目錄並掛載
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    """根路由"""
    return {
        "message": "虛擬家教 + 語音 API",
        "version": "1.0.0",
        "status": "running",
        "services": {
            "tutor_mode": "AI模式" if conversation_service else "模擬模式",
            "voice": WHISPER_AVAILABLE
        }
    }

@app.get("/health")
async def health_check():
    """健康檢查"""
    return {
        "status": "healthy",
        "services": {
            "ai_service": conversation_service is not None,
            "whisper_voice": WHISPER_AVAILABLE
        }
    }

# ==================== 語音功能 ====================

@app.post("/api/voice/transcribe")
async def transcribe_audio(audio: UploadFile = File(...)):
    """語音轉文字接口 - 使用 Whisper"""
    try:
        logger.info(f"收到語音文件: {audio.filename}")
        logger.info(f"文件類型: {audio.content_type}")
        
        # 讀取文件內容
        content = await audio.read()
        logger.info(f"文件大小: {len(content)} bytes")
        
        if len(content) == 0:
            return JSONResponse(content={
                "success": True,
                "data": {"text": "音頻文件為空，請重新錄製。"},
                "message": "語音識別完成"
            })
        
        text = None
        
        # 使用 Whisper 進行語音識別
        if WHISPER_AVAILABLE and whisper_voice_service:
            try:
                text = await whisper_voice_service.transcribe_audio_data(
                    content, 
                    audio.content_type
                )
                logger.info(f"✅ Whisper 識別結果: {text}")
            except Exception as e:
                logger.error(f"Whisper 識別失敗: {e}")
                text = None
        
        if not text or not text.strip():
            text = "語音識別遇到困難，請嘗試說得更清楚一些，或使用文字輸入。"
        
        return JSONResponse(content={
            "success": True,
            "data": {"text": text},
            "message": "語音識別成功"
        })
        
    except Exception as e:
        logger.error(f"語音轉文字接口失敗: {e}")
        return JSONResponse(content={
            "success": False,
            "data": {"text": "語音處理失敗，請重新嘗試。"},
            "message": f"錯誤: {str(e)}"
        }, status_code=500)

@app.post("/api/voice/tts")
async def text_to_speech(text: str = Form(...), language: str = Form("zh")):
    """文字轉語音接口"""
    try:
        logger.info(f"生成語音: {text[:50]}...")
        
        if not WHISPER_AVAILABLE or not whisper_voice_service:
            return JSONResponse(content={
                "success": False,
                "message": "語音服務不可用"
            })
        
        # 使用 Whisper 服務的 TTS
        audio_path = await whisper_voice_service.text_to_speech_async(text)
        
        if audio_path and os.path.exists(audio_path):
            # 將文件移動到靜態目錄
            filename = f"tts_{hash(text) % 100000}.wav"
            static_path = os.path.join("static", filename)
            
            try:
                os.rename(audio_path, static_path)
                return JSONResponse(content={
                    "success": True,
                    "audio_url": f"/static/{filename}",
                    "message": "語音生成成功"
                })
            except Exception as e:
                logger.error(f"移動音頻文件失敗: {e}")
                return JSONResponse(content={
                    "success": False,
                    "message": "語音文件處理失敗"
                })
        else:
            return JSONResponse(content={
                "success": False,
                "message": "語音生成失敗"
            })
            
    except Exception as e:
        logger.error(f"語音生成失敗: {e}")
        return JSONResponse(content={
            "success": False,
            "message": f"語音生成失敗: {str(e)}"
        })

@app.get("/api/voice/status")
async def voice_service_status():
    """檢查語音服務狀態"""
    try:
        if WHISPER_AVAILABLE and whisper_voice_service:
            status = whisper_voice_service.get_model_info()
            return JSONResponse(content={
                "success": True,
                "data": status,
                "message": "語音服務狀態獲取成功"
            })
        else:
            return JSONResponse(content={
                "success": False,
                "data": {"whisper_available": False},
                "message": "Whisper 服務不可用"
            })
    except Exception as e:
        return JSONResponse(content={
            "success": False,
            "message": f"獲取狀態失敗: {str(e)}"
        })

# ==================== 虛擬家教功能 ====================

def _generate_learning_tips(subject: str, question: str) -> List[str]:
    """生成學習小貼士"""
    tips_map = {
        "chinese": [
            "多讀經典文學作品可以提升語感",
            "寫作時要注意段落結構和邏輯",
            "古詩詞要理解意境，不只是背誦"
        ],
        "english": [
            "每天練習聽說讀寫四項技能",
            "多看英文影片培養語感",
            "記單字時要連同例句一起記"
        ],
        "math": [
            "數學要多做練習題鞏固概念",
            "解題時要畫圖幫助理解",
            "錯題要重新檢討找出問題"
        ],
        "social": [
            "歷史要記住時間軸和因果關係",
            "地理要結合地圖學習",
            "公民要關心時事新聞"
        ],
        "science": [
            "理化要理解原理，不只是記公式",
            "多做實驗觀察現象",
            "物理化學要分別掌握基本概念"
        ]
    }
    
    return tips_map.get(subject, ["持續練習是學習的關鍵"])

def _get_mock_tutor_response(subject: str, level: str, question: str) -> str:
    """生成模擬家教回應"""
    subject_names = {
        'chinese': '國文',
        'english': '英文',
        'math': '數學',
        'social': '社會',
        'science': '自然'
    }
    
    level_names = {
        'elementary': '國小',
        'junior': '國中',
        'senior': '高中'
    }
    
    subject_name = subject_names.get(subject, '國文')
    level_name = level_names.get(level, '國中')
    
    # 根據學科生成不同的回應模板
    responses = {
        'chinese': f"""作為你的{subject_name}老師，我來回答你的問題：「{question}」

這是一個很好的{subject_name}問題！以{level_name}的程度來說：

📖 **理解要點：**
• 先理解題目的核心概念
• 注意文字的表達技巧
• 思考作者想要傳達的意思

✍️ **學習建議：**
• 多讀相關的文學作品
• 練習分析文章結構
• 累積詞彙和成語的使用

還有什麼不清楚的地方嗎？我會繼續為你解答！""",
        
        'english': f"""Hi! 作為你的{subject_name}老師，Let me help you with: "{question}"

This is a great {subject_name} question! For {level_name} level:

📚 **Key Points:**
• Understanding the grammar structure
• Building vocabulary step by step
• Practice makes perfect!

💡 **Learning Tips:**
• 每天練習15分鐘比一次練習2小時更有效
• Try to think in English
• Don't be afraid to make mistakes

Any other questions? 我隨時為你解答！""",
        
        'math': f"""作為你的{subject_name}老師，我來幫你解決這個問題：「{question}」

這是{level_name}程度的{subject_name}問題，讓我們一步步來解決：

🔢 **解題步驟：**
1. 先理解題目要求什麼
2. 找出已知條件和未知數
3. 選擇適當的公式或方法
4. 仔細計算並檢查答案

📐 **學習重點：**
• 數學需要邏輯思考
• 多做練習題加強概念
• 錯題要重新檢討

需要我詳細解釋某個步驟嗎？""",
        
        'social': f"""作為你的{subject_name}老師，我來回答你關於：「{question}」

這是{level_name}{subject_name}的重要議題：

🌍 **重點分析：**
• 了解事件的背景和原因
• 分析影響和結果
• 思考對現在的意義

📚 **學習方法：**
• 建立時間軸幫助記憶
• 多關注新聞時事
• 培養批判思考能力

想要了解更多相關內容嗎？""",
        
        'science': f"""作為你的{subject_name}老師，我來解釋：「{question}」

這是{level_name}{subject_name}的重要概念：

🔬 **科學原理：**
• 觀察現象和提出假設
• 理解基本原理
• 實驗驗證理論

🧪 **學習建議：**
• 多做實驗加深理解
• 將理論與生活連結
• 培養科學探究精神

有其他科學問題想討論嗎？"""
    }
    
    return responses.get(subject, responses['chinese'])

@app.post("/api/tutor/ask")
async def ask_tutor(request: dict):
    """虛擬家教問答端點"""
    try:
        message = request.get("message", "")
        session_id = request.get("session_id", "default")
        scenario = request.get("scenario", "chinese")  # 學科
        difficulty = request.get("difficulty", "junior")  # 程度
        
        logger.info(f"🎓 家教問答請求: {message[:50]}...")
        
        if not message:
            raise HTTPException(status_code=400, detail="問題不能為空")
        
        # 如果有 AI 服務，使用 AI 回應
        if conversation_service:
            # 設置家教專用的系統提示
            tutor_prompts = {
                'chinese': '你是一位專業的國文老師，擅長解釋文學作品、語法規則和寫作技巧。請用耐心、清晰的方式回答學生的問題。',
                'english': '你是一位專業的英文老師，擅長語法、詞彙、閱讀理解和寫作。請用中英文混合的方式解釋，幫助學生理解。',
                'math': '你是一位專業的數學老師，擅長解釋數學概念和解題步驟。請用循序漸進的方式，清楚地說明解題過程。',
                'social': '你是一位專業的社會科老師，擅長歷史、地理、公民等領域。請用生動有趣的方式解釋社會現象和歷史事件。',
                'science': '你是一位專業的自然科學老師，擅長物理、化學、生物等領域。請用實例和實驗來解釋科學原理。'
            }
            
            # 程度調整
            difficulty_prompts = {
                'elementary': '請用小學生能理解的簡單語言解釋，多用比喻和例子。',
                'junior': '請用國中生的程度解釋，可以使用一些專業術語但要解釋清楚。',
                'senior': '請用高中生的程度解釋，可以深入探討概念和原理。'
            }
            
            # 組合系統提示
            system_prompt = f"""
{tutor_prompts.get(scenario, tutor_prompts['chinese'])}

{difficulty_prompts.get(difficulty, difficulty_prompts['junior'])}

請遵循以下原則：
1. 耐心細心，像真正的老師一樣
2. 如果學生問題不清楚，請引導他們重新表達
3. 提供具體的例子和練習建議
4. 鼓勵學生思考，不只是給答案
5. 用繁體中文回答
"""
            
            # 調用對話服務
            response = await conversation_service.get_response(
                message=message,
                session_id=session_id,
                scenario=scenario,
                difficulty=difficulty,
                system_prompt=system_prompt
            )
        else:
            # 使用模擬家教回應
            response = _get_mock_tutor_response(scenario, difficulty, message)
        
        logger.info(f"✅ 家教回答生成成功")
        
        # 生成學習建議
        learning_tips = _generate_learning_tips(scenario, message)
        
        return JSONResponse(content={
            "success": True,
            "data": {
                "response": response,
                "session_id": session_id,
                "scenario": scenario,
                "difficulty": difficulty,
                "learning_tips": learning_tips,
                "timestamp": datetime.now().isoformat()
            },
            "message": "家教問答成功"
        })
        
    except Exception as e:
        logger.error(f"❌ 家教問答失敗: {str(e)}")
        return JSONResponse(content={
            "success": False,
            "message": f"家教問答失敗: {str(e)}"
        }, status_code=500)

@app.get("/api/tutor/subjects")
async def get_tutor_subjects():
    """獲取可用學科列表"""
    try:
        subjects = {
            "chinese": {"name": "國文", "description": "文學、語法、寫作"},
            "english": {"name": "英文", "description": "語法、詞彙、閱讀、寫作"},
            "math": {"name": "數學", "description": "代數、幾何、統計"},
            "social": {"name": "社會", "description": "歷史、地理、公民"},
            "science": {"name": "自然", "description": "物理、化學、生物"}
        }
        
        levels = {
            "elementary": {"name": "國小", "description": "基礎概念學習"},
            "junior": {"name": "國中", "description": "進階概念理解"},
            "senior": {"name": "高中", "description": "深度概念掌握"}
        }
        
        return JSONResponse(content={
            "success": True,
            "data": {
                "subjects": subjects,
                "levels": levels
            }
        })
        
    except Exception as e:
        logger.error(f"❌ 獲取學科列表失敗: {str(e)}")
        return JSONResponse(content={
            "success": False,
            "message": f"獲取學科列表失敗: {str(e)}"
        }, status_code=500)

@app.post("/api/tutor/change-subject")
async def change_tutor_subject(request: dict):
    """切換學科和程度"""
    try:
        session_id = request.get('session_id')
        subject = request.get('subject')
        level = request.get('level')
        
        logger.info(f"🔄 切換學科: {subject}, 程度: {level}")
        
        # 清除該會話的歷史記錄以開始新的學科學習
        if conversation_service and hasattr(conversation_service, 'sessions'):
            if session_id in conversation_service.sessions:
                conversation_service.sessions[session_id].clear()
        
        subject_names = {
            'chinese': '國文',
            'english': '英文', 
            'math': '數學',
            'social': '社會',
            'science': '自然'
        }
        
        level_names = {
            'elementary': '國小',
            'junior': '國中',
            'senior': '高中'
        }
        
        subject_name = subject_names.get(subject, subject)
        level_name = level_names.get(level, level)
        
        return JSONResponse(content={
            "success": True,
            "data": {
                "message": f"已切換到{subject_name}科目，程度為{level_name}",
                "session_id": session_id,
                "subject": subject,
                "level": level
            }
        })
        
    except Exception as e:
        logger.error(f"❌ 切換學科失敗: {str(e)}")
        return JSONResponse(content={
            "success": False,
            "message": f"切換學科失敗: {str(e)}"
        }, status_code=500)

@app.get("/api/tutor/progress/{session_id}")
async def get_learning_progress(session_id: str):
    """獲取學習進度"""
    try:
        # 簡單的進度統計
        session_history = []
        if conversation_service and hasattr(conversation_service, 'sessions'):
            session_history = conversation_service.sessions.get(session_id, [])
        
        total_questions = len([msg for msg in session_history if msg.get('role') == 'user'])
        total_answers = len([msg for msg in session_history if msg.get('role') == 'assistant'])
        
        progress = {
            "total_questions": total_questions,
            "total_answers": total_answers,
            "session_duration": len(session_history),
            "last_activity": datetime.now().isoformat() if session_history else None
        }
        
        return JSONResponse(content={
            "success": True,
            "data": progress
        })
        
    except Exception as e:
        logger.error(f"❌ 獲取學習進度失敗: {str(e)}")
        return JSONResponse(content={
            "success": False,
            "message": f"獲取學習進度失敗: {str(e)}"
        }, status_code=500)

@app.delete("/api/tutor/session/{session_id}")
async def clear_tutor_session(session_id: str):
    """清除家教會話"""
    try:
        if conversation_service and hasattr(conversation_service, 'sessions'):
            if session_id in conversation_service.sessions:
                conversation_service.sessions[session_id].clear()
                logger.info(f"🧹 已清除家教會話: {session_id}")
        
        return JSONResponse(content={
            "success": True,
            "data": {
                "message": "家教會話已清除",
                "session_id": session_id
            }
        })
        
    except Exception as e:
        logger.error(f"❌ 清除家教會話失敗: {str(e)}")
        return JSONResponse(content={
            "success": False,
            "message": f"清除家教會話失敗: {str(e)}"
        }, status_code=500)

@app.get("/api/tutor/tips/{subject}/{level}")
async def get_learning_tips(subject: str, level: str):
    """獲取學習建議"""
    try:
        tips_data = {
            "chinese": {
                "elementary": [
                    "多讀課外書籍，培養語感",
                    "練習寫日記，提升寫作能力",
                    "學習基礎語法和標點符號"
                ],
                "junior": [
                    "深入閱讀經典文學作品",
                    "練習議論文和記敘文寫作",
                    "掌握修辭技巧和文學常識"
                ],
                "senior": [
                    "分析文學作品的深層含義",
                    "練習各種文體的寫作技巧",
                    "準備學測和指考的應試策略"
                ]
            },
            "english": {
                "elementary": [
                    "每天背誦基礎單字",
                    "練習簡單的對話",
                    "聽英文兒歌和看卡通"
                ],
                "junior": [
                    "擴充詞彙量到3000字",
                    "練習閱讀理解和文法",
                    "嘗試寫簡單的英文作文"
                ],
                "senior": [
                    "準備7000字詞彙",
                    "練習高級文法和寫作",
                    "多做歷屆考題和模擬測驗"
                ]
            },
            "math": {
                "elementary": [
                    "熟練基本四則運算",
                    "理解分數和小數概念",
                    "練習解決生活中的數學問題"
                ],
                "junior": [
                    "掌握代數基本概念",
                    "理解幾何圖形性質",
                    "學會統計圖表分析"
                ],
                "senior": [
                    "深入學習函數概念",
                    "掌握微積分基礎",
                    "練習複雜的數學證明"
                ]
            },
            "social": {
                "elementary": [
                    "認識台灣的地理環境",
                    "了解基本的歷史故事",
                    "學習良好的公民品德"
                ],
                "junior": [
                    "深入了解中國歷史",
                    "學習世界地理知識",
                    "理解民主政治制度"
                ],
                "senior": [
                    "分析歷史事件的因果關係",
                    "掌握經濟學基本概念",
                    "關注國際時事發展"
                ]
            },
            "science": {
                "elementary": [
                    "觀察自然現象",
                    "做簡單的科學實驗",
                    "培養科學探究精神"
                ],
                "junior": [
                    "理解物理化學基本原理",
                    "學習生物的基本概念",
                    "掌握科學實驗方法"
                ],
                "senior": [
                    "深入學習物理定律",
                    "理解化學反應機制",
                    "探索生物分子結構"
                ]
            }
        }
        
        subject_tips = tips_data.get(subject, {})
        level_tips = subject_tips.get(level, ["持續練習，保持學習熱忱"])
        
        return JSONResponse(content={
            "success": True,
            "data": {
                "subject": subject,
                "level": level,
                "tips": level_tips
            }
        })
        
    except Exception as e:
        logger.error(f"❌ 獲取學習建議失敗: {str(e)}")
        return JSONResponse(content={
            "success": False,
            "message": f"獲取學習建議失敗: {str(e)}"
        }, status_code=500)

# ==================== 測試端點 ====================

@app.get("/api/test")
async def test_api():
    """API 測試接口"""
    return {
        "success": True,
        "message": "API 測試成功",
        "services": {
            "whisper": WHISPER_AVAILABLE,
            "ai_service": conversation_service is not None
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )