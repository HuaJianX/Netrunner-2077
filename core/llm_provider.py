"""
LLM提供商 - 支持多模型切换
"""

import asyncio
import os
from typing import Dict, Any, Optional
from enum import Enum
import openai
import anthropic
from loguru import logger


class ModelType(Enum):
    GPT4 = "gpt-4"
    GPT35 = "gpt-3.5-turbo"
    CLAUDE3 = "claude-3-opus-20240229"
    CLAUDE2 = "claude-2.1"
    KIMI = "kimi-latest"


class LLMProvider:
    """LLM提供商，支持多模型切换"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.clients = {}
        self._initialize_clients()
    
    def _initialize_clients(self):
        """初始化各个LLM客户端"""
        
        # OpenAI客户端
        if openai_key := self.config.get("openai_api_key") or os.getenv("OPENAI_API_KEY"):
            self.clients["openai"] = openai.AsyncOpenAI(api_key=openai_key)
            logger.info("OpenAI client initialized")
        
        # Anthropic客户端
        if anthropic_key := self.config.get("anthropic_api_key") or os.getenv("ANTHROPIC_API_KEY"):
            self.clients["anthropic"] = anthropic.AsyncAnthropic(api_key=anthropic_key)
            logger.info("Anthropic client initialized")
        
        # Kimi客户端 (使用OpenAI兼容接口)
        if kimi_key := self.config.get("kimi_api_key") or os.getenv("KIMI_API_KEY"):
            self.clients["kimi"] = openai.AsyncOpenAI(
                api_key=kimi_key,
                base_url="https://api.moonshot.cn/v1"
            )
            logger.info("Kimi client initialized")
    
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model_type: ModelType = ModelType.GPT4,
        max_tokens: int = 1000,
        temperature: float = 0.7,
        **kwargs
    ) -> Dict[str, Any]:
        """生成LLM响应"""
        
        try:
            if model_type in [ModelType.GPT4, ModelType.GPT35]:
                return await self._generate_openai(prompt, system_prompt, model_type, max_tokens, temperature, **kwargs)
            elif model_type in [ModelType.CLAUDE3, ModelType.CLAUDE2]:
                return await self._generate_anthropic(prompt, system_prompt, model_type, max_tokens, temperature, **kwargs)
            elif model_type == ModelType.KIMI:
                return await self._generate_kimi(prompt, system_prompt, max_tokens, temperature, **kwargs)
            else:
                raise ValueError(f"Unsupported model type: {model_type}")
                
        except Exception as e:
            logger.error(f"Error generating LLM response: {str(e)}")
            return {
                "content": f"Error: {str(e)}",
                "confidence": 0.0,
                "model": model_type.value,
                "error": str(e)
            }
    
    async def _generate_openai(
        self,
        prompt: str,
        system_prompt: Optional[str],
        model_type: ModelType,
        max_tokens: int,
        temperature: float,
        **kwargs
    ) -> Dict[str, Any]:
        """使用OpenAI API生成"""
        
        if "openai" not in self.clients:
            raise ValueError("OpenAI client not initialized")
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = await self.clients["openai"].chat.completions.create(
            model=model_type.value,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs
        )
        
        content = response.choices[0].message.content
        
        return {
            "content": content,
            "confidence": 0.8,  # 可以根据需要调整
            "model": model_type.value,
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
        }
    
    async def _generate_anthropic(
        self,
        prompt: str,
        system_prompt: Optional[str],
        model_type: ModelType,
        max_tokens: int,
        temperature: float,
        **kwargs
    ) -> Dict[str, Any]:
        """使用Anthropic API生成"""
        
        if "anthropic" not in self.clients:
            raise ValueError("Anthropic client not initialized")
        
        messages = [{"role": "user", "content": prompt}]
        
        response = await self.clients["anthropic"].messages.create(
            model=model_type.value,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system_prompt,
            messages=messages,
            **kwargs
        )
        
        content = response.content[0].text
        
        return {
            "content": content,
            "confidence": 0.85,  # Claude通常有更高的置信度
            "model": model_type.value,
            "usage": {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens
            }
        }
    
    async def _generate_kimi(
        self,
        prompt: str,
        system_prompt: Optional[str],
        max_tokens: int,
        temperature: float,
        **kwargs
    ) -> Dict[str, Any]:
        """使用Kimi API生成"""
        
        if "kimi" not in self.clients:
            raise ValueError("Kimi client not initialized")
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = await self.clients["kimi"].chat.completions.create(
            model="moonshot-v1-8k",  # Kimi的模型名称
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs
        )
        
        content = response.choices[0].message.content
        
        return {
            "content": content,
            "confidence": 0.75,
            "model": "kimi-moonshot-v1",
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens
            }
        }
    
    def is_model_available(self, model_type: ModelType) -> bool:
        """检查模型是否可用"""
        if model_type in [ModelType.GPT4, ModelType.GPT35]:
            return "openai" in self.clients
        elif model_type in [ModelType.CLAUDE3, ModelType.CLAUDE2]:
            return "anthropic" in self.clients
        elif model_type == ModelType.KIMI:
            return "kimi" in self.clients
        return False
    
    async def get_model_info(self, model_type: ModelType) -> Dict[str, Any]:
        """获取模型信息"""
        if not self.is_model_available(model_type):
            return {"available": False, "error": "Model not configured"}
        
        model_info = {
            "available": True,
            "model_type": model_type.value,
            "provider": self._get_provider_for_model(model_type)
        }
        
        return model_info
    
    def _get_provider_for_model(self, model_type: ModelType) -> str:
        """获取模型对应的提供商"""
        if model_type in [ModelType.GPT4, ModelType.GPT35]:
            return "openai"
        elif model_type in [ModelType.CLAUDE3, ModelType.CLAUDE2]:
            return "anthropic"
        elif model_type == ModelType.KIMI:
            return "kimi"
        return "unknown"
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        health_status = {}
        
        for provider_name in ["openai", "anthropic", "kimi"]:
            if provider_name in self.clients:
                try:
                    # 尝试生成一个简单的响应来检查健康状态
                    if provider_name == "openai":
                        response = await self.clients[provider_name].chat.completions.create(
                            model="gpt-3.5-turbo",
                            messages=[{"role": "user", "content": "Hello"}],
                            max_tokens=5
                        )
                    elif provider_name == "anthropic":
                        response = await self.clients[provider_name].messages.create(
                            model="claude-3-haiku-20240307",
                            max_tokens=5,
                            messages=[{"role": "user", "content": "Hello"}]
                        )
                    elif provider_name == "kimi":
                        response = await self.clients[provider_name].chat.completions.create(
                            model="moonshot-v1-8k",
                            messages=[{"role": "user", "content": "Hello"}],
                            max_tokens=5
                        )
                    
                    health_status[provider_name] = {"status": "healthy", "response_time": "normal"}
                    
                except Exception as e:
                    health_status[provider_name] = {"status": "unhealthy", "error": str(e)}
            else:
                health_status[provider_name] = {"status": "not_configured"}
        
        return health_status