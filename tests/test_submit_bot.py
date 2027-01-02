"""投稿机器人（tools/submit_bot.py）：Issue 表单解析、条目构造、连续性与包校验；表单 ↔ 机器人零漂移。"""
import argparse
import json
from pathlib import Path

import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import anur_tool  # noqa: E402
import registry_common as rc  # noqa: E402
import submit_bot as bot  # noqa: E402

FORM = ROOT / ".github" / "ISSUE_TEMPLATE" / "module-submit.yml"


def form_body(**over) -> str:
    caps = over.get("capabilities", ["ui.toast", "device.status"])
    checks = "\n".join(f"- [{'X' if tag in caps else ' '}] {tag}" for tag in ("ui.toast", "ui.haptic", "device.status", "pkg.freeze"))
    return f"""### 模块 id

{over.get("id", "com.example.hello")}

### 模块名称

你好模块

### 版本

1.0.0

### 类型

tool

### 分类

system

### 一句话简介

弹一条问候并显示电量

### 详细说明

{over.get("description", "_No response_")}

### 作者名

{over.get("author", "测试作者")}

### 作者公钥

{over["key"]}

### 能力声明

{checks}

### 最低宿主版本

0.12.80

### 源码地址

https://github.com/example/hello

### 主页

_No response_

### .anur 下载地址

{over["url"]}

### 整包 SHA-256

{over["sha256"]}

### 字节数

{over["size"]}

### 投稿前确认

- [X] 我是这个模块的作者，或已获得作者授权
- [X] 我已阅读并同意发布政策（不含恶意行为；能力声明与实际行为一致；源码公开）
- [X] 我知道审核只核对「声明与包是否一致、是否违规」，不为模块的功能或安全性作担保
"""


def build_package(tmp: Path, caps=("ui.toast", "device.status"), version="1.0.0", mid="com.example.hello"):
    seed = bytes(range(32))
    key_file = tmp / "k.seed"
    key_file.write_text(anur_tool.seed_hex(seed) + "\n")
    module = tmp / "m"
    module.mkdir(exist_ok=True)
    (module / "manifest.json").write_text(json.dumps({
        "spec": 1, "id": mid, "name": "你好模块", "version": version, "kind": "tool", "runtime": "rhino",
        "entry": "main.js", "capabilities": list(caps), "triggers": ["manual"],
        "author": {"name": "测试作者", "key": "ed25519:" + anur_tool.public_key_b64(seed)},
    }), encoding="utf-8")
    (module / "main.js").write_text("anur.log('hi');", encoding="utf-8")
    out = tmp / f"{mid}-{version}.anur"
    anur_tool.cmd_build(argparse.Namespace(dir=str(module), key=str(key_file), out=str(out)))
    return out.read_bytes(), "ed25519:" + anur_tool.public_key_b64(seed)


def entry_for(data: bytes, key: str, **over):
    body = form_body(key=key, url=over.pop("url", "https://github.com/example/hello/releases/download/v1.0.0/hello-1.0.0.anur"),
                     sha256=rc.sha256_bytes(data), size=over.pop("size", len(data)), **over)
    fields = bot.parse_form(body)
    entry, errors = bot.build_entry(fields, "2027-01-02")
    assert not errors, errors
    return entry


# ── 解析 ─────────────────────────────────────────────────────────────────────

def test_parse_form_reads_sections_and_checkboxes():
    data, key = build_package(Path("/tmp"))
    fields = bot.parse_form(form_body(key=key, url="u", sha256="s", size=1, description="带 Markdown 渲染"))
    assert fields["id"] == "com.example.hello"
    assert fields["kind"] == "tool" and fields["category"] == "system"
    assert fields["capabilities"] == ["ui.toast", "device.status"], "未勾选的不能进能力清单"
    assert fields["confirm"] and len(fields["confirm"]) == 3
    assert fields["download"] == "u" and fields["sha256"] == "s"
    assert bot.parse_form("随便写的正文，没有小节") == {}


def test_form_labels_and_options_match_bot_and_capability_table():
    """表单 ↔ 机器人 ↔ 能力表三方零漂移：标签改名 / 能力表增删而表单没跟上即红。"""
    form = yaml.safe_load(FORM.read_text(encoding="utf-8"))
    labels = [item["attributes"]["label"] for item in form["body"] if item["type"] != "markdown"]
    assert set(labels) == set(bot.LABELS), f"表单标签与机器人映射不一致：{set(labels) ^ set(bot.LABELS)}"
    caps_item = next(item for item in form["body"] if item.get("id") == "capabilities")
    assert set(caps_item["attributes"]["options"]) == set(rc.load_capabilities()), "表单能力选项与能力表不一致"
    confirm = next(item for item in form["body"] if item.get("id") == "confirm")
    assert len(confirm["attributes"]["options"]) == bot.CONFIRM_REQUIRED
    assert "module-submission" in form["labels"]


# ── 构造 ─────────────────────────────────────────────────────────────────────

def test_build_entry_rejects_incomplete_submissions():
    data, key = build_package(Path("/tmp"))
    body = form_body(key=key, url="u", sha256="s", size="abc")
    entry, errors = bot.build_entry(bot.parse_form(body), "2027-01-02")
    assert entry is None and errors == ["「字节数」必须是整数"]
    body = form_body(key=key, url="u", sha256="s", size=1, capabilities=[])
    entry, errors = bot.build_entry(bot.parse_form(body), "2027-01-02")
    assert entry is None and "能力声明" in errors[0]
    partial = "\n".join(l for l in form_body(key=key, url="u", sha256="s", size=1).splitlines() if "我是这个模块的作者" not in l)
    entry, errors = bot.build_entry(bot.parse_form(partial), "2027-01-02")
    assert entry is None and "投稿前确认" in errors[0]
    missing = form_body(key=key, url="u", sha256="s", size=1).split("### 源码地址")[0]
    entry, errors = bot.build_entry(bot.parse_form(missing), "2027-01-02")
    assert entry is None and errors[0].startswith("表单缺少小节")


def test_build_entry_community_only_and_optional_fields():
    data, key = build_package(Path("/tmp"))
    entry = entry_for(data, key, description="详细说明文字")
    assert entry["official"] is False and entry["builtin"] is False
    assert entry["description"] == "详细说明文字" and "homepage" not in entry, "_No response_ 不能当成主页"
    assert entry["publishedAt"] == "2027-01-02"
    plain = entry_for(data, key)
    assert "description" not in plain


# ── 连续性 ───────────────────────────────────────────────────────────────────

def test_continuity_same_key_higher_version_only(tmp_path):
    data, key = build_package(tmp_path)
    entry = entry_for(data, key)
    entries = tmp_path / "entries"
    entries.mkdir()
    assert bot.continuity_errors(entry, entries) == []
    (entries / "com.example.hello.json").write_text(json.dumps({**entry, "version": "0.9.0"}))
    assert bot.continuity_errors(entry, entries) == []
    (entries / "com.example.hello.json").write_text(json.dumps({**entry, "version": "2.0.0"}))
    assert "不比它新" in bot.continuity_errors(entry, entries)[0]
    (entries / "com.example.hello.json").write_text(json.dumps({**entry, "author": {"name": "x", "key": "ed25519:" + "A" * 43 + "="}}))
    assert "公钥不同" in bot.continuity_errors(entry, entries)[0]


# ── 全量校验（下载用假传输，不碰网络）──────────────────────────────────────

def test_validate_accepts_matching_package_and_rejects_drift(tmp_path, monkeypatch):
    data, key = build_package(tmp_path)
    entry = entry_for(data, key)
    monkeypatch.setattr(bot.verify_package, "download", lambda url, token=None: data)
    first = bot.validate(entry, tmp_path, None)
    assert first == [], first

    bad_hash = json.loads(json.dumps(entry)); bad_hash["download"]["sha256"] = "0" * 64
    assert any("P1" in e for e in bot.validate(bad_hash, tmp_path, None))
    under = json.loads(json.dumps(entry)); under["capabilities"] = ["ui.toast"]
    assert any("P4" in e for e in bot.validate(under, tmp_path, None))
    other = json.loads(json.dumps(entry)); other["author"]["key"] = "ed25519:" + "B" * 43 + "="
    assert any("P3" in e for e in bot.validate(other, tmp_path, None))

    def boom(url, token=None):
        raise rc.RegistryError("资产域不在白名单")
    monkeypatch.setattr(bot.verify_package, "download", boom)
    assert any("下载" in e and "失败" in e for e in bot.validate(entry, tmp_path, None))


def test_validate_rejects_official_namespace_from_community(tmp_path, monkeypatch):
    data, key = build_package(tmp_path, mid="abyss.evil.claim")
    entry = entry_for(data, key, id="abyss.evil.claim")
    entry["official"] = False
    monkeypatch.setattr(bot.verify_package, "download", lambda url, token=None: data)
    errors = bot.validate(entry, tmp_path, None)
    assert errors and any("abyss.*" in e or "命名空间" in e for e in errors)


def test_cli_end_to_end(tmp_path, monkeypatch):
    data, key = build_package(tmp_path)
    body = form_body(key=key, url="https://github.com/example/hello/releases/download/v1.0.0/hello-1.0.0.anur",
                     sha256=rc.sha256_bytes(data), size=len(data))
    issue = tmp_path / "issue.json"
    issue.write_text(json.dumps({"number": 7, "body": body, "user": {"login": "someone"}}))
    out = tmp_path / "entries"
    out.mkdir()
    monkeypatch.setattr(bot.verify_package, "download", lambda url, token=None: data)
    assert bot.main_with(["--issue-json", str(issue), "--out-dir", str(out), "--today", "2027-01-02"]) == 0
    written = json.loads((out / "com.example.hello.json").read_text(encoding="utf-8"))
    assert written["id"] == "com.example.hello" and written["publishedAt"] == "2027-01-02"
    # 同一份再投一次：版本不比已登记的新 → 拒绝
    assert bot.main_with(["--issue-json", str(issue), "--out-dir", str(out)]) == 1
