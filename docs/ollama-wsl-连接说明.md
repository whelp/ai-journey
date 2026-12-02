# Ollama 跨 Windows / WSL 连接说明

适用场景：Ollama 装在 Windows 上（本机 Intel Arc GPU），代码和工程跑在 WSL2 Ubuntu 里，需要从 WSL 调 Windows 的模型服务。

结论一句话：**WSL 里不能用 `127.0.0.1:11434`，要用 WSL2 的默认网关地址。**

---

## 一、为什么 127.0.0.1 不通

WSL2 是独立虚拟机，有自己的网络命名空间。WSL 的 `127.0.0.1` 指向 WSL 自己，不是 Windows。Windows 上的 Ollama 即使监听 `0.0.0.0`，从 WSL 的视角也只是"另一台机器上的服务"，必须走网关 IP。

WSL2 的默认网关就是 Windows 主机在虚拟网络里的地址，用这条命令取：

```bash
ip route show default | awk '{print $3}'
```

**这个地址在 WSL 重启后会变**（NAT 模式重新分配），所以不要写死在代码或配置文件里，每次开 shell 动态取一次。

---

## 二、Windows 侧准备

### 1. 确认监听地址是 0.0.0.0

Ollama 默认只监听 `127.0.0.1`，那样 WSL 无论怎么连都连不上。要放开：

```powershell
# 查看当前设置
[Environment]::GetEnvironmentVariable('OLLAMA_HOST','User')
```

如果不是 `0.0.0.0`，设置后**重启 Ollama**（托盘图标退出再启动，或结束进程后重开），新进程才会读到：

```powershell
[Environment]::SetEnvironmentVariable('OLLAMA_HOST','0.0.0.0','User')
```

### 2. 验证监听

```powershell
Get-NetTCPConnection -LocalPort 11434 -State Listen |
  Select-Object LocalAddress, LocalPort, OwningProcess
```

看到 `0.0.0.0` 或 `::` 即为正常（`::` 是 IPv6 通配，双栈下 IPv4 也能进）。

### 3. 模型存放位置

模型目录建议放在数据盘，避免 C 盘被占满。当前配置为 `D:\ollama\models`，对应环境变量：

```powershell
[Environment]::GetEnvironmentVariable('OLLAMA_MODELS','User')
```

> 注意：改路径之前下载的模型会残留在 `C:\Users\<用户名>\.ollama\models`，不再被使用，属于可清理的历史数据。清理前先确认新路径下的模型能正常加载。

---

## 三、WSL 侧配置

在 `~/.bashrc` 末尾追加（只在不被外部覆盖时生效）：

```bash
# --- Ollama on Windows, reachable from WSL2 ---
if [ -z "$OLLAMA_HOST" ]; then
    _win_gw=$(ip route show default 2>/dev/null | awk '{print $3}' | head -n1)
    if [ -n "$_win_gw" ]; then
        export OLLAMA_HOST="$_win_gw:11434"
        export OLLAMA_BASE_URL="http://$_win_gw:11434"
        export OPENAI_BASE_URL="http://$_win_gw:11434/v1"
    fi
    unset _win_gw
fi
# --- end Ollama ---
```

三个变量的用途：

| 变量 | 用途 |
| --- | --- |
| `OLLAMA_HOST` | `host:port`，给 SDK / 脚本拼接地址用 |
| `OLLAMA_BASE_URL` | 带 scheme，给 LangChain、LlamaIndex 用 |
| `OPENAI_BASE_URL` | OpenAI 兼容端点，给 openai SDK、Spring AI 用 |

生效并验证：

```bash
source ~/.bashrc
echo $OLLAMA_HOST
curl -s "http://$OLLAMA_HOST/api/tags" | head -c 200
```

---

## 四、调用方式

服务有两个入口，按场景选：

- `/api/*` —— Ollama 原生接口，`/api/chat`、`/api/generate`、`/api/tags`
- `/v1/*` —— OpenAI 兼容接口，`/v1/chat/completions`、`/v1/models`、`/v1/embeddings`

**几乎所有框架都走 `/v1`**，原生接口主要用于调试和拉模型列表。

### 1. curl —— 原生接口

```bash
curl "http://$OLLAMA_HOST/api/chat" -d '{
  "model": "qwen3:8b",
  "messages": [{"role": "user", "content": "用一句话说明什么是 RAG"}],
  "stream": false
}'
```

### 2. curl —— OpenAI 兼容接口

```bash
curl "http://$OLLAMA_HOST/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen3:8b",
    "messages": [{"role": "user", "content": "你好"}],
    "max_tokens": 200
  }'
```

### 3. Python（openai SDK）

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url=f"http://{os.environ['OLLAMA_HOST']}/v1",
    api_key="ollama",          # 本地服务不校验，但 SDK 要求非空
)
resp = client.chat.completions.create(
    model="qwen3:8b",
    messages=[{"role": "user", "content": "你好"}],
    max_tokens=200,
)
print(resp.choices[0].message.content)
```

### 4. Java / Spring AI

```yaml
spring:
  ai:
    openai:
      base-url: ${OLLAMA_BASE_URL}
      api-key: ollama
      chat:
        options:
          model: qwen3:8b
          temperature: 0.7
```

注意 Spring 的 `base-url` 填**不带 `/v1`** 的根地址（框架会自动拼 `/v1/chat/completions`），这和 Python SDK 相反。配错的表现是 404。

### 5. LangChain

```python
from langchain_openai import ChatOpenAI
llm = ChatOpenAI(
    model="qwen3:8b",
    base_url=os.environ["OPENAI_BASE_URL"],   # 这个要带 /v1
    api_key="ollama",
)
```

---

## 五、容易踩的坑

### 1. qwen3 默认开思考模式，`max_tokens` 给小了会返回空

这是最容易误判成"连接坏了"的问题。qwen3 系列默认 thinking，token 预算先被 reasoning 消耗，`content` 字段返回空字符串，`finish_reason` 为 `length`。

三种处理方式，任选其一：

- 把 `max_tokens` 提到 200 以上
- 消息里加 `/no_think`
- 请求体加 `"think": false`（Ollama 原生接口支持）

写评测脚本时建议显式关掉思考，否则测出来的延迟和输出长度都不稳定。

### 2. `127.0.0.1` 与网关地址混用

WSL 里 `127.0.0.1` 一定失败，`HTTP 000` 就是连接层的错。看到 `000` 先怀疑地址，不要怀疑模型。

### 3. 网关地址变了

WSL 重启、`wsl --shutdown`、切换网络后都可能变。所以配置要动态取值，不要在代码里硬编码 `172.17.x.x`。

### 4. 不要在 WSL 里再装一个 ollama

`sudo snap install ollama` 或在 WSL 里跑官方安装脚本，会起第二个服务抢 11434 端口，还会占一份磁盘。WSL 只做客户端，模型和推理都在 Windows 那侧。

### 5. 上下文长度

Windows 客户端设置里当前是 4k。做长文档摘要、RAG 拼上下文时 4k 很容易爆，需要在调用时显式传 `num_ctx`（原生接口）或调高设置里的 context length。注意调高会吃显存，8GB 显存下 8b 模型建议不超过 8k。

### 6. 防火墙

如果监听已经是 `0.0.0.0` 但 WSL 仍连不通，检查 Windows Defender 防火墙是否拦截了来自 WSL 虚拟网卡的入站连接。正常安装的 Ollama 通常已放行，重装或换网络环境后才需要处理。

---

## 六、故障排查顺序

按顺序走，不要跳步：

1. **Windows 上服务在不在** —— `Get-NetTCPConnection -LocalPort 11434 -State Listen`，无输出说明 Ollama 没启动
2. **监听地址对不对** —— `LocalAddress` 应为 `0.0.0.0` 或 `::`；是 `127.0.0.1` 就去设 `OLLAMA_HOST` 并重启服务
3. **Windows 本机能调通吗** —— `curl http://127.0.0.1:11434/api/tags`，本机都不通就别看 WSL
4. **网关地址是多少** —— `ip route show default`，WSL 里对比 `echo $OLLAMA_HOST` 的 IP 段是否一致
5. **WSL 到网关通不通** —— `curl -v http://<网关IP>:11434/api/tags`，卡在连接阶段就是网络/防火墙，返回 404 之类才是路径问题
6. **模型在不在** —— `curl http://<网关IP>:11434/api/tags` 看模型名，调用的 `model` 字段必须与列表里的名字完全一致（`qwen3:8b` 和 `qwen3-14b:latest` 是两种写法）

---

## 七、本机实测记录

2026-12-02，在当前机器上验证通过：

| 项目 | 值 |
| --- | --- |
| 宿主 | Windows 11，Intel Core Ultra 5 338H，31.5GB 内存 |
| 加速 | Intel Arc B370，8GB 专用显存，无 CUDA，Ollama 走 Vulkan 后端 |
| WSL | Ubuntu-26.04，WSL2，NAT 模式 |
| Windows 网关（WSL 视角） | `172.17.144.1` |
| 监听 | `:: :11434`（`OLLAMA_HOST=0.0.0.0`） |
| 可用模型 | `qwen3:8b`（约 5.2GB）、`qwen3-14b:latest`（约 9GB） |
| 连通性 | `/v1/models` 返回 200，模型列表正常 |
| 推理实测 | `qwen3:8b` 单轮对话 11.3 秒返回 |

之前测得的速度参考：8b 约 15 tok/s，14b 约 9.7 tok/s。这两个数字决定了本地能做什么：开发联调、单轮问答、小批量评测可以；并发压测、长上下文、批量评测必须上云（CUDA 环境）。

---

## 八、一句话总结

Windows 侧 `OLLAMA_HOST=0.0.0.0` 并重启 → WSL 侧 `~/.bashrc` 动态取网关 IP → 代码里读 `OPENAI_BASE_URL` → 调用时注意 qwen3 的思考模式和 `max_tokens`。四步走完，本地模型就是可用的。
