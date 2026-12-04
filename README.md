# ai-journey

AI 能力提升的统一仓库。后续所有学习资料、代码、笔记、文档都放这里，找东西先来这里。

## 目录结构

- `docs/` —— 路线文档、环境说明、边界约定、对比表、架构图、压测报告
- `scripts/` —— 环境自检、批量评测、数据清洗等可复用脚本
- `00-notes/` —— 周记、博客草稿、市场关键词表
- `00-warmup/` —— 复健期（前 4 周）Java/Python 练习代码
- `01-hello-llm/` —— M0 验收脚本
- `02-rag/` —— RAG 项目（含评测集）
- `03-agent/` —— Agent 项目
- `04-spring-ai/` —— Java 侧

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
