import os
from dataclasses import dataclass

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()


@dataclass
class LLMConfig:
    api_key: str
    model: str = "qwen-plus"
    base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    temperature: float = 0.2


class QwenLLM:
    def __init__(self, config: LLMConfig):
        self.config = config
        if not config.api_key:
            raise ValueError("Missing DASHSCOPE_API_KEY or Qwen API key.")
        self.client = OpenAI(api_key=config.api_key, base_url=config.base_url)

    @classmethod
    def from_env(cls) -> "QwenLLM":
        return cls(
            LLMConfig(
                api_key=os.getenv("DASHSCOPE_API_KEY", ""),
                model=os.getenv("QWEN_MODEL", "qwen-plus"),
                base_url=os.getenv(
                    "QWEN_BASE_URL",
                    "https://dashscope.aliyuncs.com/compatible-mode/v1",
                ),
            )
        )

    def chat(self, system_prompt: str, user_prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.config.model,
            temperature=self.config.temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content or ""
