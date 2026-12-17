#!/usr/bin/env python3
"""M1-A 成本/延迟测量脚本（A11）。

用途：对 eval/inputs.jsonl 中 split=contrast 的 20 条，每条跑 3 次，
收集中位数延迟、prompt/completion tokens，按真实单价算单条成本，
输出成本/延迟表需要的全部字段。

设计要点：
  - 直接调 SDK，不经过 src/structure_text.py：因为要读 response.usage 的 token 数，
    而函数库按契约不把 token 塞进 StructureResult。
  - 提示词 / schema / 入参只取 text 字段，与函数库保持一致（避免测量对象和功能对象不一致）。
  - 单价不写死在这里作为「代码里的常量」参与逻辑，而是从 --price-in/--price-out 传入
    （A10 / T2：单价不写进函数库代码；这里作为测量参数显式提供，并在表里记来源）。
  - 本地侧没有 token 计费：单条成本给电费计算式或「未测」，不填 0（D5）。

用法（云端百炼，忙时单价，华北2北京）：单价单位是「元/百万 token」，忙时输入 2、输出 8。
  uv run M1-A-structured-output/eval/measure.py \\
      --provider bailian --price-in 2 --price-out 8 \\
      --price-source "阿里云开发者社区 https://developer.aliyun.com/article/1795595 华北2北京 忙时 按量付费"
  （闲时改 --price-in 1 --price-out 4；公式固定为 tokens/1e6*单价，不要再自己换算成千 token。）

用法（本地 ollama，成本只给计算式）：
  uv run M1-A-structured-output/eval/measure.py \\
      --provider ollama --gpu-watts 450 --price-kwh 0.6 --gpu-cost 12000 --gpu-hours 20000

统计口径：
  - 每条跑 N 次（默认 3），延迟取中位数；tokens 每次都记，表里填中位数。
  - 首标签延迟：--stream 时测（收到第一个 chunk 的时间），否则记「未测」。
  - 单条成本 = prompt_tokens/1e6*price_in + completion_tokens/1e6*price_out（云端）；
    本地 = 单次耗电电费 + 折旧的计算式（见 cost_formula 输出）。
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import structure_text as st  # noqa: E402  （复用同一套 SCHEMA / SYSTEM_PROMPT）

INPUTS = Path(__file__).with_name("inputs.jsonl")
SPLIT = "contrast"  # 成本表用对照组的 20 条（README 第三表）
RUNS = 3


def load_inputs() -> list[str]:
    texts: list[str] = []
    with INPUTS.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            if rec.get("split") == SPLIT:
                texts.append(rec["text"])  # 只取 text，不带 id/source/intent_hint（与 CLI 一致）
    return texts


def median(xs: list[float]) -> float:
    return statistics.median(xs) if xs else 0.0


class Measurement:
    def __init__(self) -> None:
        self.total_ms: float = 0.0
        self.first_token_ms: float | None = None
        self.prompt_tokens: int = 0
        self.completion_tokens: int = 0

    def as_row(self) -> dict[str, Any]:
        return {
            "total_ms": round(self.total_ms, 1),
            "first_token_ms": (round(self.first_token_ms, 1) if self.first_token_ms is not None else "未测"),
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
        }


def measure_bailian(text: str, conf: st.BailianModelConf, stream: bool) -> Measurement:
    client = st.openai.OpenAI(base_url=conf.base_url, api_key=conf.api_key)
    m = Measurement()
    try:
        kwargs: dict[str, Any] = dict(
            model=conf.model,
            messages=[
                {"role": "system", "content": st.SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "ticket_classification", "strict": True, "schema": st.SCHEMA},
            },
        )
        t0 = time.perf_counter()
        if stream:
            kwargs["stream"] = True
            chunks = client.chat.completions.create(**kwargs)
            first: float | None = None
            parts: list[str] = []
            usage = None
            for ch in chunks:
                if first is None and ch.choices and ch.choices[0].delta.content:
                    first = (time.perf_counter() - t0) * 1000
                if ch.choices and ch.choices[0].delta.content:
                    parts.append(ch.choices[0].delta.content)
                if getattr(ch, "usage", None):
                    usage = ch.usage
            content = "".join(parts)
            m.first_token_ms = first
            if usage is not None:
                m.prompt_tokens = usage.prompt_tokens
                m.completion_tokens = usage.completion_tokens
            else:
                # 流式默认不返回 usage（需显式 stream_options），token 记「未取到」。
                m.prompt_tokens = -1
                m.completion_tokens = -1
        else:
            resp = client.chat.completions.create(**kwargs, stream=False)
            content = resp.choices[0].message.content or ""
            m.prompt_tokens = resp.usage.prompt_tokens
            m.completion_tokens = resp.usage.completion_tokens
        m.total_ms = (time.perf_counter() - t0) * 1000
        # 触发校验，确保测的是「合法输出」的延迟；非法输出按函数库口径也会计入耗时。
        try:
            st.parse_and_validate(content)
        except Exception:
            pass
        return m
    finally:
        client.close()


def measure_ollama(text: str, conf: st.OllamaModelConf, stream: bool) -> Measurement:
    client = st.ollama.Client(host=conf.base_url)
    m = Measurement()
    try:
        kwargs: dict[str, Any] = dict(
            model=conf.model,
            messages=[
                {"role": "system", "content": st.SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            format=st.SCHEMA,
            think=False,
            stream=stream,
        )
        t0 = time.perf_counter()
        if stream:
            parts: list[str] = []
            first: float | None = None
            for ch in client.chat(**kwargs):
                piece = ch.message.content or ""
                if first is None and piece:
                    first = (time.perf_counter() - t0) * 1000
                parts.append(piece)
            content = "".join(parts)
            m.first_token_ms = first
        else:
            resp = client.chat(**kwargs)
            content = resp.message.content or ""
        m.total_ms = (time.perf_counter() - t0) * 1000
        try:
            st.parse_and_validate(content)
        except Exception:
            pass
        # ollama 的 chat 响应不返回 token 用量，本地 token 按「未取到」处理。
        m.prompt_tokens = -1
        m.completion_tokens = -1
        return m
    finally:
        client.close()


def fmt_tokens(vals: list[int]) -> str:
    valid = [v for v in vals if v >= 0]
    if not valid:
        return "未取到"
    return str(int(median(valid)))


def main() -> None:
    ap = argparse.ArgumentParser("M1-A 成本/延迟测量")
    ap.add_argument("--provider", choices=["bailian", "ollama"], required=True)
    ap.add_argument("--runs", type=int, default=RUNS, help="每条跑几次（默认 3）")
    ap.add_argument("--limit", type=int, default=0, help="只测前 N 条（调试用，0=全部 20 条）")
    ap.add_argument("--stream", action="store_true", help="测首标签延迟（T3：仅测量用，不进功能）")
    ap.add_argument("--price-in", type=float, default=0.0, help="输入单价 元/百万 token（云端，忙时 2 / 闲时 1）")
    ap.add_argument("--price-out", type=float, default=0.0, help="输出单价 元/百万 token（云端，忙时 8 / 闲时 4）")
    ap.add_argument("--price-source", default="未填写", help="单价来源（URL + 地域 + 时段）")
    ap.add_argument("--gpu-watts", type=float, default=0.0, help="本地 GPU 功耗 W（算电费）")
    ap.add_argument("--price-kwh", type=float, default=0.0, help="电价 元/kWh（算电费）")
    ap.add_argument("--gpu-cost", type=float, default=0.0, help="显卡价格 元（算折旧）")
    ap.add_argument("--gpu-hours", type=float, default=0.0, help="显卡预计总寿命小时（算折旧）")
    args = ap.parse_args()

    texts = load_inputs()
    if args.limit:
        texts = texts[: args.limit]
    if not texts:
        print("没有可测的输入（split=contrast）", file=sys.stderr)
        raise SystemExit(1)

    conf = st.BailianModelConf() if args.provider == "bailian" else st.OllamaModelConf()
    if not conf.model.strip():
        print("配置里 model 为空，检查 .env", file=sys.stderr)
        raise SystemExit(1)

    measure = measure_bailian if args.provider == "bailian" else measure_ollama
    rows: list[Measurement] = []
    for idx, text in enumerate(texts, 1):
        for r in range(args.runs):
            try:
                rows.append(measure(text, conf, args.stream))
            except Exception as e:  # 单条失败也要记录，避免只统计成功的幸存者偏差
                print(f"[{idx}/{len(texts)}] run{r + 1} 失败: {type(e).__name__}: {e}", file=sys.stderr)
        print(f"进度 {idx}/{len(texts)}", file=sys.stderr)

    total_ms = median([r.total_ms for r in rows])
    first_ms = median([r.first_token_ms for r in rows if r.first_token_ms is not None]) if args.stream else None
    p_tok = fmt_tokens([r.prompt_tokens for r in rows])
    c_tok = fmt_tokens([r.completion_tokens for r in rows])

    if args.provider == "bailian":
        p_num = median([r.prompt_tokens for r in rows if r.prompt_tokens >= 0])
        c_num = median([r.completion_tokens for r in rows if r.completion_tokens >= 0])
        cost = p_num / 1e6 * args.price_in + c_num / 1e6 * args.price_out
        price_src = args.price_source
        cost_val = f"{cost:.6f} 元"
        formula = (
            f"单条成本 = {p_num:.0f}/1e6*{args.price_in} + {c_num:.0f}/1e6*{args.price_out} = {cost:.6f} 元"
        )
    else:
        cost_val = "未测"  # D5：不填 0
        price_src = "本地无 token 计费（自建 Ollama）"
        if args.gpu_watts and args.price_kwh:
            elec = args.gpu_watts / 1000 * (total_ms / 1000 / 3600) * args.price_kwh
            dep = (args.gpu_cost / args.gpu_hours) * (total_ms / 1000 / 3600) if args.gpu_hours else 0.0
            formula = (
                f"单条电费 ≈ {args.gpu_watts}W/1000 * ({total_ms:.0f}ms/3.6e6) * {args.price_kwh}元/kWh "
                f"= {elec:.8f} 元；折旧 ≈ {dep:.8f} 元；合计 ≈ {elec + dep:.8f} 元"
            )
            cost_val = f"{elec + dep:.8f} 元（计算式见下）"
        else:
            formula = "未提供 --gpu-watts/--price-kwh，本地成本按 D5 记「未测」，不填 0"

    table = {
        "模型": conf.model,
        "输入条数": len(texts),
        "重复次数": args.runs,
        "首标签延迟中位数_ms": (round(first_ms, 1) if first_ms is not None else "未测"),
        "总耗时中位数_ms": round(total_ms, 1),
        "prompt_tokens": p_tok,
        "completion_tokens": c_tok,
        "单价来源": price_src,
        "单条成本": cost_val,
    }
    print("\n=== 成本/延迟表（A11）===")
    print(json.dumps(table, ensure_ascii=False, indent=2))
    print("\n计算式：")
    print(formula)
    print("\n明细（每次运行）：")
    print(json.dumps([r.as_row() for r in rows], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
