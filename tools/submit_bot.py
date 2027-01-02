#!/usr/bin/env python3
"""submit_bot.py —— Issue 投稿机器人：解析 GitHub Issue 表单 → 构造条目 → 全量校验 → 写出 entries/<id>.json。

作者不需要任何令牌：在仓库里按「投稿模块」表单开一个 Issue，submit-bot 工作流把 Issue 正文交给本脚本。
  1. 解析：GitHub 表单在正文里渲染成「### <标签>\\n\\n<值>」小节，复选框渲染成「- [X] 选项」；
  2. 构造条目（official / builtin 恒 false —— 官方条目只能由维护者在本仓发布）；
  3. 校验：条目规则（registry_common.validate_entry）+ 已登记 id 的版本 / 作者公钥连续性 +
     下载 Release 资产做 P1–P4（整包哈希 / 字节数 / ANUR-1 / 清单 ↔ 条目）；
  4. 通过：写出条目文件，stdout 最后一行是 JSON 摘要（供工作流写 PR 正文）。
失败：人话错误逐行列出，退出码 1（工作流把输出评论回 Issue）。

用法：
  python3 tools/submit_bot.py --issue-json issue.json [--out-dir entries] [--token T] [--today YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import registry_common as rc  # noqa: E402
import verify_package  # noqa: E402

# 表单标签 → 条目字段（与 .github/ISSUE_TEMPLATE/module-submit.yml 一一对应；tests 钉死零漂移）
LABELS = {
    "模块 id": "id",
    "模块名称": "name",
    "版本": "version",
    "类型": "kind",
    "分类": "category",
    "一句话简介": "summary",
    "详细说明": "description",
    "作者名": "author-name",
    "作者公钥": "author-key",
    "能力声明": "capabilities",
    "最低宿主版本": "minApp",
    "源码地址": "source",
    "主页": "homepage",
    ".anur 下载地址": "download",
    "整包 SHA-256": "sha256",
    "字节数": "sizeBytes",
    "投稿前确认": "confirm",
}
CONFIRM_REQUIRED = 3
HEADER_RE = re.compile(r"^### (.+?)\s*$")
CHECKED_RE = re.compile(r"^\s*-\s*\[[xX]\]\s*(.*?)\s*$")
UNCHECKED_RE = re.compile(r"^\s*-\s*\[\s?\]\s*(.*?)\s*$")


def parse_form(body: str) -> dict[str, object]:
    """把 Issue 表单正文解析成 {字段: 值}。复选框小节返回选中项列表（未选中的不在内）。"""
    fields: dict[str, object] = {}
    current: str | None = None
    lines: list[str] = []

    def flush() -> None:
        if current is None:
            return
        key = LABELS.get(current)
        if key is None:
            return
        checked = [m.group(1) for line in lines if (m := CHECKED_RE.match(line))]
        has_checkbox = any(CHECKED_RE.match(line) or UNCHECKED_RE.match(line) for line in lines)
        if has_checkbox:
            fields[key] = checked
        else:
            fields[key] = "\n".join(line.strip() for line in lines if line.strip())

    for raw in body.splitlines():
        header = HEADER_RE.match(raw)
        if header:
            flush()
            current, lines = header.group(1), []
        elif current is not None:
            lines.append(raw)
    flush()
    return fields


NO_RESPONSE = "_No response_"  # GitHub 表单里未填的可选项在 Issue 正文中的占位


def _text(value: object) -> str:
    """字段原文：去掉首尾空白；GitHub 对未填可选项写的占位 `_No response_` 视为空。"""
    text = str(value or "").strip()
    return "" if text == NO_RESPONSE else text


def build_entry(fields: dict[str, object], today: str) -> tuple[dict | None, list[str]]:
    """由表单字段构造条目；缺字段 / 形态不对在这里就拦下（返回错误列表）。"""
    errors: list[str] = []
    missing = [label for label, key in LABELS.items() if key not in ("description", "homepage") and key not in fields]
    if missing:
        return None, ["表单缺少小节：" + "、".join(missing)]
    confirmed = fields.get("confirm") or []
    if len(confirmed) < CONFIRM_REQUIRED:
        return None, [f"「投稿前确认」的 {CONFIRM_REQUIRED} 项都要勾选（当前 {len(confirmed)} 项）"]
    caps = fields.get("capabilities") or []
    if not caps:
        return None, ["「能力声明」至少勾选一项（脚本用到的每一项能力都要勾）"]
    try:
        size = int(_text(fields.get("sizeBytes")))
    except ValueError:
        return None, ["「字节数」必须是整数"]
    entry: dict = {
        "id": _text(fields["id"]),
        "name": _text(fields["name"]),
        "version": _text(fields["version"]),
        "kind": _text(fields["kind"]),
        "category": _text(fields["category"]),
        "summary": _text(fields["summary"]),
        "author": {"name": _text(fields["author-name"]), "key": _text(fields["author-key"])},
        "capabilities": list(caps),
        "minApp": _text(fields["minApp"]),
        "official": False,
        "builtin": False,
        "source": _text(fields["source"]),
        "download": {
            "url": _text(fields["download"]),
            "sha256": _text(fields["sha256"]).lower(),
            "sizeBytes": size,
        },
        "publishedAt": today,
    }
    description = _text(fields.get("description"))
    if description:
        entry["description"] = description
    homepage = _text(fields.get("homepage"))
    if homepage:
        entry["homepage"] = homepage
    return entry, errors


def continuity_errors(entry: dict, entries_dir: Path) -> list[str]:
    """已登记的 id：只允许同一作者公钥发更高版本（密钥连续性 + 不替用户降级）。"""
    path = entries_dir / f"{entry['id']}.json"
    if not path.is_file():
        return []
    existing = json.loads(path.read_text(encoding="utf-8"))
    if existing.get("author", {}).get("key") != entry["author"]["key"]:
        return [f"「{entry['id']}」已登记，且作者公钥不同 —— 同一 id 不允许更换签名公钥"]
    if not version_greater(entry["version"], existing.get("version", "")):
        return [f"「{entry['id']}」已登记 {existing.get('version')}，投稿版本 {entry['version']} 不比它新"]
    return []


def version_greater(candidate: str, current: str) -> bool:
    def parts(text: str) -> tuple[int, ...]:
        core = text.split("-", 1)[0].split("+", 1)[0]
        return tuple(int(p) for p in core.split("."))
    try:
        return parts(candidate) > parts(current)
    except ValueError:
        return False


def validate(entry: dict, entries_dir: Path, token: str | None) -> list[str]:
    table = rc.load_capabilities()
    errors = rc.validate_entry(entry, table, rc.load_pins())
    errors += continuity_errors(entry, entries_dir)
    if errors:
        return errors
    try:
        data = verify_package.download(entry["download"]["url"], token)
    except Exception as e:  # noqa: BLE001 - 网络 / 白名单失败都要回给作者看
        return [f"下载 Release 资产失败：{e}"]
    return verify_package.check(entry, data)


def main_with(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Issue 投稿 → 条目校验")
    ap.add_argument("--issue-json", required=True, help="GitHub issue 事件里的 issue 对象（JSON）")
    ap.add_argument("--out-dir", default=str(rc.ENTRIES_DIR))
    ap.add_argument("--token", default=None)
    ap.add_argument("--today", default=dt.datetime.now(dt.timezone.utc).date().isoformat())
    args = ap.parse_args(argv)

    issue = json.loads(Path(args.issue_json).read_text(encoding="utf-8"))
    fields = parse_form(issue.get("body") or "")
    entry, errors = build_entry(fields, args.today)
    out_dir = Path(args.out_dir)
    if entry is not None:
        errors = validate(entry, out_dir, args.token)
    if errors:
        print("投稿校验未通过：")
        for e in errors:
            print("- " + e)
        return 1
    assert entry is not None
    target = out_dir / f"{entry['id']}.json"
    target.write_text(rc.canonical_json(entry), encoding="utf-8")
    print(f"✓ 校验通过：{entry['id']} {entry['version']}（{len(entry['capabilities'])} 项能力，"
          f"{entry['download']['sizeBytes']} 字节）→ {target}")
    print(json.dumps({
        "id": entry["id"], "name": entry["name"], "version": entry["version"], "category": entry["category"],
        "capabilities": entry["capabilities"], "risk": rc.risk_of(entry["capabilities"], rc.load_capabilities()),
        "sizeBytes": entry["download"]["sizeBytes"], "sha256": entry["download"]["sha256"],
        "author": entry["author"]["name"], "issue": issue.get("number"), "issue_author": (issue.get("user") or {}).get("login"),
    }, ensure_ascii=False))
    return 0


def main() -> int:
    try:
        return main_with()
    except Exception as e:  # noqa: BLE001 - 任何异常都要变成作者能看懂的一行
        print(f"投稿处理失败：{e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
