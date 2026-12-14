# M1-A-structured-output —— 模型调用与结构化输出

M1-A 交付三样东西：3 组 Prompt 对照实验 + 1 个「任意文本 → 固定结构」函数库 + 1 张成本/延迟表。

> 需求已冻结（2026-12-14）。细化条款见 `docs/需求/M1-A-结构化输出.md`，验收只按该文件第 6 节 A1–A12 判定；路线文档 `docs/AI解决方案架构师成长路线.md` §7.1 只保留能力目标。
> 本关验收「结构稳定、字段合法、失败可分类」，**不是**分类准确率（`category` 判得对不对另关）。

## 目录

```text
M1-A-structured-output/
├── README.md                 本文件
├── src/
│   └── structure_text.py     函数库：一个脚本干所有事
└── eval/                     评测数据（不进函数库包）
    ├── inputs.jsonl          固定输入集：120 条（对照 20 / 评测 100），逐条带 source
    ├── build_inputs.py       从真实公开数据源重生成 inputs.jsonl 的脚本
    └── （待补）对照实验记录表、100 条评测表、成本延迟表
```

一个脚本，不拆文件。文件内部按注释分区即可，分区是逻辑上的，不是物理上的：

| 分区 | 写什么 |
| -- | -- |
| 配置 | 从 `.env` / 环境变量读地址、模型名、密钥、单价（A10：不硬编码） |
| 错误 | 5 类失败的 Exception 定义 |
| Schema | 严格 JSON Schema + 业务校验 |
| 主接口 | `structure_text(...)`：重试与失败分类 |
| CLI（可选） | `if __name__ == "__main__":`，stdout 只出最终 JSON |

`src/` 与 `eval/` 物理隔离：函数库不读评测数据，评测数据不进产品包（A12）。

## 函数库接口（契约，不是实现）

```text
structure_text(text: str, *, model: str | None = None, max_attempts: int = 2) -> StructureResult
```

| 返回字段 | 说明 |
| -- | -- |
| `data.category` | 枚举 `账单` / `故障` / `咨询` / `其他` |
| `data.priority` | 1–5；`category=其他` 时固定取 5 |
| `raw` / `attempts` / `elapsed_ms` | 原始返回 / 实际调用次数 / 耗时 |

失败类型：`InvalidInput` / `UpstreamUnavailable` / `UpstreamTimeout` / `ParseFailed` / `ValidationFailed`。
上游网络/超时不重试；解析/schema/业务失败最多 1 次修复重试（总 attempts ≤ 2）。
业务校验兜底：本关背景里的失败样本 `priority=1000000000000000` 必须被拒并触发重试（A6）。

## 三块交付物（状态待填）

### 1. 三组 Prompt 对照实验

三种自变量：A=`system/user` 拆分 vs 合并；B=few-shot 0/2/5；C=`temperature` 0/0.3/0.8 + stop。
每条输入每组跑 3 次取中位数；一组只改一个变量。

| 编号 | 输入文本 | 变体 | 参数 | 输出片段 | 判定 | 一句话结论 |
| -- | -- | -- | -- | -- | -- | -- |
| 待填 | | | | | | |

### 2. 100 条评测表

用 `eval/inputs.jsonl` 中 `split=eval` 的 100 条，逐条记录。失败率 `(ParseFailed + ValidationFailed) / 100` 必须 < 2%（A8）。

| 编号 | 原始文本 | 解析成功 | schema 通过 | 业务校验通过 | 失败类型 | 重试次数 |
| -- | -- | -- | -- | -- | -- | -- |
| 待填 | | | | | | |

### 3. 成本 / 延迟表

本地 `qwen3:8b` 与云 API 各跑同一组 20 条 × 3 次；数字自己测，不抄文档。本地成本有计算式或写「未测」，不得填 0。

| 模型 | 输入条数 | 首标签延迟中位数 | 总耗时中位数 | prompt tokens | completion tokens | 单价来源 | 单条成本 |
| -- | -- | -- | -- | -- | -- | -- | -- |
| 待填 | | | | | | | |

## 怎么跑

> 待实现补全后填写：环境依赖、`.env` 配置、各脚本命令与产物路径。

依赖：仓库根 `.venv`（`ollama` SDK）、`.env`（`BAILIAN_*`）。地址/模型名/密钥/单价全部外置，不写进代码（A10）。
函数不向 stdout 打印；日志走 stderr；若做 CLI，stdout 只输出最终 JSON（T8）。

## 固定输入集

`eval/inputs.jsonl` 已提交：120 条，来源为 CCKS-2021 运营商问答 + MobileCS 公开真实通话，逐条可追溯到 `source`，无 AI 合成。含 13 条真实故障句（真实公开语料里故障稀缺，据实取用，不编句凑数）。
重生成：`python3 M1-A-structured-output/eval/build_inputs.py`。

## 验收索引

对照 `docs/需求/M1-A-结构化输出.md` §6：A1 输入集 / A2–A4 对照 / A5 schema / A6 业务兜底 / A7 重试可观测 / A8 失败率 / A9 错误可读 / A10 配置外置 / A11 成本延迟自测 / A12 边界清楚。

## 范围外

不做 Java 版、派单编排、追问话术、SLA/报表、RAG、多轮会话、前端、鉴权限流；云 API 的 `stream=True` 只用于测首标签延迟。
