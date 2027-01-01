#!/usr/bin/env python3
"""anurjs 官方模块仓库 · 公共常量与工具（anur-registry-v1）。

本文件是注册表契约的唯一事实源（Python 侧）：
  - 索引 schema 名、目录布局、各字段的词法规则；
  - 规范化 JSON 序列化（签名前必须逐字节稳定 —— 与 ANUR-1「对原始字节签名」同一纪律）；
  - 能力风险推导（标签 → L0/L1/L2，未知标签按 L3 最保守裁决，与宿主
    `AnurCapabilities.risk()` 同口径）。

宿主侧（Abyss-Tools `core:anur` 的 AnurRegistryPolicy）镜像同一套规则；
两份实现互为校验：CI 的 `--cross-check` 会拉取宿主源码里的能力表与本仓
`schema/capabilities.json` 逐项比对，漂移即红。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

SCHEMA = "anur-registry-v1"
ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = ROOT / "registry.json"
SIG_PATH = ROOT / "registry.json.minisig"
ENTRIES_DIR = ROOT / "entries"
OFFICIAL_DIR = ROOT / "official"
CAPABILITIES_PATH = ROOT / "schema" / "capabilities.json"
SITE_PATH = ROOT / "docs" / "index.html"
README_PATH = ROOT / "README.md"
LOCK_PATH = OFFICIAL_DIR / "sources.lock.json"

ORG = "abyss-tool"
REPO = "abyss-tool/Abyss-Modules"
RELEASE_BASE = f"https://github.com/{REPO}/releases/download"
HOST_REPO = "abyss-tool/Abyss-Tools"  # 内置官方模块的事实源仓库

# ── 词法（与 ANUR-1 DC-022 同口径）───────────────────────────────────────
ID_RE = re.compile(r"^[a-z0-9_.]{3,255}$")
SEMVER_RE = re.compile(
    r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)"
    r"(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
AUTHOR_KEY_RE = re.compile(r"^ed25519:[A-Za-z0-9+/]{43}=$")
TAG_RE = re.compile(r"^[a-z][a-z0-9]*(\.[a-z][a-z0-9]*){1,3}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
# 资产只认 GitHub Release 资产路径（宿主 FetchHostPolicy 的 github.com 域 + 302 落点 CDN）。
DOWNLOAD_RE = re.compile(
    r"^https://github\.com/[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?/[A-Za-z0-9_.-]+"
    r"/releases/download/[A-Za-z0-9_.+-]+/[A-Za-z0-9_.+-]+\.anur$"
)
HTTPS_RE = re.compile(r"^https://[^\s\"'<>\\\x00-\x1f]{1,300}$")

KINDS = ("tool", "toy", "game")
CATEGORIES = (
    "system", "performance", "battery", "network", "media",
    "automation", "data", "dev", "toy", "game",
)
RISK_LEVELS = ("L0", "L1", "L2", "L3")
MAX_NAME = 40
MAX_SUMMARY = 120
MAX_DESCRIPTION = 600
# 与 AnurSpec.MAX_PACKAGE_BYTES 同值：宿主超过此上限直接拒装，注册表不该列出装不上的包。
MAX_PACKAGE_BYTES = 8 * 1024 * 1024

ENTRY_REQUIRED = (
    "id", "name", "version", "kind", "category", "summary", "author",
    "capabilities", "minApp", "official", "builtin", "source", "publishedAt",
)
ENTRY_OPTIONAL = ("description", "homepage", "download")
AUTHOR_KEYS = ("name", "key")
DOWNLOAD_KEYS = ("url", "sha256", "sizeBytes")


class RegistryError(Exception):
    """注册表校验失败（fail-closed 入口，调用方原样上抛或汇总）。"""


def canonical_json(obj) -> str:
    """注册表的唯一序列化形态：2 空格缩进、LF、保留非 ASCII、末尾一个换行。"""
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_json(path: Path):
    raw = path.read_bytes()
    try:
        return json.loads(raw.decode("utf-8")), raw
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise RegistryError(f"{path.name} 不是合法的 UTF-8 JSON：{e}") from e


def load_capabilities() -> dict:
    """能力表 {tag: {risk, summary}}；文件缺失 / 形态错即抛（没有默认表可退）。"""
    table, _ = load_json(CAPABILITIES_PATH)
    caps = table.get("capabilities")
    if not isinstance(caps, dict) or not caps:
        raise RegistryError("schema/capabilities.json 缺少 capabilities 表")
    for tag, meta in caps.items():
        if not TAG_RE.match(tag) or not isinstance(meta, dict) or meta.get("risk") not in RISK_LEVELS:
            raise RegistryError(f"schema/capabilities.json 条目非法：{tag}")
    return caps


def risk_of(capabilities, table: dict) -> str:
    """一组能力标签的最高风险；不认识的标签按 L3（宿主同样拒装）。"""
    rank = {"L0": 0, "L1": 1, "L2": 2, "L3": 3}
    highest = "L0"
    for tag in capabilities:
        level = table.get(tag, {}).get("risk", "L3")
        if rank[level] > rank[highest]:
            highest = level
    return highest


def official_tag(module_id: str, version: str) -> str:
    return f"{module_id}-v{version}"


def official_asset(module_id: str, version: str) -> str:
    return f"{module_id}-{version}.anur"


def official_url(module_id: str, version: str) -> str:
    return f"{RELEASE_BASE}/{official_tag(module_id, version)}/{official_asset(module_id, version)}"


def validate_entry(entry, table: dict, pins: dict) -> list[str]:
    """单条注册条目的全部规则；返回人话错误列表（空 = 合规）。

    `pins` 是内置固定哈希表镜像（{模块 id: {sha256, version}}），只对 official+builtin
    条目生效：仓库下发的字节必须就是 APK 随包的那份字节。
    """
    errors: list[str] = []

    def err(msg: str) -> None:
        errors.append(msg)

    if not isinstance(entry, dict):
        return ["条目必须是 JSON 对象"]
    eid = entry.get("id")
    label = eid if isinstance(eid, str) else "<无 id>"
    prefix = f"[{label}] "

    unknown = sorted(set(entry) - set(ENTRY_REQUIRED) - set(ENTRY_OPTIONAL))
    if unknown:
        err(prefix + f"未知键 {unknown}（注册表不认的键不会被静默忽略）")
    missing = [k for k in ENTRY_REQUIRED if k not in entry]
    if missing:
        err(prefix + f"缺少必填键 {missing}")
    if errors:
        return errors

    if not isinstance(eid, str) or not ID_RE.match(eid) or eid.startswith(".") or eid.endswith(".") or ".." in eid:
        err(prefix + "id 必须是 3~255 位小写字母 / 数字 / _ / .，反向域名写法")
    name = entry["name"]
    if not isinstance(name, str) or not (1 <= len(name) <= MAX_NAME) or any(ord(c) < 32 for c in name):
        err(prefix + f"name 长度须为 1~{MAX_NAME}，不含控制字符")
    version = entry["version"]
    if not isinstance(version, str) or not SEMVER_RE.match(version):
        err(prefix + f"version 不是语义化版本：{version!r}")
    if entry["kind"] not in KINDS:
        err(prefix + f"kind 只能是 {' / '.join(KINDS)}")
    if entry["category"] not in CATEGORIES:
        err(prefix + f"category 只能是 {' / '.join(CATEGORIES)}")
    summary = entry["summary"]
    if not isinstance(summary, str) or not (1 <= len(summary) <= MAX_SUMMARY) or any(ord(c) < 32 for c in summary):
        err(prefix + f"summary 长度须为 1~{MAX_SUMMARY}，不含控制字符")
    description = entry.get("description")
    if description is not None and (
        not isinstance(description, str) or len(description) > MAX_DESCRIPTION or "\x00" in description
    ):
        err(prefix + f"description 最长 {MAX_DESCRIPTION} 字符，不含 NUL")

    author = entry["author"]
    if not isinstance(author, dict) or set(author) != set(AUTHOR_KEYS):
        err(prefix + "author 必须恰好包含 name 与 key")
    else:
        if not isinstance(author["name"], str) or not (1 <= len(author["name"]) <= MAX_NAME):
            err(prefix + "author.name 长度须为 1~40")
        if not isinstance(author["key"], str) or not AUTHOR_KEY_RE.match(author["key"]):
            err(prefix + "author.key 必须是 ed25519:<43 位 Base64>")

    caps = entry["capabilities"]
    if not isinstance(caps, list) or not all(isinstance(c, str) for c in caps):
        err(prefix + "capabilities 必须是字符串数组")
    else:
        if len(set(caps)) != len(caps):
            err(prefix + "capabilities 存在重复标签")
        if "*" in caps:
            err(prefix + "capabilities 不允许 \"*\"（ANUR-1 不存在逃生门）")
        for tag in caps:
            if not isinstance(tag, str) or not TAG_RE.match(tag) or len(tag) > 32:
                err(prefix + f"能力标签「{tag}」形态非法（点分小写、2–4 段、≤32 字符）")
            elif tag not in table:
                err(prefix + f"能力标签「{tag}」宿主不认识 —— 需要更新宿主，或该能力尚未实现")

    min_app = entry["minApp"]
    if not isinstance(min_app, str) or not SEMVER_RE.match(min_app):
        err(prefix + f"minApp 不是语义化版本：{min_app!r}")
    for key in ("official", "builtin"):
        if not isinstance(entry[key], bool):
            err(prefix + f"{key} 必须是布尔值")
    if entry["builtin"] and not entry["official"]:
        err(prefix + "builtin 只允许出现在 official 条目上")
    # `abyss.` 命名空间保留给官方模块（policy/README.md §2：不得冒充官方）
    if isinstance(eid, str) and eid.startswith("abyss.") != bool(entry["official"]):
        err(prefix + ("abyss.* 命名空间只允许官方条目使用" if not entry["official"] else "官方条目的 id 必须以 abyss. 开头"))
    published = entry["publishedAt"]
    if not isinstance(published, str) or not DATE_RE.match(published):
        err(prefix + "publishedAt 必须是 YYYY-MM-DD")
    source = entry["source"]
    if not isinstance(source, str) or not HTTPS_RE.match(source):
        err(prefix + "source 必须是 https 地址（模块源码所在页面）")
    homepage = entry.get("homepage")
    if homepage is not None and (not isinstance(homepage, str) or not HTTPS_RE.match(homepage)):
        err(prefix + "homepage 必须是 https 地址")

    # ── 下载资产：官方条目可省略（由固定哈希表 + 确定性 URL 推导）；社区条目必填 ──
    download = entry.get("download")
    if entry["official"]:
        if version and isinstance(version, str):
            pin = pins.get(eid) if isinstance(eid, str) else None
            if entry["builtin"]:
                if not pin:
                    err(prefix + "builtin 条目必须在内置固定哈希表里有记录（official/pins.json）")
                else:
                    if pin["version"] != version:
                        err(prefix + f"version 与内置固定表的版本不一致：{version} vs {pin['version']}")
                    if download and download.get("sha256") != pin["sha256"]:
                        err(prefix + "download.sha256 与内置固定表不一致")
            if download:
                expected = official_url(eid, version)
                if download.get("url") != expected:
                    err(prefix + f"官方条目的资产地址必须是确定性路径：{expected}")
    if download is None:
        if not entry["official"]:
            err(prefix + "社区条目必须提供 download{url, sha256, sizeBytes}")
    else:
        if not isinstance(download, dict) or set(download) != set(DOWNLOAD_KEYS):
            err(prefix + "download 必须恰好包含 url / sha256 / sizeBytes")
        else:
            url, digest, size = download["url"], download["sha256"], download["sizeBytes"]
            if not isinstance(url, str) or not DOWNLOAD_RE.match(url):
                err(prefix + "download.url 必须是 GitHub Release 资产路径（https://github.com/<owner>/<repo>/releases/download/<tag>/<file>.anur）")
            if not isinstance(digest, str) or not SHA256_RE.match(digest):
                err(prefix + "download.sha256 必须是 64 位小写十六进制")
            if not isinstance(size, int) or isinstance(size, bool) or not (0 < size <= MAX_PACKAGE_BYTES):
                err(prefix + f"download.sizeBytes 须在 1~{MAX_PACKAGE_BYTES} 之间")
    return errors


def registry_entry(entry, table: dict, pins: dict) -> dict:
    """条目 → 注册表输出（固定键序；补齐官方条目的 download 与推导的 risk）。"""
    eid, version = entry["id"], entry["version"]
    if entry["official"]:
        pin = pins.get(eid, {})
        download = entry.get("download") or {
            "url": official_url(eid, version),
            "sha256": pin.get("sha256", ""),
            "sizeBytes": pin.get("sizeBytes", 0),
        }
    else:
        download = dict(entry["download"])
    out = {
        "id": eid,
        "name": entry["name"],
        "version": version,
        "kind": entry["kind"],
        "category": entry["category"],
        "summary": entry["summary"],
    }
    if entry.get("description"):
        out["description"] = entry["description"]
    out.update({
        "author": {"name": entry["author"]["name"], "key": entry["author"]["key"]},
        "capabilities": list(entry["capabilities"]),
        "risk": risk_of(entry["capabilities"], table),
        "minApp": entry["minApp"],
        "official": entry["official"],
        "builtin": entry["builtin"],
        "source": entry["source"],
        "download": download,
        "publishedAt": entry["publishedAt"],
    })
    if entry.get("homepage"):
        out["homepage"] = entry["homepage"]
    return out


def load_pins() -> dict:
    """内置固定哈希表镜像：{模块 id: {asset, sha256, version, sizeBytes}}。"""
    data, _ = load_json(OFFICIAL_DIR / "pins.json")
    pins = data.get("pins")
    if not isinstance(pins, dict):
        raise RegistryError("official/pins.json 缺少 pins 对象")
    for mid, pin in pins.items():
        if not ID_RE.match(mid) or not SHA256_RE.match(str(pin.get("sha256", ""))) \
                or not SEMVER_RE.match(str(pin.get("version", ""))):
            raise RegistryError(f"official/pins.json 条目非法：{mid}")
    return pins


def load_entries() -> list[dict]:
    """读取 entries/ 下全部条目（文件名必须等于 <id>.json）。"""
    entries = []
    for path in sorted(ENTRIES_DIR.glob("*.json")):
        entry, _ = load_json(path)
        if not isinstance(entry, dict) or path.stem != entry.get("id"):
            raise RegistryError(f"{path.name}：文件名必须等于条目 id（<id>.json）")
        entries.append(entry)
    return entries


def build_registry(entries: list[dict], table: dict, pins: dict, generated_at: str) -> dict:
    modules = sorted(
        (registry_entry(e, table, pins) for e in entries),
        key=lambda m: m["id"],
    )
    return {
        "schema": SCHEMA,
        "registryVersion": "1.0.0",
        "generatedAt": generated_at,
        "modules": modules,
    }
