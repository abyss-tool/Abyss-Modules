"""门禁脚本自身的单测：坏输入必须被拒（fail-closed 逐分支）。

运行：python3 -m pytest tests/ -q   （需要 pynacl：签名 / 验签回路用随机生成的密钥，不依赖 CI secret）
"""
from __future__ import annotations

import base64
import json
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import anur_tool  # noqa: E402
import build_registry  # noqa: E402
import capability_table  # noqa: E402
import minisign_py  # noqa: E402
import registry_common as rc  # noqa: E402
import sign_registry  # noqa: E402
import verify_package  # noqa: E402

TABLE = rc.load_capabilities()
PINS = rc.load_pins()


def entry(**over):
    base = {
        "id": "com.example.demo", "name": "演示", "version": "1.0.0", "kind": "tool",
        "category": "system", "summary": "演示条目",
        "author": {"name": "作者", "key": "ed25519:" + base64.b64encode(b"\x01" * 32).decode()},
        "capabilities": ["ui.toast"], "minApp": "0.12.80", "official": False, "builtin": False,
        "source": "https://github.com/example/demo",
        "download": {
            "url": "https://github.com/example/demo/releases/download/v1.0.0/demo-1.0.0.anur",
            "sha256": "a" * 64, "sizeBytes": 1024,
        },
        "publishedAt": "2027-01-01",
    }
    base.update(over)
    return base


def validate(e) -> list[str]:
    return rc.validate_entry(e, TABLE, PINS)


# ── 词法与结构 ──────────────────────────────────────────────────────────────

def test_valid_community_entry_has_no_errors():
    assert validate(entry()) == []


@pytest.mark.parametrize("mutate, needle", [
    (lambda e: e.update(extra="x"), "未知键"),
    (lambda e: e.pop("summary"), "缺少必填键"),
    (lambda e: e.update(version="1.0"), "语义化版本"),
    (lambda e: e.update(kind="hack"), "kind"),
    (lambda e: e.update(category="misc"), "category"),
    (lambda e: e.update(capabilities=["*"]), "逃生门"),
    (lambda e: e.update(capabilities=["ui.toast", "ui.toast"]), "重复"),
    (lambda e: e.update(capabilities=["kernel.exec"]), "宿主不认识"),
    (lambda e: e.update(author={"name": "a"}), "author"),
    (lambda e: e.update(author={"name": "a", "key": "ed25519:short"}), "author.key"),
    (lambda e: e.update(source="http://example.com/x"), "https"),
    (lambda e: e.update(publishedAt="2027/01/01"), "YYYY-MM-DD"),
    (lambda e: e.update(download={"url": "https://evil.example/x.anur", "sha256": "a" * 64, "sizeBytes": 10}), "GitHub Release"),
    (lambda e: e.update(download={"url": entry()["download"]["url"], "sha256": "XYZ", "sizeBytes": 10}), "64 位小写十六进制"),
    (lambda e: e.update(download={"url": entry()["download"]["url"], "sha256": "a" * 64, "sizeBytes": rc.MAX_PACKAGE_BYTES + 1}), "sizeBytes"),
    (lambda e: e.update(download={"url": entry()["download"]["url"], "sha256": "a" * 64, "sizeBytes": True}), "sizeBytes"),
    (lambda e: e.pop("download"), "社区条目必须提供"),
    (lambda e: e.update(builtin=True), "builtin 只允许"),
    (lambda e: e.update(id="abyss.fake.thing"), "命名空间"),
    (lambda e: e.update(id="Bad-Id"), "id 必须是"),
])
def test_bad_entries_are_rejected(mutate, needle):
    e = entry()
    mutate(e)
    errors = validate(e)
    assert errors and any(needle in x for x in errors), errors


def test_official_namespace_rules():
    off = entry(id="abyss.sample.perfmode", official=True, builtin=False, download=None,
                source="https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/perf-mode")
    # 官方条目必须在固定表里（builtin=false 时不强制，但 builtin=true 时必须）
    assert validate(off) == []
    assert any("abyss." in x for x in validate(entry(id="com.example.x", official=True)))


def test_builtin_entry_must_match_pins():
    good = json.loads((ROOT / "entries" / "abyss.sample.battery.json").read_text(encoding="utf-8"))
    assert validate(good) == []
    bad_version = dict(good, version="9.9.9")
    assert any("固定表" in x or "版本" in x for x in validate(bad_version))
    unknown = dict(good, id="abyss.sample.ghost")
    assert any("固定哈希表" in x for x in validate(unknown))


# ── 风险推导与确定性 ────────────────────────────────────────────────────────

def test_risk_of_unknown_is_l3_and_max_wins():
    assert rc.risk_of(["ui.toast", "settings.global.write"], TABLE) == "L1"
    assert rc.risk_of(["pkg.hide"], TABLE) == "L2"
    assert rc.risk_of(["does.not.exist"], TABLE) == "L3"
    assert rc.risk_of([], TABLE) == "L0"


def test_build_is_deterministic_and_sorted():
    a = build_registry.build([entry(), entry(id="aaa.bbb.ccc", download=entry()["download"])], TABLE, PINS)
    b = build_registry.build([entry(id="aaa.bbb.ccc", download=entry()["download"]), entry()], TABLE, PINS)
    assert rc.canonical_json(a) == rc.canonical_json(b)
    assert [m["id"] for m in a["modules"]] == ["aaa.bbb.ccc", "com.example.demo"]
    assert a["generatedAt"] == "2027-01-01T00:00:00Z"


def test_canonical_json_is_stable_and_keeps_unicode():
    assert rc.canonical_json({"b": 1, "中": "文"}) == '{\n  "b": 1,\n  "中": "文"\n}\n'


# ── 能力表提取 / 比对 ───────────────────────────────────────────────────────

KOTLIN = '''
host("ui.toast", "弹一条短提示", "toast")
host(
    "ui.notify", "发通知", "notify"
)
read("device.status", "读电量与供电状态", "dumpsys battery")
settingsWrite("settings.global.write", "写 global 设置", "global")
AnurCapabilitySpec(
    tag = "pkg.hide", risk = AnurRisk.L2, summary = "隐藏一个应用",
)
'''


def test_extract_mirrors_constructor_helpers():
    table = capability_table.extract(KOTLIN)
    assert table["ui.toast"]["risk"] == "L0" and table["ui.notify"]["risk"] == "L0"
    assert table["device.status"]["risk"] == "L0"
    assert table["settings.global.write"]["risk"] == "L1"
    assert table["pkg.hide"] == {"risk": "L2", "summary": "隐藏一个应用"}


def test_compare_detects_drift_missing_extra():
    local = {"a.b": {"risk": "L0", "summary": "x"}, "c.d": {"risk": "L1", "summary": "y"}}
    host = {"a.b": {"risk": "L1", "summary": "x"}, "e.f": {"risk": "L0", "summary": "z"}}
    errors = capability_table.compare(local, host)
    assert any("a.b" in x and "漂移" in x for x in errors)
    assert any("缺少宿主标签：e.f" in x for x in errors)
    assert any("多出宿主没有的标签：c.d" in x for x in errors)
    assert capability_table.compare(local, local) == []


def test_shipped_table_matches_host_source_when_available():
    host_kotlin = ROOT.parent / "Abyss-Tools" / "core" / "anur" / "src" / "main" / "kotlin" / "com" / "abyss" / "tools" / "core" / "anur" / "AnurCapability.kt"
    if not host_kotlin.exists():
        pytest.skip("宿主源码不在同级目录（CI 用 --cross-check 走网络比对）")
    assert capability_table.compare(TABLE, capability_table.extract(host_kotlin.read_text(encoding="utf-8"))) == []


# ── minisign 签名 / 验签（随机密钥，不依赖 CI secret）────────────────────────

def make_keypair():
    seed = base64.b64encode(bytes(range(32))).decode()
    pub = "ed25519:" + anur_tool.public_key_b64(bytes(range(32)))
    import nacl.signing
    raw = bytes(nacl.signing.SigningKey(bytes(range(32))).verify_key.encode())
    keynum = b"\x11" * 8
    pubkey_text = "untrusted comment: test\n" + base64.b64encode(minisign_py.MAGIC + keynum + raw).decode() + "\n"
    return seed, pubkey_text


def test_sign_then_verify_roundtrip_and_tamper_detection(tmp_path):
    seed, pubkey = make_keypair()
    reg = tmp_path / "registry.json"
    reg.write_bytes(b'{\n  "schema": "anur-registry-v1"\n}\n')
    sig = sign_registry.sign(reg.read_bytes(), seed, pubkey)
    assert minisign_py.verify(pubkey, sig, reg.read_bytes())
    reg.write_bytes(b'{\n  "schema": "anur-registry-v1",\n  "x": 1\n}\n')
    assert not minisign_py.verify(pubkey, sig, reg.read_bytes())


def test_check_signature_require_mode_rejects_stale_signature(tmp_path, monkeypatch):
    # R4 的拒绝路径：索引改动后签名过期 —— require 模式必须红，advisory（PR）模式只告警不红
    import validate_registry as vr
    seed, pubkey = make_keypair()
    reg = tmp_path / "registry.json"
    reg.write_bytes(b'{\n  "schema": "anur-registry-v1"\n}\n')
    sig = tmp_path / "registry.json.minisig"
    sig.write_text(sign_registry.sign(reg.read_bytes(), seed, pubkey), encoding="ascii")
    monkeypatch.setattr(vr.rc, "REGISTRY_PATH", reg)
    monkeypatch.setattr(vr.rc, "SIG_PATH", sig)
    monkeypatch.setattr(vr, "TRUSTED_PUBKEYS", [pubkey])
    assert vr.check_signature(require=True) == []
    reg.write_bytes(b'{\n  "schema": "anur-registry-v1",\n  "x": 1\n}\n')
    stale = vr.check_signature(require=True)
    assert len(stale) == 1 and stale[0].startswith("R4 ")
    assert vr.check_signature(require=True, advisory=True) == []
    sig.unlink()
    assert len(vr.check_signature(require=True)) == 1
    assert vr.check_signature(require=False) == []


def test_sign_rejects_mismatched_seed():
    seed, _ = make_keypair()
    other_pub = "untrusted comment: other\n" + base64.b64encode(minisign_py.MAGIC + b"\x00" * 8 + b"\x02" * 32).decode() + "\n"
    with pytest.raises(minisign_py.MinisignError):
        sign_registry.sign(b"{}", seed, other_pub)


# ── 包校验 P1–P4（真实打包一个模块）──────────────────────────────────────────

MODULE_DIR = ROOT.parent / "Abyss-Tools" / "samples" / "anur" / "battery-report"
SEED = ROOT.parent / "Abyss-Tools" / "samples" / "anur" / "keys" / "demo.seed"


def build_sample(tmp_path: Path) -> bytes:
    if not MODULE_DIR.exists():
        pytest.skip("宿主示例源码不在同级目录")
    out = tmp_path / "battery-report.anur"
    assert anur_tool.cmd_build(argparse_ns(dir=str(MODULE_DIR), key=str(SEED), out=str(out))) == 0
    return out.read_bytes()


def argparse_ns(**kw):
    import argparse
    return argparse.Namespace(**kw)


def test_check_passes_for_consistent_package(tmp_path):
    data = build_sample(tmp_path)
    manifest = json.loads(__import__("zipfile").ZipFile(tmp_path / "battery-report.anur").read("manifest.json"))
    e = entry(id=manifest["id"], version=manifest["version"], capabilities=manifest["capabilities"],
              author=manifest["author"],
              download={"url": entry()["download"]["url"], "sha256": rc.sha256_bytes(data), "sizeBytes": len(data)})
    assert verify_package.check(e, data) == []


def test_check_rejects_tampered_bytes_and_key_swap(tmp_path):
    data = build_sample(tmp_path)
    manifest = json.loads(__import__("zipfile").ZipFile(tmp_path / "battery-report.anur").read("manifest.json"))
    good = {"url": entry()["download"]["url"], "sha256": rc.sha256_bytes(data), "sizeBytes": len(data)}
    # P1：字节被改
    tampered = bytearray(data)
    tampered[-6] ^= 0x01
    assert any(x.startswith("P1") or x.startswith("P2") for x in verify_package.check(entry(id=manifest["id"], author=manifest["author"], download=good), bytes(tampered)))
    # P3：换公钥
    swapped = entry(id=manifest["id"], version=manifest["version"], capabilities=manifest["capabilities"], download=good)
    assert any(x.startswith("P3") for x in verify_package.check(swapped, data))
    # P3：少报版本
    wrong_version = entry(id=manifest["id"], version="0.0.1", author=manifest["author"], capabilities=manifest["capabilities"], download=good)
    assert any("版本" in x for x in verify_package.check(wrong_version, data))
    # P4：少报能力
    under_reported = entry(id=manifest["id"], version=manifest["version"], author=manifest["author"], capabilities=["ui.toast"], download=good)
    assert any(x.startswith("P4") for x in verify_package.check(under_reported, data))


def test_official_entry_download_is_derived_for_package_check(tmp_path):
    data = (ROOT / "build" / "official" / "battery-report.anur").read_bytes() if (ROOT / "build" / "official" / "battery-report.anur").exists() else None
    official = json.loads((ROOT / "entries" / "abyss.sample.battery.json").read_text(encoding="utf-8"))
    assert "download" not in official
    module = rc.registry_entry(official, TABLE, PINS)
    assert module["download"]["url"] == rc.official_url(official["id"], official["version"])
    if data is not None:
        assert verify_package.check(module, data) == []


def test_download_refuses_non_allowlisted_host():
    with pytest.raises(rc.RegistryError):
        verify_package.download("https://evil.example/pkg.anur")
    with pytest.raises(rc.RegistryError):
        verify_package.download("http://github.com/x/y/releases/download/v1/a.anur")


def test_validate_registry_cli_on_repo(tmp_path, monkeypatch):
    # 与 CI 的 PR 语义一致：改动索引的 PR 在合并前必然是「签名过期」态（签名只能在合并后重签），
    # 这里按 --signature-advisory 跑 —— 验签照做但不当作失败；签名的强制校验由 main 推送与
    # Publish Official 的 --require-signature 负责（check_signature 的拒绝路径另有专门用例）。
    import validate_registry as vr
    assert vr.main_with(["--schema", "--signature-advisory"]) == 0
