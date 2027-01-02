#!/usr/bin/env python3
"""build_docs.py —— 宿主 API 文档里的能力表生成器（docs/HOST_API.md）。

`docs/HOST_API.md` 的能力表块由本脚本从 `schema/capabilities.json` 生成（标记块之间），
与宿主源码核对过的能力表是唯一事实源：表变了文档没跟上即红（Registry CI --check）。

用法：
  python3 tools/build_docs.py           # 写入能力表块
  python3 tools/build_docs.py --check   # 只比对；漂移退出码 1
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import registry_common as rc  # noqa: E402

DOC = rc.ROOT / "docs" / "HOST_API.md"
START = "<!-- anur-docs:capabilities-start -->"
END = "<!-- anur-docs:capabilities-end -->"
RISK_NOTE = {"L0": "只读 / 只影响本应用界面", "L1": "写系统状态 · 自动回滚", "L2": "敏感 · 每次确认", "L3": "禁用"}


def table() -> str:
    caps = rc.load_capabilities()
    by_risk: dict[str, list[str]] = {"L0": [], "L1": [], "L2": [], "L3": []}
    for tag in sorted(caps):
        by_risk.setdefault(caps[tag]["risk"], []).append(tag)
    lines = ["| 能力标签 | 风险 | 说明 |", "| --- | --- | --- |"]
    for risk in ("L0", "L1", "L2", "L3"):
        for tag in by_risk.get(risk, []):
            lines.append(f"| `{tag}` | {risk} | {caps[tag]['summary']} |")
    lines.append("")
    lines.append("共 " + "、".join(f"{r} × {len(by_risk.get(r, []))}" for r in ("L0", "L1", "L2") if by_risk.get(r)) + "。")
    return "\n".join(lines)


def render(doc: str) -> str:
    start = doc.index(START) + len(START)
    end = doc.index(END)
    return doc[:start] + "\n<!-- 由 tools/build_docs.py 生成，勿手改 -->\n" + table() + "\n\n" + doc[end:]


def main() -> int:
    doc = DOC.read_text(encoding="utf-8")
    if START not in doc or END not in doc:
        print(f"::error::{DOC.name} 缺少标记块 {START} / {END}")
        return 1
    updated = render(doc)
    if "--check" in sys.argv:
        if updated != doc:
            print("::error::docs/HOST_API.md 的能力表与 schema/capabilities.json 不一致（运行 python3 tools/build_docs.py 后提交）")
            return 1
        print("[docs] ✓ HOST_API.md 能力表与 schema/capabilities.json 一致")
        return 0
    DOC.write_text(updated, encoding="utf-8")
    print("[docs] ✓ 已更新 docs/HOST_API.md 能力表")
    return 0


if __name__ == "__main__":
    sys.exit(main())
