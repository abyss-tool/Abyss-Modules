#!/usr/bin/env python3
"""capability_table.py —— 宿主能力表的提取与比对（schema/capabilities.json ↔ Abyss-Tools）。

宿主（Abyss-Tools `core/anur/.../AnurCapability.kt`）是能力标签的唯一事实源；
本仓的 `schema/capabilities.json` 是它的镜像（注册表据此推导每条条目的 risk，
并拒绝宿主不认识的标签）。两处漂移的后果是「注册表说 L0、宿主判 L1」或
「注册表列出一个装不上的模块」—— 所以 CI 用本脚本把宿主源码按锁定提交
拉回来，逐标签比对风险等级，漂移即红。

提取规则（与 AnurCapability.kt 的四个构造辅助一一对应）：
  host("tag", "summary", ...)          → L0（宿主内实现）
  read("tag", "summary", "cmd", ...)   → L0（只读命令）
  settingsWrite("tag", "summary", ns)  → L1（写系统设置，自动回滚）
  AnurCapabilitySpec(tag = "..", risk = AnurRisk.LX, summary = "..") → 原样
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import registry_common as rc  # noqa: E402

HOST_RE = re.compile(r'\bhost\(\s*"([^"]+)",\s*"([^"]+)"', re.S)
READ_RE = re.compile(r'\bread\(\s*"([^"]+)",\s*"([^"]+)"', re.S)
WRITE_RE = re.compile(r'\bsettingsWrite\(\s*"([^"]+)",\s*"([^"]+)"', re.S)
SPEC_RE = re.compile(r'tag\s*=\s*"([^"]+)",\s*risk\s*=\s*AnurRisk\.(L[0-3]),\s*summary\s*=\s*"([^"]+)"')
EXPECTED_TAGS = 24


def extract(kotlin_source: str) -> dict:
    table = {}
    for pattern, risk in ((HOST_RE, "L0"), (READ_RE, "L0"), (WRITE_RE, "L1")):
        for tag, summary in pattern.findall(kotlin_source):
            table[tag] = {"risk": risk, "summary": summary}
    for tag, risk, summary in SPEC_RE.findall(kotlin_source):
        table[tag] = {"risk": risk, "summary": summary}
    return dict(sorted(table.items()))


def fetch_host_source(repo: str, ref: str, path: str, token: str | None) -> str:
    """经 GitHub contents API 读取锁定提交下的文件（API 比 raw 直连更稳）。"""
    import base64
    import urllib.request

    url = f"https://api.github.com/repos/{repo}/contents/{path}?ref={ref}"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "abyss-modules-ci"}
    if token:
        headers["Authorization"] = "Bearer " + token
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=40) as r:
        body = json.load(r)
    return base64.b64decode(body["content"]).decode("utf-8")


def compare(local: dict, host: dict) -> list[str]:
    errors = []
    for tag in sorted(set(local) | set(host)):
        if tag not in host:
            errors.append(f"schema/capabilities.json 多出宿主没有的标签：{tag}")
        elif tag not in local:
            errors.append(f"schema/capabilities.json 缺少宿主标签：{tag}")
        elif local[tag]["risk"] != host[tag]["risk"]:
            errors.append(f"能力「{tag}」风险等级漂移：注册表 {local[tag]['risk']} vs 宿主 {host[tag]['risk']}")
    return errors


def main_with(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="能力表提取 / 比对")
    ap.add_argument("--from-kotlin", help="从 AnurCapability.kt 源码生成 schema/capabilities.json")
    ap.add_argument("--cross-check", action="store_true", help="按 official/sources.lock.json 拉取宿主源码比对")
    ap.add_argument("--token", default=None, help="GitHub token（可选，提高 API 限额）")
    args = ap.parse_args(argv)

    if args.from_kotlin:
        table = extract(Path(args.from_kotlin).read_text(encoding="utf-8"))
        if len(table) != EXPECTED_TAGS:
            print(f"::error::提取到 {len(table)} 个标签，预期 {EXPECTED_TAGS} —— 提取规则与宿主源码形态漂移")
            return 1
        rc.CAPABILITIES_PATH.write_text(
            json.dumps({"schema": "anur-capabilities-v1", "count": len(table), "capabilities": table},
                       ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[caps] ✓ 已写出 {len(table)} 个标签 → {rc.CAPABILITIES_PATH.name}")
        return 0

    local_table = rc.load_capabilities()
    lock, _ = rc.load_json(rc.LOCK_PATH)
    try:
        source = fetch_host_source(lock["repo"], lock["ref"], lock["hostCapabilityPath"], args.token)
    except Exception as e:  # noqa: BLE001 - 网络失败一律视为校验失败（fail-closed）
        print(f"::error::拉取宿主能力表失败：{e}")
        return 2
    host_table = extract(source)
    errors = compare(local_table, host_table)
    if len(host_table) != EXPECTED_TAGS:
        errors.append(f"宿主能力表提取到 {len(host_table)} 个标签，预期 {EXPECTED_TAGS}")
    for line in errors:
        print("::error::" + line)
    if errors:
        return 1
    print(f"[caps] ✓ 能力表与宿主 {lock['ref'][:12]} 一致（{len(host_table)} 个标签）")
    return 0


if __name__ == "__main__":
    sys.exit(main_with())
