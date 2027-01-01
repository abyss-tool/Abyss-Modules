#!/usr/bin/env python3
"""sync_official.py —— 把宿主（Abyss-Tools）随 APK 内置的官方模块同步进注册表。

官方内置模块的事实源在宿主仓库：`app/src/main/assets/anur/*.anur` 是随包字节，
`feature/anur/.../AnurBuiltinPins.kt` 的 PINS / IDS 是固定哈希表与模块 id。本仓不
重新打包、也不另存一份「官方包」—— 而是按 `official/sources.lock.json` 锁定的
提交把它们原样取回，并断言：

  S1 资产字节 SHA-256 == 固定哈希表 PINS（仓库下发的就是 APK 里的那份字节）；
  S2 资产通过 ANUR-1 完整校验（anur_tool.verify_package：ZIP 结构 / 哈希清单 / 签名）；
  S3 包内清单的 id == 固定表 IDS 的模块 id。

产物：
  official/pins.json      固定哈希表镜像（条目校验与注册表 download 推导的唯一依据）
  build/official/*.anur   取回的资产（发布工作流上传到 GitHub Release；不入库）

取数走 GitHub contents API（raw 直连在部分网络不可达，API 端点更稳）。
用法：
  python3 tools/sync_official.py [--token T] [--lock-ref SHA]
退出码：0 = 通过；1 = 校验失败；2 = 网络 / 环境错误。
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anur_tool  # noqa: E402
import registry_common as rc  # noqa: E402

BUILD_DIR = rc.ROOT / "build" / "official"
PIN_RE = re.compile(r'"([A-Za-z0-9_.-]+\.anur)"\s+to\s+"([0-9a-f]{64})"')
IDS_RE = re.compile(r'"([A-Za-z0-9_.-]+\.anur)"\s+to\s+"([a-z0-9_.]+)"')


def fetch_bytes(repo: str, ref: str, path: str, token: str | None) -> bytes:
    url = f"https://api.github.com/repos/{repo}/contents/{path}?ref={ref}"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "abyss-modules-ci"}
    if token:
        headers["Authorization"] = "Bearer " + token
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        body = json.load(r)
    if isinstance(body, list):
        raise RuntimeError(f"{path} 是目录，不是文件")
    if body.get("encoding") != "base64" or "content" not in body:
        raise RuntimeError(f"{path} 超过 contents API 单文件上限（1 MB）")
    return base64.b64decode(body["content"])


def parse_pins(kotlin_source: str) -> tuple[dict, dict]:
    pins = dict(PIN_RE.findall(kotlin_source))
    ids = dict(IDS_RE.findall(kotlin_source))
    if not pins or set(pins) != set(ids):
        raise rc.RegistryError("AnurBuiltinPins.kt 形态漂移：PINS 与 IDS 的资产名集合不一致")
    return pins, ids


def sync(token: str | None, ref: str) -> dict:
    lock, _ = rc.load_json(rc.LOCK_PATH)
    repo = lock["repo"]
    pins, ids = parse_pins(fetch_bytes(repo, ref, lock["pinsPath"], token).decode("utf-8"))
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    out = {}
    for asset, digest in sorted(pins.items()):
        data = fetch_bytes(repo, ref, lock["assetsPath"].rstrip("/") + "/" + asset, token)
        actual = rc.sha256_bytes(data)
        if actual != digest:
            raise rc.RegistryError(f"{asset}：取回字节 SHA-256 与固定哈希表不符（{actual[:12]}… vs {digest[:12]}…）")
        if len(data) > rc.MAX_PACKAGE_BYTES:
            raise rc.RegistryError(f"{asset}：超过包体上限 {rc.MAX_PACKAGE_BYTES} B")
        target = BUILD_DIR / asset
        target.write_bytes(data)
        with tempfile.TemporaryDirectory() as tmp:
            # verify_package 只读文件；复制到临时目录再验，避免 build/ 里的半成品被误信
            probe = Path(tmp) / asset
            probe.write_bytes(data)
            module_id = anur_tool.verify_package(probe)
        if module_id != ids[asset]:
            raise rc.RegistryError(f"{asset}：包内清单 id「{module_id}」与固定表 IDS「{ids[asset]}」不符")
        import zipfile
        with zipfile.ZipFile(target) as zf:
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        out[module_id] = {
            "asset": asset,
            "sha256": digest,
            "version": manifest["version"],
            "sizeBytes": len(data),
        }
        print(f"[sync] ✓ {asset} → {module_id} v{manifest['version']}（{len(data)} B，哈希与固定表一致）")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="同步宿主内置官方模块")
    ap.add_argument("--token", default=None)
    ap.add_argument("--lock-ref", default=None, help="把 sources.lock.json 的 ref 更新为该提交（40 位 hex）")
    args = ap.parse_args()

    lock, _ = rc.load_json(rc.LOCK_PATH)
    if args.lock_ref:
        if not rc.COMMIT_RE.match(args.lock_ref):
            print("::error::--lock-ref 必须是 40 位提交哈希")
            return 1
        lock["ref"] = args.lock_ref
        rc.LOCK_PATH.write_text(rc.canonical_json(lock), encoding="utf-8")
        print(f"[sync] sources.lock.json ref → {args.lock_ref}")
    try:
        pins = sync(args.token, lock["ref"])
    except rc.RegistryError as e:
        print(f"::error::{e}")
        return 1
    except Exception as e:  # noqa: BLE001 - 网络失败如实报环境错误
        print(f"::error::同步失败（网络 / 环境）：{e}")
        return 2
    payload = {
        "schema": "anur-builtin-pins-v1",
        "source": {"repo": lock["repo"], "ref": lock["ref"]},
        "pins": dict(sorted(pins.items())),
    }
    rc.OFFICIAL_DIR.joinpath("pins.json").write_text(rc.canonical_json(payload), encoding="utf-8")
    print(f"[sync] ✓ 官方固定表镜像已写出（{len(pins)} 个模块）→ official/pins.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
