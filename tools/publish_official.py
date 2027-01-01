#!/usr/bin/env python3
"""publish_official.py —— 把官方模块的 .anur 发布到本仓 GitHub Release（幂等）。

官方条目的 download.url 是确定性路径：
  https://github.com/abyss-tool/Abyss-Modules/releases/download/<id>-v<version>/<id>-<version>.anur
所以「发布」只是保证该 Release 与资产存在且字节正确：
  1. Release <id>-v<version> 不存在则创建（target = main，说明里写明哈希与来源提交）；
  2. 资产不存在 → 上传；存在但大小不同 → 删除后重传；
  3. 读回断言：下载回来的字节 SHA-256 必须等于 official/pins.json（上传链路自身也要验）。

包字节来自 tools/sync_official.py 写出的 build/official/*.anur（已与宿主固定表比对）。
令牌：环境变量 GITHUB_TOKEN（CI 用 secrets.GITHUB_TOKEN 即可）。
用法：
  python3 tools/publish_official.py [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import registry_common as rc  # noqa: E402
import verify_package  # noqa: E402

API = "https://api.github.com"


def api(token: str, method: str, path: str, body: dict | None = None) -> dict:
    headers = {
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "abyss-modules-ci",
    }
    data = json.dumps(body).encode("utf-8") if body is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(API + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


def upload_asset(token: str, release_id: int, name: str, data: bytes) -> dict:
    url = f"https://uploads.github.com/repos/{rc.REPO}/releases/{release_id}/assets?name={urllib.parse.quote(name)}"
    req = urllib.request.Request(url, data=data, method="POST", headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/octet-stream",
        "Accept": "application/vnd.github+json", "User-Agent": "abyss-modules-ci",
    })
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read())


def publish_one(token: str, module: dict, pin: dict, asset_path: Path, dry_run: bool) -> list[str]:
    mid, version = module["id"], module["version"]
    tag, asset_name = rc.official_tag(mid, version), rc.official_asset(mid, version)
    url = module["download"]["url"]
    if url != rc.official_url(mid, version):
        return [f"[{mid}] download.url 不是确定性路径：{url}"]
    data = asset_path.read_bytes()
    if rc.sha256_bytes(data) != pin["sha256"] or len(data) != pin["sizeBytes"]:
        return [f"[{mid}] build/official/{asset_path.name} 与 official/pins.json 不符（先跑 tools/sync_official.py）"]
    try:
        try:
            release = api(token, "GET", f"/repos/{rc.REPO}/releases/tags/{urllib.parse.quote(tag)}")
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            release = None
        if release is None:
            print(f"[publish] {tag}: Release 不存在{'（dry-run，跳过创建）' if dry_run else '，创建中…'}")
            if not dry_run:
                release = api(token, "POST", f"/repos/{rc.REPO}/releases", {
                    "tag_name": tag, "target_commitish": "main", "name": f"{module['name']} {version}",
                    "body": (
                        f"anurjs 官方模块 `{mid}` v{version}。\n\n"
                        f"- 整包 SHA-256：`{pin['sha256']}`\n- 大小：{pin['sizeBytes']} B\n"
                        f"- 来源：{rc.HOST_REPO} 内置资产 `{pin['asset']}`（与 APK 随包字节一致）\n"
                        f"- 源码：{module['source']}\n\n由 `tools/publish_official.py` 发布；注册表索引见 registry.json。"
                    ),
                    "draft": False, "prerelease": False,
                })
        existing = next((a for a in release.get("assets", []) if a["name"] == asset_name), None)
        if existing is not None and existing.get("size") == len(data):
            print(f"[publish] {tag}/{asset_name}: 资产已存在且大小一致，跳过上传")
        elif dry_run:
            print(f"[publish] {tag}/{asset_name}: 需要上传（dry-run 跳过）")
        else:
            if existing is not None:
                api(token, "DELETE", f"/repos/{rc.REPO}/releases/assets/{existing['id']}")
            upload_asset(token, release["id"], asset_name, data)
            print(f"[publish] {tag}/{asset_name}: 已上传 {len(data)} B")
        if dry_run:
            return []
        # 读回断言：经公网 URL 取回（走 302 落点白名单），字节必须等于固定表
        back = verify_package.download(url, token)
        if rc.sha256_bytes(back) != pin["sha256"]:
            return [f"[{mid}] 读回断言失败：Release 资产字节与固定表不符"]
        print(f"[publish] ✓ {mid} v{version} 读回一致")
        return []
    except urllib.error.HTTPError as e:
        return [f"[{mid}] GitHub API HTTP {e.code}：{e.read()[:200]!r}"]


def main() -> int:
    ap = argparse.ArgumentParser(description="发布官方模块资产")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    token = os.environ.get("GITHUB_TOKEN")
    if not token and not args.dry_run:
        print("::error::缺少 GITHUB_TOKEN 环境变量")
        return 2
    table = rc.load_capabilities()
    pins = rc.load_pins()
    errors = []
    for e in rc.load_entries():
        if not e["official"]:
            continue
        pin = pins.get(e["id"])
        if not pin:
            errors.append(f"[{e['id']}] official 条目没有固定表记录")
            continue
        module = rc.registry_entry(e, table, pins)
        errors += publish_one(token or "", module, pin, rc.ROOT / "build" / "official" / pin["asset"], args.dry_run)
    for line in errors:
        print("::error::" + line)
    if errors:
        return 1
    print("[publish] ✓ 官方模块 Release 与注册表一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
