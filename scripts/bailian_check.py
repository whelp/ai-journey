#!/usr/bin/env python3
"""百炼接入自检：读 .env，验证密钥、端点、模型可用性。

用法：
    cd ~/whelp/ai-journey
    python3 scripts/bailian_check.py [模型名]

只依赖标准库，不需要装 openai SDK。
"""
import json
import os
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env(path: Path) -> None:
    """把 .env 读进当前进程环境，已存在的变量不覆盖。"""
    if not path.exists():
        sys.exit(f"[FAIL] 找不到 {path}，先 cp .env.example .env 并填写")
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key, val = key.strip(), val.strip().strip('"').strip("'")
        os.environ.setdefault(key, val)


def call(url: str, key: str, payload: dict | None = None, timeout: int = 60) -> dict:
    data = None
    headers = {"Authorization": f"Bearer {key}"}
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def main() -> int:
    load_env(ROOT / ".env")

    key = os.environ.get("BAILIAN_API_KEY", "")
    base = os.environ.get("BAILIAN_BASE_URL", "").rstrip("/")
    model = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("BAILIAN_MODEL_DEFAULT", "qwen4-max")

    if not key.startswith("sk-"):
        sys.exit("[FAIL] BAILIAN_API_KEY 未设置或格式不对")
    if not base.startswith("https://"):
        sys.exit("[FAIL] BAILIAN_BASE_URL 未设置或格式不对")

    print(f"端点 : {base}")
    print(f"模型 : {model}\n")

    # 1. 列出模型
    try:
        models = call(f"{base}/models", key, timeout=20)
    except urllib.error.HTTPError as e:
        print(f"[FAIL] /models 返回 HTTP {e.code}，多半是密钥无效或无权限")
        print(e.read().decode(errors="replace")[:500])
        return 1
    except Exception as e:
        print(f"[FAIL] 连不上端点：{e}")
        return 1

    ids = [m["id"] for m in models.get("data", [])]
    print(f"[OK]   /models 返回 {len(ids)} 个模型")
    if model not in ids:
        print(f"[WARN] 目标模型 {model} 不在返回列表中，调用大概率失败")
    else:
        print(f"[OK]   目标模型 {model} 在列表中")

    # 2. 发一次最小请求
    t0 = time.time()
    try:
        resp = call(
            f"{base}/chat/completions",
            key,
            {
                "model": model,
                "messages": [{"role": "user", "content": "只回复两个字：收到"}],
                "max_tokens": 50,
            },
        )
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        print(f"[FAIL] 对话接口 HTTP {e.code}")
        print(body[:800])
        if "quota" in body.lower() or "额度" in body:
            print(">>> 提示：该模型免费额度已用尽，换 deepseek-v4.1-flash-1017 或本地 Ollama")
        if "model" in body.lower() and "not" in body.lower():
            print(">>> 提示：模型名或该模型未在本工作空间开通")
        return 1
    except Exception as e:
        print(f"[FAIL] 请求异常：{e}")
        return 1

    cost = time.time() - t0
    msg = resp["choices"][0]["message"]
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or ""
    usage = resp.get("usage", {})

    print(f"[OK]   对话成功，耗时 {cost:.2f}s")
    print(f"       回答 : {content.strip()[:120]}")
    if reasoning:
        print(f"       思考 : {reasoning.strip()[:80]}...（reasoning_tokens 也计费）")
    print(f"       用量 : prompt={usage.get('prompt_tokens')} completion={usage.get('completion_tokens')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
