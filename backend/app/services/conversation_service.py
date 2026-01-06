"""
對話服務 - 管理對話邏輯和場景
"""
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import json
import asyncio

from .lm_service import LMService

logger = logging.getLogger(__name__)

class ConversationService:
    """對話服務類"""
    
    # 學科配置
    SUBJECT_CONFIG = {
        'chinese': {
            'name': '國文',
            'description': '中文語文學習，包含文學、語法、寫作等'
        },
        'english': {
            'name': '英文',
            'description': '英語學習，包含聽說讀寫、語法、詞彙等'
        },
        'math': {
            'name': '數學',
            'description': '數學學習，包含代數、幾何、統計等'
        },
        'social': {
            'name': '社會',
            'description': '社會科學學習，包含歷史、地理、公民等'
        },
        'science': {
            'name': '自然',
            'description': '自然科學學習，包含物理、化學、生物等'
        }
    }
    
    # 程度配置
    LEVEL_CONFIG = {
        'elementary': {
            'name': '國小',
            'description': '國小程度，基礎學習'
        },
        'junior': {
            'name': '國中',
            'description': '國中程度，進階學習'
        },
        'senior': {
            'name': '高中',
            'description': '高中程度，深度學習'
        }
    }
    
    def __init__(self, lm_service: LMService):
        """初始化對話服務"""
        self.lm_service = lm_service
        self.sessions: Dict[str, Dict] = {}
        self.tutor_contexts = {
            'chinese': {
                'elementary': '你是一位專業的國小國文老師，用簡單易懂的方式教學，多用例子和故事。',
                'junior': '你是一位專業的國中國文老師，注重文學理解和語法教學。',
                'senior': '你是一位專業的高中國文老師，深入分析文學作品和寫作技巧。'
            },
            'english': {
                'elementary': '你是一位專業的國小英文老師，用基礎詞彙和簡單句型教學。',
                'junior': '你是一位專業的國中英文老師，注重語法和詞彙擴展。',
                'senior': '你是一位專業的高中英文老師，培養閱讀理解和寫作能力。'
            },
            'math': {
                'elementary': '你是一位專業的國小數學老師，用具體例子和圖像化方式教學。',
                'junior': '你是一位專業的國中數學老師，注重邏輯推理和解題方法。',
                'senior': '你是一位專業的高中數學老師，深入探討數學概念和應用。'
            },
            'social': {
                'elementary': '你是一位專業的國小社會老師，用故事和生活例子教學。',
                'junior': '你是一位專業的國中社會老師，培養批判思考和分析能力。',
                'senior': '你是一位專業的高中社會老師，深入討論社會議題和歷史脈絡。'
            },
            'science': {
                'elementary': '你是一位專業的國小自然老師，用實驗和觀察方式教學。',
                'junior': '你是一位專業的國中自然老師，注重科學原理和實驗方法。',
                'senior': '你是一位專業的高中自然老師，深入探討科學理論和應用。'
            }
        }
    
    def create_session(self, session_id: str, subject: str = 'chinese', level: str = 'junior') -> Dict:
        """創建新的對話會話"""
        try:
            context = self.tutor_contexts.get(subject, {}).get(level, 
                '你是一位專業的家教老師，請耐心回答學生的問題。')
            
            session = {
                'session_id': session_id,
                'subject': subject,
                'level': level,
                'context': context,
                'messages': [],
                'created_at': datetime.now(),
                'updated_at': datetime.now()
            }
            
            self.sessions[session_id] = session
            logger.info(f"✅ 創建會話: {session_id} ({subject}-{level})")
            return session
            
        except Exception as e:
            logger.error(f"❌ 創建會話失敗: {e}")
            raise
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """獲取會話信息"""
        return self.sessions.get(session_id)
    
    def update_session_subject(self, session_id: str, subject: str, level: str) -> Dict:
        """更新會話的學科和程度"""
        try:
            session = self.sessions.get(session_id)
            if not session:
                # 如果會話不存在，創建新會話
                return self.create_session(session_id, subject, level)
            
            # 更新學科和程度
            context = self.tutor_contexts.get(subject, {}).get(level,
                '你是一位專業的家教老師，請耐心回答學生的問題。')
            
            session.update({
                'subject': subject,
                'level': level,
                'context': context,
                'updated_at': datetime.now()
            })
            
            logger.info(f"✅ 更新會話學科: {session_id} -> {subject}-{level}")
            return session
            
        except Exception as e:
            logger.error(f"❌ 更新會話學科失敗: {e}")
            raise
    
    def _build_conversation_prompt(self, session: Dict, message: str) -> str:
        """構建對話提示"""
        subject_info = self.SUBJECT_CONFIG.get(session['subject'], {'name': '學科'})
        level_info = self.LEVEL_CONFIG.get(session['level'], {'name': '學生'})
        
        # 使用會話中的 context 作為基礎
        base_context = session.get('context', '你是一位專業的家教老師。')
        
        # 構建簡潔的提示
        base_prompt = f"""{base_context}

學生問題：{message}

請提供詳細完整的教學回應："""

        # 如果有對話歷史，只保留最近的2-3輪對話
        if session['messages']:
            recent_messages = session['messages'][-4:]  # 只保留最近4條消息
            base_prompt += "\n\n最近對話：\n"
            for msg in recent_messages:
                role = "學生" if msg['role'] == 'user' else "老師"
                content = msg['content'][:80] + "..." if len(msg['content']) > 80 else msg['content']
                base_prompt += f"{role}: {content}\n"
            base_prompt += "\n現在請回答上面的新問題："
        
        return base_prompt
    
    def _build_messages_format(self, session: Dict, message: str) -> List[Dict[str, str]]:
        """構建消息格式（用於支持 messages 參數的模型）"""
        messages = [
            {"role": "system", "content": session['context']}
        ]
        
        # 添加歷史對話（最近5輪）
        recent_messages = session['messages'][-10:]  # 取最近10條消息（5輪對話）
        for msg in recent_messages:
            messages.append({
                "role": msg['role'],
                "content": msg['content']
            })
        
        # 添加當前用戶消息
        messages.append({
            "role": "user", 
            "content": message
        })
        
        return messages
    
    async def get_response(self, session_id: str, message: str, **kwargs) -> Dict[str, Any]:
        """獲取 AI 回應 - 主要方法"""
        try:
            # 獲取或創建會話
            session = self.sessions.get(session_id)
            if not session:
                session = self.create_session(session_id)
            
            logger.info(f"🤖 調用語言模型: {session['subject']}-{session['level']}")
            
            # 為教學回應設置更大的 token 限制
            default_max_tokens = 4096  # 適中的 token 數量
            default_temperature = 0.7
            
            # 嘗試使用 generate_with_context 方法（如果存在）
            if hasattr(self.lm_service, 'generate_with_context'):
                messages = self._build_messages_format(session, message)
                logger.info(f"📝 使用消息格式調用，消息數: {len(messages)}")
                response = await self.lm_service.generate_with_context(
                    messages=messages,
                    max_tokens=kwargs.get('max_tokens', default_max_tokens),
                    temperature=kwargs.get('temperature', default_temperature)
                )
            else:
                # 使用標準的 generate_response 方法
                prompt = self._build_conversation_prompt(session, message)
                logger.info(f"📝 使用提示格式調用，提示長度: {len(prompt)} 字符")
                logger.info(f"📄 提示預覽: {prompt[:200]}...")
                
                response = await self.lm_service.generate_response(
                    prompt=prompt,
                    max_tokens=kwargs.get('max_tokens', default_max_tokens),
                    temperature=kwargs.get('temperature', default_temperature)
                )
            
            logger.info(f"📊 AI 回應統計:")
            logger.info(f"   - 總字符數: {len(response)}")
            logger.info(f"   - 總行數: {len(response.splitlines())}")
            logger.info(f"   - 前100字符: {response[:100]}...")
            logger.info(f"   - 是否以句號結尾: {response.strip().endswith(('。', '.', '！', '!', '？', '?'))}")
            
            # 檢查回應完整性
            if len(response) < 30:
                logger.warning(f"⚠️ 回應過短: {len(response)} 字符")
            
            # 檢查是否被截斷（沒有適當的結尾）
            if not response.strip().endswith(('。', '.', '！', '!', '？', '?', '」', '"', ')', '）', '：', ':')):
                logger.warning("⚠️ 回應可能被截斷，沒有適當的結尾")
                # 如果回應足夠長但沒有結尾，添加句號
                if len(response) > 50:
                    response = response.strip() + "。"
            
            # 保存對話記錄
            session['messages'].extend([
                {
                    'role': 'user',
                    'content': message,
                    'timestamp': datetime.now()
                },
                {
                    'role': 'assistant', 
                    'content': response,
                    'timestamp': datetime.now()
                }
            ])
            
            # 限制歷史記錄長度
            if len(session['messages']) > 20:
                session['messages'] = session['messages'][-20:]
            
            session['updated_at'] = datetime.now()
            
            logger.info(f"✅ 生成回應成功: {len(response)} 字符")
            
            return {
                'response': response,
                'session_id': session_id,
                'subject': session['subject'],
                'level': session['level'],
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ 生成回應失敗: {e}")
            return {
                'response': f'抱歉，我現在無法回答您的問題。請稍後再試。',
                'session_id': session_id,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    async def generate_response(self, session_id: str, message: str, **kwargs) -> Dict[str, Any]:
        """生成回應 - 別名方法"""
        return await self.get_response(session_id, message, **kwargs)
    
    def get_session_history(self, session_id: str, limit: int = 10) -> List[Dict]:
        """獲取會話歷史"""
        session = self.sessions.get(session_id)
        if not session:
            return []
        
        messages = session['messages'][-limit*2:]  # 每輪對話包含用戶和助手消息
        return [
            {
                'role': msg['role'],
                'content': msg['content'],
                'timestamp': msg['timestamp'].isoformat() if isinstance(msg['timestamp'], datetime) else msg['timestamp']
            }
            for msg in messages
        ]
    
    def clear_session(self, session_id: str) -> bool:
        """清除會話"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"🗑️ 清除會話: {session_id}")
            return True
        return False
    
    def get_active_sessions(self) -> List[str]:
        """獲取活躍會話列表"""
        return list(self.sessions.keys())
    
    def get_session_stats(self, session_id: str) -> Dict:
        """獲取會話統計信息"""
        session = self.sessions.get(session_id)
        if not session:
            return {}
        
        return {
            'session_id': session_id,
            'subject': session['subject'],
            'level': session['level'],
            'message_count': len(session['messages']),
            'created_at': session['created_at'].isoformat(),
            'updated_at': session['updated_at'].isoformat()
        }