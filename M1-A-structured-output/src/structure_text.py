"""M1-A 函数库：一个脚本干所有事。

按 README 里的分区顺序往下写即可。本文件只有签名和 TODO，不含实现——
核心逻辑是 M1-A 的验收对象，由你自己写。

接口契约（冻结，不要改签名）：
    structure_text(text: str, *, model: str | None = None,
                   max_attempts: int = 2) -> StructureResult
"""

# ── 1. 配置 ─────────────────────────────────────────────────────────
# TODO: 从 .env / 环境变量读 OLLAMA 地址、模型名、BAILIAN_* 密钥、单价。
#       不要硬编码 IP / 模型名 / 密钥 / 单价（A10）。
#       本地模型固定 qwen3:8b；模型名不写死在逻辑里，走配置。

# ── 2. 错误 ─────────────────────────────────────────────────────────
# TODO: 定义 5 个失败类型（继承 Exception 即可）：
#   InvalidInput / UpstreamUnavailable / UpstreamTimeout /
#   ParseFailed / ValidationFailed
# 触发条件见 docs/需求/M1-A-结构化输出.md §5 错误对应表。

# ── 3. Schema 与业务校验 ─────────────────────────────────────────────
# TODO: SCHEMA 必须含 enum / minimum / maximum / additionalProperties:false / required（A5）
#       category: 账单 / 故障 / 咨询 / 其他
#       priority: enum[1,2,3,4,5]，category=其他 时固定 5
# TODO: parse 后业务校验：category 在枚举内、priority 1–5、多余字段拒绝（A6）
#       背景里的失败样本 priority=1000000000000000 必须被这里挡住。

# ── 4. 主接口 ───────────────────────────────────────────────────────
class StructureResult:
    """TODO: data / raw / attempts / elapsed_ms 四个字段。"""
    pass


def structure_text(
    text: str,
    *,
    model: str | None = None,
    max_attempts: int = 2,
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
    raise NotImplementedError("M1-A 核心实现，由你自己写")


# ── 5. CLI（可选） ──────────────────────────────────────────────────
# 若做命令行入口：读 stdin 文本，stdout 只输出最终 JSON，日志全部走 stderr。
# if __name__ == "__main__":
#     ...
