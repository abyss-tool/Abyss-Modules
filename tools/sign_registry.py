#!/usr/bin/env python3
"""sign_registry.py —— 给 registry.json 生成 detached 签名（registry.json.minisig）。

密钥：与插件中心 / 发布仓同一把官方 Ed25519 钥（私钥只在 GitHub Actions secrets
RELEASE_SIGNING_KEY；公钥内置于宿主 ChannelSignatureVerifier.TRUSTED_KEYS）。本仓的
公钥副本在 official/registry.pubkey，签名前先校验「seed 派生公钥 == 公钥副本」
（fail-closed，防拿错钥签出一份客户端验不过的索引），签完回读验签。

用法：
  python3 tools/sign_registry.py --seed-file seed.txt [--pubkey-file official/registry.pubkey]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import minisign_py  # noqa: E402
import registry_common as rc  # noqa: E402

DEFAULT_PUBKEY = rc.OFFICIAL_DIR / "registry.pubkey"


def sign(registry_bytes: bytes, seed_text: str, pubkey_text: str) -> str:
    seed, keynum, _ = minisign_py.load_seed(seed_text, pubkey_text)
    sig = minisign_py.sign_message(
        seed, keynum, registry_bytes,
        "untrusted comment: signature from abyss release key",
        "timestamp:0\tfile:registry.json",
    )
    if not minisign_py.verify(pubkey_text, sig, registry_bytes):
        raise minisign_py.MinisignError("签名回读验签失败（不应发生）")
    return sig


def main() -> int:
    ap = argparse.ArgumentParser(description="注册表签名")
    ap.add_argument("--seed-file", type=Path, required=True, help="raw Ed25519 seed（base64 单行）")
    ap.add_argument("--pubkey-file", type=Path, default=DEFAULT_PUBKEY)
    ap.add_argument("--registry", type=Path, default=rc.REGISTRY_PATH)
    args = ap.parse_args()
    try:
        sig = sign(args.registry.read_bytes(), args.seed_file.read_text(encoding="utf-8"),
                   args.pubkey_file.read_text(encoding="utf-8"))
    except minisign_py.MinisignError as e:
        print(f"::error::{e}")
        return 1
    out = args.registry.with_name(args.registry.name + ".minisig")
    out.write_text(sig, encoding="ascii")
    print(f"[sign] ✓ {out.name} 已生成并回读验签通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
