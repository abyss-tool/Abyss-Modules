#!/usr/bin/env python3
"""verify_package.py —— 注册表条目 ↔ .anur 包的一致性校验（离线 / 下载两种取包方式）。

注册表对每个条目断言四件事，任何一件不成立都不许上架：
  P1 整包 SHA-256 与字节数 == 条目 download 声明（宿主下载后做同样的断言）；
  P2 包通过 ANUR-1 完整校验（anur_tool.verify_package：ZIP 结构 / 哈希清单 / 作者签名）；
  P3 包内清单的 id / version / author.key 与条目逐字相等 —— author.key 相等是
     「密钥连续性」：同一个 id 的后续版本不能悄悄换签名公钥；
  P4 包内清单的 capabilities ⊆ 条目 capabilities（条目不能少报权限）。

用法：
  python3 tools/verify_package.py --entry entries/<id>.json --pkg <file.anur>
  python3 tools/verify_package.py --entry entries/<id>.json --download [--token T]
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anur_tool  # noqa: E402
import registry_common as rc  # noqa: E402

# GitHub Release 资产的 302 落点域（与宿主 FetchHostPolicy 同一白名单，不含镜像域）。
ALLOWED_DOWNLOAD_HOSTS = {
    "github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com",
}
MAX_REDIRECTS = 5


def download(url: str, token: str | None = None) -> bytes:
    """只沿白名单域跟随重定向取回字节；越界落点 / 超限 / 超长即抛。"""
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        host = urllib.parse.urlparse(current).hostname or ""
        if host not in ALLOWED_DOWNLOAD_HOSTS or not current.startswith("https://"):
            raise rc.RegistryError(f"下载落点不在白名单（{host}）：{current[:80]}")
        headers = {"User-Agent": "abyss-modules-ci", "Accept": "application/octet-stream"}
        if token and host == "github.com":
            headers["Authorization"] = "Bearer " + token
        opener = urllib.request.build_opener(_NoRedirect)
        try:
            with opener.open(urllib.request.Request(current, headers=headers), timeout=120) as r:
                data = r.read(rc.MAX_PACKAGE_BYTES + 1)
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308):
                current = urllib.parse.urljoin(current, e.headers["Location"])
                continue
            raise rc.RegistryError(f"HTTP {e.code} <- {current[:80]}") from e
        if len(data) > rc.MAX_PACKAGE_BYTES:
            raise rc.RegistryError("包体超过 8 MiB 上限")
        return data
    raise rc.RegistryError("重定向次数过多")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None


def check(entry: dict, data: bytes) -> list[str]:
    errors = []
    download = entry.get("download") or {}
    digest = rc.sha256_bytes(data)
    if download.get("sha256") and digest != download["sha256"]:
        errors.append(f"P1 整包 SHA-256 不符：{digest[:12]}… vs 条目 {download['sha256'][:12]}…")
    if download.get("sizeBytes") and len(data) != download["sizeBytes"]:
        errors.append(f"P1 字节数不符：{len(data)} vs 条目 {download['sizeBytes']}")
    if len(data) > rc.MAX_PACKAGE_BYTES:
        errors.append("P1 包体超过 8 MiB 上限")
    with tempfile.TemporaryDirectory() as tmp:
        probe = Path(tmp) / "pkg.anur"
        probe.write_bytes(data)
        try:
            anur_tool.verify_package(probe)
        except anur_tool.ToolError as e:
            return errors + [f"P2 ANUR-1 校验失败：{e}"]
        with zipfile.ZipFile(probe) as zf:
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
    if manifest.get("id") != entry["id"]:
        errors.append(f"P3 包内 id「{manifest.get('id')}」≠ 条目 id「{entry['id']}」")
    if manifest.get("version") != entry["version"]:
        errors.append(f"P3 包内版本「{manifest.get('version')}」≠ 条目版本「{entry['version']}」")
    if (manifest.get("author") or {}).get("key") != entry["author"]["key"]:
        errors.append("P3 包内作者公钥与条目 author.key 不一致（同一 id 不允许更换签名公钥）")
    extra = sorted(set(manifest.get("capabilities", [])) - set(entry["capabilities"]))
    if extra:
        errors.append(f"P4 条目少报了能力：{extra}")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description="条目 ↔ 包一致性校验")
    ap.add_argument("--entry", required=True)
    ap.add_argument("--pkg", help="本地 .anur 文件")
    ap.add_argument("--download", action="store_true", help="按条目 download.url 下载后校验")
    ap.add_argument("--token", default=None)
    args = ap.parse_args()
    if bool(args.pkg) == bool(args.download):
        ap.error("--pkg 与 --download 二选一")
    entry, _ = rc.load_json(Path(args.entry))
    try:
        data = Path(args.pkg).read_bytes() if args.pkg else download(entry["download"]["url"], args.token)
        errors = check(entry, data)
    except rc.RegistryError as e:
        errors = [str(e)]
    for line in errors:
        print("::error::" + line)
    if errors:
        return 1
    print(f"[pkg] ✓ {entry['id']} v{entry['version']} 与包一致（{len(data)} B）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
