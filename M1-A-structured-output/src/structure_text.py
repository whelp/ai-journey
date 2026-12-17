"""M1-A 函数库：一个脚本干所有事。

按 README 里的分区顺序往下写即可。本文件只有签名和 TODO，不含实现——
核心逻辑是 M1-A 的验收对象，由你自己写。

接口契约（冻结，不要改签名）：
    structure_text(text: str, *, model: str | None = None,
                   max_attempts: int = 2) -> StructureResult
"""

# ── 1. 配置 ─────────────────────────────────────────────────────────
# 从 .env 读连接参数：地址、模型名、密钥（本地 Ollama 一套 / 云端百炼一套）。
# 不要硬编码 IP / 模型名 / 密钥（A10）。
# 单价不在这里：函数运行时不消费单价，它属于成本/延迟表的
# 「单价来源」「单条成本」两列，测量时按定价文档填；T2「单价不写进代码」
# 指的是别把单价数字硬编码进 .py，不是「从 env 读单价」。
# 本地模型固定 qwen3:8b；模型名不写死在逻辑里，走配置。
import argparse
import json
import sys
import time
from httpx import TimeoutException
import httpx
import ollama
from ollama import ChatResponse
import openai
from pathlib import Path
from typing import Any, ClassVar

import jsonschema
from openai.types.chat.completion_create_params import ResponseFormat
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env 在项目根（src/ 的上两级）。用绝对路径，避免换个工作目录就读不到配置。
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class ModelConf(BaseSettings):
    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_file=ENV_FILE,
        env_prefix="MODEL_",
        extra='ignore'
    )

    provider: str = Field(default="ollama", description="选择那个平台")
    attempts: int = Field(default=2, description="请求模型尝试次数（1 或 2）")

class OllamaModelConf(BaseSettings):
    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_file=ENV_FILE,
        env_prefix="OLLAMA_",
        extra='ignore'
    )

    base_url: str = Field(default="", description="Ollama请求路径")
    model: str = Field(default="", description="大模型名称")

class BailianModelConf(BaseSettings):
    model_config: ClassVar[SettingsConfigDict] = SettingsConfigDict(
        env_file=ENV_FILE,
        env_prefix="BAILIAN_",
        extra='ignore'
    )

    base_url: str = Field(default="", description="OpenAI请求路径")
    model: str = Field(default="", description="大模型名称")
    api_key: str = Field(default="", description="API密钥")

# ── 2. 错误 ─────────────────────────────────────────────────────────
# TODO: 定义 5 个失败类型（继承 Exception 即可）：
#   InvalidInput / UpstreamUnavailable / UpstreamTimeout /
#   ParseFailed / ValidationFailed
# 触发条件见 docs/需求/M1-A-结构化输出.md §5 错误对应表。

class InvalidInputError(Exception):
    """输入参数非法或不符合预期格式。"""
    field: str
    reason: str | None
    value: object | None
    exit: int = 1

    def __init__(self, field:str, *, exit_code: int | None = None, reason:str = "参数不合法", value: object = None) -> None:
        super().__init__(f"{field}--{reason}")
        self.field = field
        self.reason = reason
        self.value = value
        if exit_code is not None:
            self.exit_code = exit_code

class UpstreamUnavailableError(Exception):
    """上游服务不可用（如连接被拒、返回 5xx 等）。"""
    exit_code  = 2

class UpstreamTimeoutError(Exception):
    """上游服务请求超时。"""
    exit_code  = 3

class ParseFailedError(Exception):
    """对上游返回内容进行解析时失败。"""
    exit_code  = 4

class ValidationFailedError(Exception):
    """数据通过解析但校验未通过（如字段缺失、取值越界等）。"""
    exit_code  = 5

# 契约要求的无后缀名字（§5 / R5），与上面的实现类指向同一个对象。
InvalidInput = InvalidInputError
UpstreamUnavailable = UpstreamUnavailableError
UpstreamTimeout = UpstreamTimeoutError
ParseFailed = ParseFailedError
ValidationFailed = ValidationFailedError


# ── 3. Schema 与业务校验 ─────────────────────────────────────────────
# TODO: SCHEMA 必须含 enum / minimum / maximum / additionalProperties:false / required（A5）
#       category: 账单 / 故障 / 咨询 / 其他
#       priority: enum[1,2,3,4,5]，category=其他 时固定 5
# TODO: parse 后业务校验：category 在枚举内、priority 1–5、多余字段拒绝（A6）
#       背景里的失败样本 priority=1000000000000000 必须被这里挡住。

SCHEMA: dict[str, object] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["category", "priority"],
    "properties": {
        "category": {
            "type": "string",
            "enum": ["账单", "故障", "咨询", "其他"]
        },
        "priority": {
            "type": "integer",
            "enum": [1, 2, 3, 4, 5],
            "minimum": 1,
            "maximum": 5
        }
    }
}

def parse_and_validate(raw: str) :
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        raise ParseFailedError

    try:
        jsonschema.validate(instance=obj, schema=SCHEMA)
    except jsonschema.ValidationError:
        raise ValidationFailedError
    if obj["category"] == '其他' and not obj["priority"] == 5:
        raise ValidationFailedError
    if not obj["category"] or obj["category"] not in ["账单", "故障", "咨询", "其他"]:
        raise ValidationFailedError
    if not obj["priority"] or obj["priority"] not in [1, 2, 3, 4, 5]:
        raise ValidationFailedError



# ── 4. 主接口 ───────────────────────────────────────────────────────
class StructureResult(BaseModel):

    def __init__(self, /, **data: Any) -> None:
        super().__init__(**data)

    data: dict[str, Any]
    raw: str
    attempts: int
    elapsed_ms: int


SYSTEM_PROMPT="你是工单分类助手，严格按 schema 输出 JSON。如果category=其他 时 priority 固定 5"

def structure_text(
    text: str
) -> StructureResult:
    """任意文本 → 固定结构。

    TODO 步骤：
      1. 入参校验（空 / 超长 / 类型不对 → InvalidInput）
      2. ollama.Client.chat(..., format=SCHEMA)，禁止字符串拼 JSON（T4）
      3. 解析 → schema 校验 → 业务校验
      4. 解析/schema/业务失败：最多 1 次修复重试，attempts 记 2（A7）
      5. 网络连不上 / 超时：不重试，直接抛 UpstreamUnavailable / UpstreamTimeout（T6）
      6. 重试后仍失败 → ParseFailed / ValidationFailed
      7. 计时从进入到返回 → elapsed_ms
      8. 不向 stdout 打印，日志走 stderr（T8）
    """
    
    elapsed_start_ms = int(time.time() * 1000)

    # 注解是给静态检查看的，运行时不强制；契约 §5 要求类型不对也要抛 InvalidInput，故保留校验。
    if not isinstance(text, str) or not text.strip() or len(text) > 1000:  # pyright: ignore[reportUnnecessaryIsInstance]
        raise InvalidInputError("text")

    model_conf = ModelConf()
    provider = model_conf.provider
    attempts = model_conf.attempts  # 总调用次数：1 或 2（首次 + 1 次修复重试）
    if attempts not in (1, 2):
        raise InvalidInputError("attempts", reason="必须是 1 或 2（首次+1 次重试）", value=attempts)

    base_url = ""
    model = ""
    api_key = ""
    if provider == 'ollama':
        ollama_model_conf = OllamaModelConf()
        base_url = ollama_model_conf.base_url
        model = ollama_model_conf.model
    elif provider == 'bailian':
        bailian_model_conf = BailianModelConf()
        base_url = bailian_model_conf.base_url
        model = bailian_model_conf.model
        api_key = bailian_model_conf.api_key
        if not api_key.strip():
            raise InvalidInputError("api_key")
    else:
        raise InvalidInputError("provider", value=provider)

    if not base_url.strip():
        raise InvalidInputError("base_url")
    
    if not model.strip():
        raise InvalidInputError("model")

    # options = {}
    if provider == 'ollama':
        client = ollama.Client(host=base_url) 
        try: 
            content: dict[str, Any] = {}
            raw = ""
            exec_num = 0
            for i in range(attempts):
                response: ChatResponse = client.chat(
                    model=model, 
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": text}
                    ],
                    format=SCHEMA,
                    think=False,
                    stream=False)
                message = response.message
                if message.content is None or not message.content.strip():
                    if i == attempts - 1:
                        raise ParseFailedError
                    print(f"工单分类结果为空，重试第{i+1}次", file=sys.stderr)
                    continue
                else:
                    try:
                        parse_and_validate(message.content)
                        content = json.loads(message.content)
                    except ValidationFailedError:
                        if i == attempts - 1:
                            raise ValidationFailedError
                        print(f"响应结果校验失败，原始数据：{message.content}, 重试第{i+1}次", file=sys.stderr)
                        continue
                    except ParseFailedError:
                        if i == attempts - 1:
                            raise ParseFailedError
                        print(f"响应结果解析失败，原始数据：{message.content}, 重试第{i+1}次", file=sys.stderr)
                        continue
                exec_num = i + 1
                raw = message.content
                break
            elapsed_end_ms = int(time.time() * 1000)
            elapsed_ms = elapsed_end_ms - elapsed_start_ms
            return StructureResult(data=content, raw=raw, attempts= exec_num, elapsed_ms=elapsed_ms)
        # 5. 网络连不上 / 超时：不重试，直接抛 UpstreamUnavailable / UpstreamTimeout（T6）
        except TimeoutException:
            raise UpstreamTimeoutError
        except (ollama.ResponseError, httpx.ConnectError):
            raise UpstreamUnavailableError
        finally:
            client.close()
    else:  # provider == 'bailian'：OpenAI 兼容模式
        client = openai.OpenAI(base_url=base_url, api_key=api_key)
        try:
            content: dict[str, Any] = {}
            raw = ""
            exec_num = 0
            for i in range(attempts):
                openai_response = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": text},
                    ],
                    # 百炼 OpenAI 兼容模式用 response_format 约束 JSON（等价 ollama 的 format=SCHEMA）
                    response_format={"type": "json_schema", "json_schema": {"name": "response_schema", "strict": True, "schema": SCHEMA}},
                    stream=False,
                )
                message = openai_response.choices[0].message
                if message.content is None or not message.content.strip():
                    if i == attempts - 1:
                        raise ParseFailedError
                    print(f"百炼分类结果为空，重试第{i+1}次", file=sys.stderr)
                    continue
                else:
                    try:
                        parse_and_validate(message.content)
                        content = json.loads(message.content)
                    except ValidationFailedError:
                        if i == attempts - 1:
                            raise ValidationFailedError
                        print(f"百炼响应校验失败，原始数据：{message.content}, 重试第{i+1}次", file=sys.stderr)
                        continue
                    except ParseFailedError:
                        if i == attempts - 1:
                            raise ParseFailedError
                        print(f"百炼响应解析失败，原始数据：{message.content}, 重试第{i+1}次", file=sys.stderr)
                        continue
                exec_num = i + 1
                raw = message.content
                break
            elapsed_end_ms = int(time.time() * 1000)
            elapsed_ms = elapsed_end_ms - elapsed_start_ms
            return StructureResult(data=content, raw=raw, attempts= exec_num, elapsed_ms=elapsed_ms)
        # openai SDK 的超时/连接异常：不重试，直接分类抛出（T6）
        except openai.APITimeoutError:
            raise UpstreamTimeoutError
        except (openai.APIConnectionError, openai.APIStatusError):
            raise UpstreamUnavailableError
        finally:
            client.close()


# ── 5. CLI（可选） ──────────────────────────────────────────────────
# 若做命令行入口：读 stdin 文本，stdout 只输出最终 JSON，日志全部走 stderr。
if __name__ == "__main__":
    parser = argparse.ArgumentParser("结构化输出")
    parser.add_argument("-f", "--input-file", type=Path, required=True, help="输入文件") # pyright: ignore[reportUnusedCallResult]
    args = parser.parse_args()
    input_file: Path = args.input_file
    if not input_file.exists():
        raise FileNotFoundError
    
    try:
        with open(file=input_file, mode="r", encoding="UTF-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                result = structure_text(line)
                print(result.model_dump_json())
    except InvalidInputError as e:
        print(e, file=sys.stderr)
        raise SystemExit(e.exit_code)
    except UpstreamUnavailableError as e:
        print("上游服务不可用", file=sys.stderr)
        raise SystemExit(e.exit_code)
    except UpstreamTimeoutError as e:
        print("上游服务连接超时", file=sys.stderr)
        raise SystemExit(e.exit_code)
    except ParseFailedError as e:
        print("返回结果解析失败", file=sys.stderr)
        raise SystemExit(e.exit_code)
    except ValidationFailedError as e:
        print("参数校验失败", file=sys.stderr)
        raise SystemExit(e.exit_code)
    
