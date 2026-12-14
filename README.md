# ai-journey

AI 能力提升的统一仓库。后续所有学习资料、代码、笔记、文档都放这里，找东西先来这里。

## 目录结构

- `docs/` —— 路线文档、环境说明、边界约定、对比表、架构图、压测报告
- `scripts/` —— 环境自检、批量评测、数据清洗等可复用脚本
- `00-notes/` —— 周记、博客草稿、自录回答、市场关键词表
- `00-warmup/` —— 复健期（前 4 周）Java/Python 练习代码

阶段项目目录（平级，不互相嵌套）：

- `M0-hello-llm/` —— M0 验收脚本
- `M1-A-structured-output/` —— M1-A 结构化输出函数库与评测数据
- `M1-B-rag/` —— M1-B RAG 项目（含评测集）
- `M1-C-agent/` —— M1-C：手写 ReAct / LangGraph / MCP
- `M1-D-integration/` —— M1-D 整合项目
- `M1-E-local-deploy/` —— M1-E 本地部署认知
- `M2-A-evaluation/` —— M2-A 评估体系
- `M2-B-inference-deploy/` —— M2-B 推理与部署
- `M2-C-production-architecture/` —— M2-C：生产级架构（Spring AI / MCP 网关）
- `M3-label/` —— M3 标签
- `M4-market/` —— M4 市场兑换

命名规则：顶层项目目录只能是路线中已有的 M 或子里程碑，加 `00-*` 支撑目录。各 M 目录彼此平级；技术名词（Spring AI、MCP、Java）和 `eval/` 只能作为所属 M 目录的子内容，不单独占顶层。

## 交付物归位表

| 路线里的交付物 | 固定路径 |
| --- | --- |
| 每关可运行仓库 / README | 对应 `M*/` 目录根 |
| 评测集 + 结果表 | `M*/eval/` |
| 公开博客 | `00-notes/博客草稿/`（发布后把链接记在同目录索引里） |
| 每关周记 | `00-notes/周记/`（按关卡命名，不按自然周） |
| 自录 10 问 / 录音 | `00-notes/自录回答/` |
| commit 记录 | git log，不建目录 |
| G1《市场校准报告》 | `docs/G1-市场校准报告.md` |
| G2 / G3 决策记录 | `docs/G2-方向确认.md`、`docs/G3-兑换决策.md` |
| 选型对比表 / 架构图 / 压测报告 / 坑清单 | `docs/` |
| M2 成本表 / 云上压测结果 | `M2-B-inference-deploy/` |
| M3 开源 PR 记录 | `M3-label/` |
| 简历两版 / 面试记录 | `M4-market/` |

## 文档索引

- [`docs/AI解决方案架构师成长路线.md`](docs/AI解决方案架构师成长路线.md) —— 总路线：M0 开机 → 复健期 → M1 地基 → G1 → M2 工程化 → G2 → M3 标签 → G3 → M4 市场兑换
- [`docs/AI使用边界约定.md`](docs/AI使用边界约定.md) —— **开工前必读**：哪些请求可以交给 AI、哪些必须自己写、我怎么拦你
- [`docs/ollama-wsl-连接说明.md`](docs/ollama-wsl-连接说明.md) —— Ollama 在 Windows、工程在 WSL 时的连接配置与排错
- [`docs/百炼接入说明.md`](docs/百炼接入说明.md) —— 百炼工作空间端点、模型与免费额度、OpenAI 兼容调用
- [`docs/git提交规范速查.md`](docs/git提交规范速查.md) —— 提交类型清单、一次提交一件事、提交前 10 秒自查

## 环境与密钥

- 密钥统一放仓库根 `.env`（权限 600，已被 `.gitignore` 排除），模板见 `.env.example`
- 变量：`BAILIAN_API_KEY`、`BAILIAN_BASE_URL`、`BAILIAN_MODEL_DEFAULT`、`BAILIAN_MODEL_CODE`、`BAILIAN_MODEL_FAST`
- 自检：`python3 scripts/bailian_check.py`，一条命令确认密钥、端点、模型、额度

## 远端仓库

- 地址：`git@github.com:whelp/ai-journey.git`，主分支 `main`
- **走 SSH，不要用 https**：本机到 GitHub 的 443 直连不通，22 端口正常。clone 其他仓库也用 SSH 地址
- `.env` 已在 `.gitignore` 中，`git status` 里看不到它是正常的

## 约定

- 每关开工前先确认本关的红线（见 `docs/AI使用边界约定.md`），再动手。
- 后续 AI 学习相关内容统一放本仓库，不再散落在本地各处。
- 每个子项目要有自己的 README，且 3 条命令内能跑起来。
- 环境相关的坑（端口、路径、编码、代理）写进 `docs/`，不要只留在对话里。
- 密钥、账号、内网地址一律走 `.env`，不写进源码，不粘进文档。
