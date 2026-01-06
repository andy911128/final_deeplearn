"""
語言模型服務 - 處理 AI 對話生成
"""
import os
import logging
from typing import Optional, List, Dict, Any
import openai
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

class LMService:
    """語言模型服務類"""
    
    def __init__(self, model_provider: str = None):
        """
        初始化語言模型服務
        
        Args:
            model_provider: 模型提供商 ("openai", "gemini", "auto")
        """
        self.model_provider = model_provider or os.getenv("DEFAULT_MODEL_PROVIDER", "auto")
        self.openai_client = None
        self.gemini_model = None
        self.current_model = None
        self._initialize_models()
    
    def _initialize_models(self):
        """初始化可用的模型"""
        try:
            # 嘗試初始化 Gemini (優先)
            gemini_api_key = os.getenv("GEMINI_API_KEY")
            if gemini_api_key:
                genai.configure(api_key=gemini_api_key)
                
                # 使用 Gemini 2.5 Flash
                model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
                
                # 配置生成參數
                generation_config = genai.types.GenerationConfig(
                    max_output_tokens=int(os.getenv("GEMINI_MAX_TOKENS", "8192")),
                    temperature=float(os.getenv("GEMINI_TEMPERATURE", "0.7")),
                    top_p=0.9,
                    top_k=50
                )
                
                # 針對教育內容的寬鬆安全設置
                safety_settings = [
                    {
                        "category": "HARM_CATEGORY_HARASSMENT",
                        "threshold": "BLOCK_ONLY_HIGH"
                    },
                    {
                        "category": "HARM_CATEGORY_HATE_SPEECH",
                        "threshold": "BLOCK_ONLY_HIGH"
                    },
                    {
                        "category": "HARM_CATEGORY_SEXUALLY_EXPLICIT",
                        "threshold": "BLOCK_ONLY_HIGH"
                    },
                    {
                        "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                        "threshold": "BLOCK_ONLY_HIGH"
                    }
                ]
                
                self.gemini_model = genai.GenerativeModel(
                    model_name=model_name,
                    generation_config=generation_config,
                    safety_settings=safety_settings
                )
                
                self.model_provider = "gemini"
                self.current_model = model_name
                
                logger.info(f"✅ Gemini 2.5 Flash 模型初始化成功:")
                logger.info(f"  - 模型: {model_name}")
                logger.info(f"  - 最大 tokens: {generation_config.max_output_tokens}")
                logger.info(f"  - 溫度: {generation_config.temperature}")
            
            # 嘗試初始化 OpenAI (備用)
            openai_api_key = os.getenv("OPENAI_API_KEY")
            if openai_api_key and not self.gemini_model:
                openai.api_key = openai_api_key
                self.openai_client = openai
                self.model_provider = "openai"
                self.current_model = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
                logger.info(f"✅ OpenAI 模型初始化成功: {self.current_model}")
            
            # 自動選擇模式
            if self.model_provider == "auto":
                if self.gemini_model:
                    self.model_provider = "gemini"
                    logger.info("🤖 自動選擇: Gemini")
                elif self.openai_client:
                    self.model_provider = "openai"
                    logger.info("🤖 自動選擇: OpenAI")
                else:
                    raise Exception("沒有可用的 AI 模型")
            
        except Exception as e:
            logger.error(f"❌ 模型初始化失敗: {e}")
            raise Exception(f"模型初始化失敗: {e}")
    
    async def generate_response(
        self, 
        prompt: str, 
        max_tokens: int = None,
        temperature: float = None
    ) -> str:
        """
        生成 AI 回復
        
        Args:
            prompt: 輸入提示
            max_tokens: 最大令牌數
            temperature: 創造性參數 (0-1)
            
        Returns:
            AI 生成的回復
        """
        try:
            # 使用更大的默認值
            max_tokens = max_tokens or int(os.getenv("GEMINI_MAX_TOKENS", "8192"))
            temperature = temperature or float(os.getenv("GEMINI_TEMPERATURE", "0.7"))
            
            logger.info(f"🔧 生成參數: max_tokens={max_tokens}, temperature={temperature}")
            
            if self.model_provider == "gemini":
                return await self._generate_with_gemini(prompt, max_tokens, temperature)
            elif self.model_provider == "openai":
                return await self._generate_with_openai(prompt, max_tokens, temperature)
            else:
                raise Exception(f"不支持的模型提供商: {self.model_provider}")
                
        except Exception as e:
            logger.error(f"生成回復失敗: {e}")
            raise Exception(f"生成回復失敗: {e}")
    
    async def _generate_with_gemini(
        self, prompt: str, max_tokens: int, temperature: float
    ) -> str:
        """使用 Gemini API 生成回復"""
        try:
            # 針對 Gemini 2.5 Flash 的優化配置
            generation_config = genai.types.GenerationConfig(
                max_output_tokens=max_tokens,
                temperature=temperature,
                top_p=0.9,  # 稍微提高以獲得更多樣化的回應
                top_k=50    # 增加 top_k 值
            )
            
            logger.info(f"🤖 Gemini 2.5 Flash 配置:")
            logger.info(f"   - max_output_tokens: {max_tokens}")
            logger.info(f"   - temperature: {temperature}")
            logger.info(f"   - 提示長度: {len(prompt)} 字符")
            
            # 生成回復
            response = self.gemini_model.generate_content(
                prompt,
                generation_config=generation_config
            )
            
            # 檢查響應
            if not response.text:
                logger.error("❌ Gemini 回應為空")
                
                # 檢查候選回應
                if hasattr(response, 'candidates') and response.candidates:
                    for i, candidate in enumerate(response.candidates):
                        logger.info(f"候選回應 {i}: {candidate}")
                        if hasattr(candidate, 'finish_reason'):
                            logger.info(f"結束原因 {i}: {candidate.finish_reason}")
                
                # 檢查是否被安全過濾器阻止
                if hasattr(response, 'prompt_feedback'):
                    logger.warning(f"提示反饋: {response.prompt_feedback}")
                    if hasattr(response.prompt_feedback, 'block_reason'):
                        logger.warning(f"阻止原因: {response.prompt_feedback.block_reason}")
                    return "抱歉，我無法回應這個內容。請嘗試其他話題。"
                
                return "抱歉，我現在無法生成回復。請稍後再試。"
            
            result = response.text.strip()
            logger.info(f"✅ Gemini 2.5 Flash 回復統計:")
            logger.info(f"   - 字符數: {len(result)}")
            logger.info(f"   - 行數: {len(result.splitlines())}")
            logger.info(f"   - 前100字符: {result[:100]}...")
            
            # 檢查回應是否被截斷
            if hasattr(response, 'candidates') and response.candidates:
                candidate = response.candidates[0]
                if hasattr(candidate, 'finish_reason'):
                    finish_reason = candidate.finish_reason
                    logger.info(f"🏁 完成原因: {finish_reason}")
                    
                    if finish_reason == "MAX_TOKENS":
                        logger.warning("⚠️ 回應因達到最大 token 限制而被截斷")
                    elif finish_reason == "SAFETY":
                        logger.warning("⚠️ 回應因安全原因被截斷")
            
            return result
            
        except Exception as e:
            logger.error(f"Gemini 2.5 Flash API 調用失敗: {e}")
            logger.error(f"錯誤類型: {type(e).__name__}")
            logger.error(f"錯誤詳情: {str(e)}")
            
            # 如果是配額或API錯誤，提供友好的錯誤信息
            if "quota" in str(e).lower() or "exceeded" in str(e).lower():
                raise Exception("API 配額已用完，請稍後再試")
            elif "api_key" in str(e).lower() or "authentication" in str(e).lower():
                raise Exception("API 金鑰無效，請檢查配置")
            elif "safety" in str(e).lower():
                raise Exception("內容被安全過濾器阻止")
            else:
                raise Exception(f"Gemini API 調用失敗: {e}")
    
    async def _generate_with_openai(
        self, prompt: str, max_tokens: int, temperature: float
    ) -> str:
        """使用 OpenAI API 生成回復"""
        try:
            response = self.openai_client.chat.completions.create(
                model=self.current_model,
                messages=[
                    {"role": "system", "content": "你是一個有幫助的 AI 助手。"},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"OpenAI API 調用失敗: {e}")
            raise Exception(f"OpenAI API 調用失敗: {e}")
    
    async def generate_with_context(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = None,
        temperature: float = None
    ) -> str:
        """
        基於對話上下文生成回復
        
        Args:
            messages: 對話消息列表 [{"role": "user/assistant", "content": "..."}]
            max_tokens: 最大令牌數
            temperature: 創造性參數
            
        Returns:
            AI 生成的回復
        """
        try:
            max_tokens = max_tokens or int(os.getenv("GEMINI_MAX_TOKENS", "8192"))
            temperature = temperature or float(os.getenv("GEMINI_TEMPERATURE", "0.7"))
            
            if self.model_provider == "gemini":
                return await self._generate_context_gemini(messages, max_tokens, temperature)
            elif self.model_provider == "openai":
                return await self._generate_context_openai(messages, max_tokens, temperature)
            else:
                raise Exception(f"不支持的模型提供商: {self.model_provider}")
                
        except Exception as e:
            logger.error(f"上下文生成失敗: {e}")
            raise Exception(f"上下文生成失敗: {e}")
    
    async def _generate_context_gemini(
        self, messages: List[Dict[str, str]], max_tokens: int, temperature: float
    ) -> str:
        """使用 Gemini API 基於上下文生成"""
        try:
            # 將對話歷史轉換為單一提示
            context_prompt = ""
            for msg in messages:
                role = "用戶" if msg["role"] == "user" else "助手"
                context_prompt += f"{role}: {msg['content']}\n"
            
            context_prompt += "助手: "
            
            generation_config = genai.types.GenerationConfig(
                max_output_tokens=max_tokens,
                temperature=temperature,
                top_p=0.9,
                top_k=50
            )
            
            response = self.gemini_model.generate_content(
                context_prompt,
                generation_config=generation_config
            )
            
            if not response.text:
                return "抱歉，我現在無法生成回復。請稍後再試。"
            
            return response.text.strip()
            
        except Exception as e:
            logger.error(f"Gemini 上下文生成失敗: {e}")
            raise Exception(f"Gemini 上下文生成失敗: {e}")
    
    async def _generate_context_openai(
        self, messages: List[Dict[str, str]], max_tokens: int, temperature: float
    ) -> str:
        """使用 OpenAI API 基於上下文生成"""
        try:
            # 轉換消息格式
            formatted_messages = []
            for msg in messages:
                formatted_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
            
            response = self.openai_client.chat.completions.create(
                model=self.current_model,
                messages=formatted_messages,
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"OpenAI 上下文生成失敗: {e}")
            raise Exception(f"OpenAI 上下文生成失敗: {e}")
    
    def get_available_models(self) -> List[str]:
        """獲取可用模型列表"""
        models = []
        
        if self.gemini_model:
            models.extend([
                "gemini-2.5-flash",
                "gemini-2.0-flash-exp",
                "gemini-pro",
                "gemini-pro-vision"
            ])
        
        if self.openai_client:
            models.extend([
                "gpt-3.5-turbo",
                "gpt-4",
                "gpt-4-turbo-preview"
            ])
        
        return models
    
    def switch_model(self, model_name: str) -> bool:
        """
        切換模型
        
        Args:
            model_name: 模型名稱
            
        Returns:
            是否切換成功
        """
        try:
            available_models = self.get_available_models()
            
            if model_name not in available_models:
                raise Exception(f"模型 {model_name} 不可用")
            
            # 確定提供商
            if model_name.startswith("gpt"):
                self.model_provider = "openai"
            elif model_name.startswith("gemini"):
                self.model_provider = "gemini"
            
            self.current_model = model_name
            logger.info(f"已切換到模型: {model_name}")
            return True
            
        except Exception as e:
            logger.error(f"模型切換失敗: {e}")
            return False
    
    def get_model_info(self) -> Dict[str, Any]:
        """獲取當前模型信息"""
        return {
            "current_model": self.current_model,
            "provider": self.model_provider,
            "available_models": self.get_available_models(),
            "status": "active" if self.current_model else "inactive",
            "config": {
                "max_tokens": int(os.getenv("GEMINI_MAX_TOKENS", "8192")),
                "temperature": float(os.getenv("GEMINI_TEMPERATURE", "0.7"))
            }
        }
    
    async def test_connection(self) -> Dict[str, bool]:
        """測試模型連接"""
        results = {}
        
        # 測試 Gemini
        if self.gemini_model:
            try:
                test_response = self.gemini_model.generate_content("Hello")
                results["gemini"] = bool(test_response.text)
            except Exception as e:
                logger.error(f"Gemini 連接測試失敗: {e}")
                results["gemini"] = False
        
        # 測試 OpenAI
        if self.openai_client:
            try:
                test_response = self.openai_client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": "Hello"}],
                    max_tokens=5
                )
                results["openai"] = True
            except Exception as e:
                logger.error(f"OpenAI 連接測試失敗: {e}")
                results["openai"] = False
        
        return results