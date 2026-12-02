# 01-hello-llm —— M0 环境验收

M0 阶段只验证"环境能不能用"，不练写码。三条链路跑通即可进复健期。

## 怎么跑

```bash
cd ~/whelp/ai-journey
./.venv/bin/python 01-hello-llm/check_env.py
```

依赖：仓库根的 `.venv`（已装 `ollama` SDK）、`.env`（百炼密钥）。

脚本自动做三件事：

1. 本地 Ollama 基础对话（`qwen3:8b`）
2. 结构化输出 × 10 条工单文本，校验 JSON 与字段
3. 百炼 `qwen4-max` 云 API 调用

OLLAMA 地址不需要手填，脚本自己从 `/proc/net/route` 取 WSL2 网关；也可以用 `OLLAMA_HOST` 环境变量覆盖。

## 首次运行结果（2026-12-02）

| 项 | 结果 | 数据 |
| --- | --- | --- |
| 本地模型回话 | PASS | 9.5s，正常输出 |
| 结构化 10 次 | PASS | 10/10，平均 1.6s/条 |
| 云 API | PASS | 1.2s，prompt 27 / completion 23 |

## 顺带暴露的一个真问题

结构化输出里有两条 `priority` 返回了 `1000000000000000`。JSON 合法、类型是 integer、schema 校验也过，但业务上完全离谱。

原因：schema 只写了 `{"type": "integer"}`，没有 `minimum` / `maximum`。模型就会在合法范围内随便填。

这是 M1-A 结构化输出的核心教训——**约束写不严，校验通过也没用**。到那时要给 `priority` 加 `minimum: 1, maximum: 5`，或者直接改成 `enum`，再加一层业务校验兜底。

## 和后续阶段的关系

- 这里的 10 条是连通性验证，不是工单分类器
- 复健期 W3 的 `classify.py` 要自己写：10 条不同文本、解析率、异常处理、schema 更严，验收标准也更高
- 两者不要混为一谈
