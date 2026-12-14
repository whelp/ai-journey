#!/usr/bin/env python3
"""构建 M1-A 固定输入集：M1-A-structured-output/eval/inputs.jsonl。

两个真实数据源，全部可直接下载、逐条可追溯、无 AI 生成文本：
  1) CCKS-2021 运营商知识图谱推理问答 train.xlsx（真实用户问句）
     https://github.com/zoeChen119/Domain-Open-source-Datasets
     来源标注 CCKS-2021-OperatorQA:train.xlsx:row_N
  2) MobileCS 官方公开的 10 段真实客服通话 example.json（含真实故障话语）
     https://github.com/SereTOD/SereTOD2022/blob/main/data/example.json
     来源标注 MobileCS:example:d<对话号>:t<轮次>

本脚本只做绿区转格式：下载 -> 抽取字段 -> 脱敏 -> 去重 -> 分层抽样 -> 写 jsonl。
不产出 category/priority 标签（M1-A 验收的是结构稳定，不是分类准确率）。
故障类真实公开语料稀缺，故障分层用尽上述两源能抽到的真实故障句（约 13 条），
不足额的部分据实说明，不用模板合成凑数。

用法：python3 M1-A-structured-output/eval/build_inputs.py
"""

from __future__ import annotations

import base64
import io
import json
import random
import re
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

CCKS_REPO = "zoeChen119/Domain-Open-source-Datasets"
CCKS_DIR = "CCKS-2021-Operator-Knowledge-Graph-Reasoning-Q%26A"
CCKS_API = f"https://api.github.com/repos/{CCKS_REPO}/contents/{CCKS_DIR}/train.xlsx"
CCKS_TAG = "CCKS-2021-OperatorQA:train.xlsx"
MC_API = "https://api.github.com/repos/SereTOD/SereTOD2022/contents/data/example.json"

SEED = 20261214
OUT = Path(__file__).with_name("inputs.jsonl")
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}

CONTRAST_TOTAL = 20
EVAL_TOTAL = 100
# 故障是稀缺层：先按此配额取，取不满就把缺口补回其他充足分层，保证总数恒为 20/100
FAULT_CONTRAST = 3
FAULT_EVAL = 10
OTHERS = ("咨询查询", "开通办理", "取消退订", "账单资费")
OTHER_WEIGHT = {"咨询查询": 4, "开通办理": 3, "取消退订": 2, "账单资费": 1}


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "m1a-eval-builder"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        meta = json.load(resp)
    return base64.b64decode(meta["content"])


def cell_value(cell, shared):
    kind = cell.get("t")
    v = cell.find("m:v", NS)
    if kind == "s" and v is not None:
        return shared[int(v.text)]
    if kind == "inlineStr":
        inline = cell.find("m:is", NS)
        if inline is not None:
            return "".join(t.text or "" for t in inline.iter() if t.tag.endswith("}t"))
    return v.text if v is not None else ""


def read_ccks_rows(data: bytes) -> list[tuple[int, str]]:
    zf = zipfile.ZipFile(io.BytesIO(data))
    shared = []
    if "xl/sharedStrings.xml" in zf.namelist():
        root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
        for si in root.findall("m:si", NS):
            shared.append("".join(t.text or "" for t in si.iter() if t.tag.endswith("}t")))
    sheet = next(
        n for n in zf.namelist()
        if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")
    )
    root = ET.fromstring(zf.read(sheet))
    rows: list[tuple[int, str]] = []
    for excel_row, row in enumerate(root.findall(".//m:row", NS), start=1):
        cells = row.findall("m:c", NS)
        if cells:
            rows.append((excel_row, str(cell_value(cells[0], shared)).strip()))
    return rows


FAULT_RE = re.compile(r"上不去|上不了|锁了|锁定|信号|无法上网|断网|掉线|失效|坏了|不能用|不好使|出毛病|故障|连不上|没网|办不了|退不了|退订失败|无法办理")


def bucket(text: str) -> str | None:
    if FAULT_RE.search(text):
        return "故障"
    if re.search(r"取消|退订|关闭|停用|不要了|不需要|干掉|退掉", text):
        return "取消退订"
    if re.search(r"开通|办理|订购|订|办个|开个|怎么开", text):
        return "开通办理"
    if re.search(r"多少|价格|费用|多少钱|几元|收费|资费", text):
        return "账单资费"
    if re.search(r"咨询|介绍|是什么|怎么用|如何使用|何时|有什么|可否|能否|吗？|吗$", text):
        return "咨询查询"
    return None


def redact(text: str) -> str:
    text = re.sub(r"1[3-9]\d{9}", "<PHONE>", text)
    text = re.sub(r"\b\d{15,18}\b", "<ID>", text)
    return re.sub(r"YD\d+", "<ACCOUNT>", text)


def norm(text: str) -> str:
    return re.sub(r"[\s，。！？、,.!?;；：:（）()\"'《》\-_]", "", text)


def main() -> None:
    buckets: dict[str, list[tuple[str, str]]] = {k: [] for k in ("故障",) + OTHERS}
    seen: set[str] = set()
    n_redacted = 0

    def add(source: str, raw: str, forced_kind: str | None = None) -> None:
        nonlocal n_redacted
        if not (4 <= len(raw) <= 160):
            return
        kind = forced_kind or bucket(raw)
        if kind is None:
            return
        text = redact(raw)
        if text != raw:
            n_redacted += 1
        key = norm(text)
        if key in seen:
            return
        seen.add(key)
        buckets[kind].append((source, text))

    # 源 1：CCKS 真实用户问句
    for excel_row, raw in read_ccks_rows(fetch(CCKS_API))[1:]:
        add(f"{CCKS_TAG}:row_{excel_row}", raw)

    # 源 2：MobileCS 官方公开真实通话——只取用户侧(SPEAKER 2)话语
    mc = json.loads(fetch(MC_API))
    for di, item in enumerate(mc):
        turns = item if isinstance(item, list) else item.get("content", [item])
        for ti, turn in enumerate(turns):
            if isinstance(turn, dict) and "[SPEAKER 2]" in turn:
                utterance = turn.get("[SPEAKER 2]", "")
                intent = turn.get("用户意图", "")
                if isinstance(utterance, str):
                    is_fault = bool(FAULT_RE.search(utterance)) or "故障" in intent
                    add(f"MobileCS:example:d{di}:t{ti}", utterance,
                        forced_kind="故障" if is_fault else None)

    rng = random.Random(SEED)
    for items in buckets.values():
        rng.shuffle(items)

    def build_quota(total: int, fault_want: int) -> dict[str, int]:
        """故障先取（真实语料有多少取多少），缺口按权重摊到充足分层，总数恒为 total。"""
        fault_take = min(fault_want, len(buckets["故障"]))
        quota = {"故障": fault_take}
        remaining = total - fault_take
        weight_sum = sum(OTHER_WEIGHT[k] for k in OTHERS)
        # 按权重分配，再据各池容量收敛，保证既不超过池容量、又凑满 remaining
        raw = {k: remaining * OTHER_WEIGHT[k] / weight_sum for k in OTHERS}
        alloc = {k: min(int(raw[k]), len(buckets[k])) for k in OTHERS}
        leftover = remaining - sum(alloc.values())
        while leftover > 0:
            grown = False
            for k in sorted(OTHERS, key=lambda x: (raw[x] - alloc[x]), reverse=True):
                if alloc[k] < len(buckets[k]):
                    alloc[k] += 1
                    leftover -= 1
                    grown = True
                    if leftover == 0:
                        break
            if not grown:
                break  # 全部池抽干仍不足
        quota.update(alloc)
        return quota

    records: list[dict] = []
    shortfalls: list[str] = []
    for split, total, fault_want, prefix in (
        ("contrast", CONTRAST_TOTAL, FAULT_CONTRAST, "C"),
        ("eval", EVAL_TOTAL, FAULT_EVAL, "E"),
    ):
        quota = build_quota(total, fault_want)
        if sum(quota.values()) < total:
            shortfalls.append(f"{split} 目标 {total}，全部真实池仅 {sum(quota.values())}")
        picked: list[dict] = []
        for kind, need in quota.items():
            pool = buckets[kind]
            for source, text in pool[:need]:
                picked.append({
                    "id": f"{prefix}{len(picked) + 1:03d}",
                    "split": split,
                    "text": text,
                    "source": source,
                    "intent_hint": kind,
                })
            del pool[:need]
        records.extend(picked)

    with OUT.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print(f"写入 {OUT} 共 {len(records)} 条（contrast "
          f"{sum(1 for r in records if r['split']=='contrast')} / eval "
          f"{sum(1 for r in records if r['split']=='eval')}）")
    print("去重后候选池 " + ", ".join(f"{k}={len(v)}" for k, v in buckets.items()))
    print("脱敏命中", n_redacted, "条")
    if shortfalls:
        print("注意：以下分层真实语料不足，据实取用（未用合成凑数）：")
        for s in shortfalls:
            print("  -", s)
    print("\n故障样例：")
    for rec in records:
        if rec["intent_hint"] == "故障":
            print(f"  {rec['id']} {rec['text']}  <- {rec['source']}")


if __name__ == "__main__":
    main()
