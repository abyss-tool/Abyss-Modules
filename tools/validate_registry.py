#!/usr/bin/env python3
"""validate_registry.py —— 注册表门禁（CI 与本地同一入口，全部 fail-closed）。

  R0 JSON Schema：entries/*.json ↔ anur-registry-entry-v1，registry.json ↔ anur-registry-v1（--schema）
  R1 entries/ 逐条校验（registry_common.validate_entry：词法 / 能力表 / 内置固定表）
  R2 派生产物零漂移：registry.json == build(entries)，README 模块表与 docs/index.html
     与 registry.json 同源（build_registry --check）
  R3 能力表 ↔ 宿主源码一致（--cross-check：按 sources.lock.json 拉取 AnurCapability.kt）
  R4 签名：registry.json.minisig 存在即必须被官方公钥验过；--require-signature 时缺失即红；
     --signature-advisory（PR 语境）验不过只告警，main 上以 require 模式复核
  R5 包校验（--verify-packages）：社区条目的 .anur 下载后过 P1~P4（verify_package.check）；
     官方条目加 --verify-official-packages（Release 就绪后）

用法：
  python3 tools/validate_registry.py [--cross-check] [--verify-packages] [--require-signature] [--token T]
退出码：0 = 通过；1 = 校验失败；2 = 环境 / 网络错误。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_registry  # noqa: E402
import capability_table  # noqa: E402
import minisign_py  # noqa: E402
import registry_common as rc  # noqa: E402
import verify_package  # noqa: E402

# 官方注册表签名公钥：与宿主 core/common ChannelSignatureVerifier.TRUSTED_KEYS 同一把
# （meng4117222）。私钥只存 GitHub Actions secrets（RELEASE_SIGNING_KEY），永不入库。
TRUSTED_PUBKEYS = [
    """
    untrusted comment: Abyss-Tools manifest signing public key (meng4117222)
    RWRx16ORC4gsdxs6DsnctDYagiRptPX1NgFcVpQNYqh/BXGhPAHebh3B
    """,
]


def check_signature(require: bool, advisory: bool = False) -> list[str]:
    """R4：签名存在即必须可验；缺失在 require 模式下即红。

    advisory（PR 语境）：条目变更后索引必然要重签，而 fork PR 上拿不到签名钥 ——
    验不过只告警，合并到 main 后由 Publish Official / 签名工作流重签，main 的
    推送运行与 release.yml 都以 require 模式复核，伪造的签名过不了 main。
    """
    if not rc.SIG_PATH.exists():
        msg = "registry.json.minisig 缺失 —— 客户端会 fail-closed 拒绝整个仓库"
        if require:
            return ["R4 " + msg]
        print("[gate] ⚠ " + msg + ("（PR 阶段告警；合并到 main 前必须补签）" if not advisory else "（合并后由签名工作流补签）"))
        return []
    raw = rc.REGISTRY_PATH.read_bytes()
    sig = rc.SIG_PATH.read_text(encoding="utf-8")
    if not any(minisign_py.verify(pk, sig, raw) for pk in TRUSTED_PUBKEYS):
        msg = "registry.json.minisig 验签失败 —— 索引字节与签名不配对（索引改动后未重签，或签名被替换）"
        if advisory:
            print("[gate] ⚠ R4 " + msg + "（合并到 main 后必须重签）")
            return []
        return ["R4 " + msg]
    print("[gate] ✓ registry.json detached 签名验签通过")
    return []


def check_schema(entries: list[dict], registry_path) -> list[str]:
    try:
        import jsonschema
    except ImportError:
        return ["R0 缺少 jsonschema（pip install jsonschema）"]
    errors = []
    entry_schema, _ = rc.load_json(rc.ROOT / "schema" / "anur-registry-entry-v1.schema.json")
    index_schema, _ = rc.load_json(rc.ROOT / "schema" / "anur-registry-v1.schema.json")
    validator = jsonschema.Draft202012Validator(entry_schema)
    for e in entries:
        for issue in sorted(validator.iter_errors(e), key=lambda i: list(i.path)):
            errors.append(f"R0 [{e.get('id')}] Schema：{'/'.join(str(x) for x in issue.path) or '<root>'} {issue.message}")
    if registry_path.exists():
        registry, _ = rc.load_json(registry_path)
        for issue in sorted(jsonschema.Draft202012Validator(index_schema).iter_errors(registry), key=lambda i: list(i.path)):
            errors.append(f"R0 registry.json Schema：{'/'.join(str(x) for x in issue.path) or '<root>'} {issue.message}")
    return errors


def main_with(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="anurjs 注册表门禁")
    ap.add_argument("--schema", action="store_true", help="同时做 JSON Schema 校验（需要 pip install jsonschema）")
    ap.add_argument("--cross-check", action="store_true")
    ap.add_argument("--verify-packages", action="store_true", help="下载社区条目的包做 P1~P4 校验")
    ap.add_argument("--verify-official-packages", action="store_true",
                    help="官方条目的包也下载校验（发布工作流在 Release 就绪后使用）")
    ap.add_argument("--require-signature", action="store_true", help="签名缺失即红（main 推送 / 发布）")
    ap.add_argument("--signature-advisory", action="store_true", help="PR 语境：验不过只告警")
    ap.add_argument("--token", default=None)
    args = ap.parse_args(argv)

    errors: list[str] = []
    try:
        table = rc.load_capabilities()
        pins = rc.load_pins()
        entries = rc.load_entries()
    except rc.RegistryError as e:
        print(f"::error::{e}")
        return 1
    if not entries:
        errors.append("R1 entries/ 为空 —— 注册表至少要有一个模块")

    if args.schema:
        errors += check_schema(entries, rc.REGISTRY_PATH)

    seen: dict[str, str] = {}
    for e in entries:
        errors += ["R1 " + x for x in rc.validate_entry(e, table, pins)]
        if e["id"] in seen:
            errors.append(f"R1 [{e['id']}] 重复登记（{seen[e['id']]} 与 entries/{e['id']}.json）")
        seen[e["id"]] = f"entries/{e['id']}.json"
    official_without_release = [e["id"] for e in entries if e["official"] and e["id"] not in pins]
    for mid in official_without_release:
        errors.append(f"R1 [{mid}] official 条目必须能在 official/pins.json 里找到固定表记录（先跑 tools/sync_official.py）")

    if build_registry.main_with(["--check"]) != 0:
        errors.append("R2 派生产物漂移（见上一行输出；运行 python3 tools/build_registry.py 后再提交）")

    if args.cross_check:
        rc_code = capability_table.main_with(["--cross-check"] + (["--token", args.token] if args.token else []))
        if rc_code == 2:
            print("::error::R3 宿主源码拉取失败（网络）")
            return 2
        if rc_code != 0:
            errors.append("R3 能力表与宿主源码漂移（见上方输出）")

    errors += check_signature(args.require_signature, args.signature_advisory)

    if args.verify_packages:
        for e in entries:
            if e["official"] and not args.verify_official_packages:
                continue  # 官方包由 Publish Official 工作流在 Release 就绪后校验
            try:
                # 官方条目的 download 由固定表推导（registry_entry 补齐），社区条目原样
                module = rc.registry_entry(e, table, pins)
                data = verify_package.download(module["download"]["url"], args.token)
                errors += [f"R5 [{e['id']}] {x}" for x in verify_package.check(module, data)]
                print(f"[gate] ✓ 包校验通过：{e['id']}")
            except rc.RegistryError as ex:
                errors.append(f"R5 [{e['id']}] {ex}")
            except OSError as ex:
                print(f"::error::R5 包下载失败（网络）：{e['id']} {ex}")
                return 2

    for line in errors:
        print("::error::" + line)
    if errors:
        print(f"[gate] ✗ {len(errors)} 项失败")
        return 1
    print(f"[gate] ✓ 注册表门禁通过（{len(entries)} 个条目）")
    return 0


if __name__ == "__main__":
    sys.exit(main_with())
