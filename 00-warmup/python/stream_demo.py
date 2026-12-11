# stream_demo.py
# 流式调用大模型 demo 示例

from collections.abc import AsyncIterator
import sys

from ollama._types import GenerateResponse
import asyncio
from typing import ClassVar

import ollama
from pydantic import Field
from pydantic_settings import BaseSettings, CliApp, SettingsConfigDict

class OllamaConf(BaseSettings):
    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_prefix="OLLAMA_",
        extra='ignore',
        env_file='.env'
    )
    model: str = "qwen3:8b"
    base_url: str = "http://127.0.0.1:43343"
    top_k: int = 10
    top_p: float = 0.3
    think: bool = False

class AdviceRequest(BaseSettings):
    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        cli_enforce_required=True,
        cli_parse_args=True, # 支持从命令行获取参数
        cli_kebab_case=True, # 下划线_参数转换成短横杠-
        cli_shortcuts={"question": "q", "model": "m"},
        extra='ignore'
    )

    model: str = Field("", description="模型名称")
    question: str = Field(description="咨询的问题")

async def stream_advice(request: AdviceRequest) -> AsyncIterator[str]:
    config = OllamaConf()
    client = ollama.AsyncClient(host=config.base_url)
    model = request.model
    if not model.strip():
        model = config.model
    try: 
        response_iterator: AsyncIterator[GenerateResponse] = await client.generate(
            model=model,
            prompt=request.question,
            think=config.think,
            stream=True,
            options={"top_k": config.top_k, "top_p": config.top_p}
        )

        async for chunk in response_iterator:
            if chunk.response is not None:
                yield chunk.response
    finally:
        await client.close()

async def run_stream(request: AdviceRequest) -> int:
    try:
        text_iterator = stream_advice(request)
        async for text in text_iterator:
            print(text, end="", flush=True)

    except ollama.ResponseError as e:
        if e.status_code == 502:
            return 3
        return 4
    return 0


if __name__ == "__main__":
    try: 
        advice_request: AdviceRequest = CliApp.run(AdviceRequest)
        result = asyncio.run(main=run_stream(advice_request))
        raise SystemExit(result)
    except Exception:
        print("未知异常", file=sys.stderr)
        raise SystemExit(1)