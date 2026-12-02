#!/usr/bin/env python3
"""M0 验收脚本：本地模型 / 结构化输出 / 云 API 三项连通性检查。

用法（在仓库根目录）：
    .venv/bin/python 01-hello-llm/check_env.py

判定标准（对应路线文档 §5.2 四项通过标准）：
    1. 本地模型能回话
    2. 云 API 能调通
    3. 结构化输出连跑 10 次不崩
    4. GitHub 有首次提交 —— 这条不在脚本里，看 git log
"""
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def windows_host() -> str:
    """WSL2 里取 Windows 主机地址（默认网关）。非 WSL 环境返回 127.0.0.1。"""
    route = Path("/proc/net/route")
    if route.exists():
        for line in route.read_text().splitlines()[1:]:
            f = line.split()
            if len(f) > 2 and f[1] == "00000000":
                gw = int(f[2], 16)
                return ".".join(str((gw >> (8 * i)) & 0xFF) for i in range(4))
    return "127.0.0.1"


def ollama_base() -> str:
    host = os.environ.get("OLLAMA_HOST") or windows_host()
    if not host.startswith("http"):
        host = f"http://{host}"
    if ":" not in host.rsplit("//", 1)[-1]:
        host = f"{host}:11434"
    return host


def load_env(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if s and not s.startswith("#") and "=" in s:
            k, v = s.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def check_local(base: str) -> bool:
    from ollama import Client

    c = Client(host=base)
    print(f"[1/3] 本地模型 {base}")
    t0 = time.time()
    r = c.chat(model="qwen3:8b", messages=[{"role": "user", "content": "用一句话介绍你自己"}], think=False)
    dt = time.time() - t0
    text = (r["message"]["content"] or "").strip()
    print(f"      耗时 {dt:.1f}s，回答：{text[:70]}")
    return bool(text)


SCHEMA = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": ["账单", "故障", "咨询"]},
        "priority": {"type": "integer"},
    },
    "required": ["category", "priority"],
}

SAMPLES = [
    "我的宽带昨天开始断网了",
    "这个月话费怎么多扣了 30 块",
    "我想咨询一下套餐升级",
    "光猫指示灯一直是红的",
    "发票什么时候能开出来",
    "手机信号在房间里特别差",
    "副卡能不能单独办流量包",
    "账单里有个陌生增值业务",
    "宽带装好后一直没上门",
    "我想换个更便宜的套餐",
]


def check_structured(base: str) -> bool:
    from ollama import Client

    c = Client(host=base)
    print(f"[2/3] 结构化输出 × {len(SAMPLES)}")
    ok, total = 0, 0.0
    for i, text in enumerate(SAMPLES, 1):
        t0 = time.time()
        try:
            r = c.chat(
                model="qwen3:8b",
                messages=[{"role": "user", "content": text}],
                format=SCHEMA,
                think=False,
            )
            data = json.loads(r["message"]["content"])
            assert data["category"] in SCHEMA["properties"]["category"]["enum"]
            assert isinstance(data["priority"], int)
            ok += 1
            print(f"      {i:2d}. {data['category']}/{data['priority']}  <- {text}")
        except Exception as e:
            print(f"      {i:2d}. 失败：{type(e).__name__}: {e}  <- {text}")
        total += time.time() - t0
    print(f"      成功率 {ok}/{len(SAMPLES)}，平均 {total / len(SAMPLES):.1f}s/条")
    return ok == len(SAMPLES)


def check_cloud() -> bool:
    load_env(ROOT / ".env")
    key = os.environ.get("BAILIAN_API_KEY", "")
    base = os.environ.get("BAILIAN_BASE_URL", "").rstrip("/")
    model = os.environ.get("BAILIAN_MODEL_DEFAULT", "qwen4-max")
    print(f"[3/3] 云 API {model}")
    if not key or not base:
        print("      跳过：.env 里没有 BAILIAN_API_KEY / BAILIAN_BASE_URL")
        return False
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "只回复两个字：收到"}],
        "max_tokens": 50,
    }).encode()
    req = urllib.request.Request(
        f"{base}/chat/completions", data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode())
    except Exception as e:
        print(f"      失败：{e}")
        return False
    dt = time.time() - t0
    msg = data["choices"][0]["message"]
    print(f"      耗时 {dt:.1f}s，回答：{(msg.get('content') or '').strip()[:70]}")
    print(f"      用量：{data.get('usage')}")
    return bool((msg.get("content") or "").strip())


def main() -> int:
    base = ollama_base()
    print(f"环境：python {sys.version.split()[0]}，OLLAMA 目标 {base}\n")
    r1 = check_local(base)
    r2 = check_structured(base)
    r3 = check_cloud()
    print("\n结果：")
    for name, ok in (("本地模型回话", r1), ("结构化 10 次不崩", r2), ("云 API 调通", r3)):
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    return 0 if (r1 and r2 and r3) else 1


if __name__ == "__main__":
    sys.exit(main())
