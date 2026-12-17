# M1-A 成本 / 延迟表（A11）

> 数据来源：2026-12-17 用 `eval/measure.py` 真实调用测得（非文档抄录、非 AI 推理）。
> 测量口径：`split=contrast` 输入集 **前 3 条 × 1 次快速抽测**。
> 注意：A11 正式验收要求 **20 条 × 3 次取中位数**。本表数字真实但样本不足，
> 正式提交前需按文末命令补跑全量后替换。

## 主表

| 模型 | 输入条数 | 首标签延迟中位数 | 总耗时中位数 | prompt tokens | completion tokens | 单价来源 | 单条成本 |
|---|---|---|---|---|---|---|---|
| 本地 qwen3:8b | 3 | 未测（需 `--stream`）| 1383.9 ms | 未取到（Ollama 不返回 usage）| 未取到 | 本地无 token 计费（自建 Ollama）| 0.00033445 元（电费+折旧计算式，见下）|
| 云端 deepseek-v4.1-flash-1017 | 3 | 未测（需 `--stream`）| 3123.8 ms | 65 | 361 | 阿里云开发者社区 article/1795595，华北2北京，忙时，按量付费 | 0.003018 元 |

## 说明

- **首标签延迟**：两次测量均用非流式（`stream=False`），未测首标签延迟。T3 规定 `stream=True` 只用于测量，需单独加 `--stream` 补测；流式模式下云端默认不返回 usage，token 列会记"未取到"。
- **本地 token**：Ollama 的 `chat` 响应不返回 token 用量，故记"未取到"，不估、不编。
- **本地成本**：按 D5 不填 0，给出计算式（见下）。
- **云端成本**：忙时单价，输入 2 元/百万 token、输出 8 元/百万 token；系统按响应结束时刻所属时段计价，闲时（22:00–次日08:00）为输入 1、输出 4。

## 计算式

**云端单条成本（忙时）**
```
单条成本 = prompt_tokens/1e6 × 2 + completion_tokens/1e6 × 8
         = 65/1e6 × 2 + 361/1e6 × 8
         = 0.000130 + 0.002888
         = 0.003018 元
```

**本地单条成本（电费 + 折旧）**
```
单次电费 ≈ GPU功耗/1000 × (耗时ms/3.6e6) × 电价
         = 450/1000 × (1383.9/3.6e6) × 0.6
         = 0.00010380 元
单次折旧 ≈ (显卡价格/寿命小时) × 耗时小时
         = (12000/20000) × (1383.9/3.6e6)
         = 0.00023066 元
合计 ≈ 0.00033445 元
```
参数按测量时的假设值（450W、0.6元/kWh、12000元、20000h）；如有真实机器参数，重跑时替换。

## 明细（每次运行）

**云端 deepseek-v4.1-flash-1017**

| 序号 | 总耗时 ms | prompt tokens | completion tokens |
|---|---|---|---|
| 1 | 3002.6 | 66 | 361 |
| 2 | 4587.1 | 62 | 567 |
| 3 | 3123.8 | 65 | 352 |

**本地 qwen3:8b**

| 序号 | 总耗时 ms | prompt tokens | completion tokens |
|---|---|---|---|
| 1 | 8835.1 | 未取到 | 未取到 |
| 2 | 1383.9 | 未取到 | 未取到 |
| 3 | 1315.8 | 未取到 | 未取到 |

注：本地第一条 8835.1 ms 明显是冷启动（模型加载），后两条 1.3s 左右才是稳态；全量测量建议先 warmup 再计时。

## 补跑全量（正式验收前）

```bash
cd /home/zhuyuan/whelp/ai-journey

# 云端（忙时），20 条 × 3 次
uv run M1-A-structured-output/eval/measure.py --provider bailian --runs 3 \
  --price-in 2 --price-out 8 \
  --price-source "阿里云开发者社区 article/1795595 华北2北京 忙时 按量付费"

# 本地，20 条 × 3 次
uv run M1-A-structured-output/eval/measure.py --provider ollama --runs 3 \
  --gpu-watts 450 --price-kwh 0.6 --gpu-cost 12000 --gpu-hours 20000

# 首标签延迟（可选，另跑；注意流式下 token 记"未取到"）
uv run M1-A-structured-output/eval/measure.py --provider bailian --runs 3 --stream \
  --price-in 2 --price-out 8 --price-source "同上"
```
