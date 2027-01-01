#!/usr/bin/env python3
"""build_registry.py —— 由 entries/ 生成注册表的三个派生产物。

  registry.json     客户端读取的唯一索引（anur-registry-v1，确定性序列化后由
                    registry.json.minisig 验签；字节变化 = 必须重签）
  README.md         「模块总览」表（标记块之间，零漂移门禁核对）
  docs/index.html   GitHub Pages 模块目录（自包含单页，数据内嵌）

确定性：同样输入必得同样字节 —— generatedAt 取全部条目 publishedAt 的最大值
（不是「现在」），键序固定、按 id 排序。没有时间戳漂移，签名才不会无故失效。

用法：
  python3 tools/build_registry.py           # 写入三个产物
  python3 tools/build_registry.py --check   # 只比对，不写；有漂移退出码 1
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import registry_common as rc  # noqa: E402

README_START = "<!-- anur-registry:modules-start -->"
README_END = "<!-- anur-registry:modules-end -->"
RISK_LABEL = {"L0": "L0 只读", "L1": "L1 可回滚写入", "L2": "L2 每次确认", "L3": "L3 未知"}


def generated_at(entries: list[dict]) -> str:
    latest = max(e["publishedAt"] for e in entries) if entries else "1970-01-01"
    return latest + "T00:00:00Z"


def build(entries: list[dict], table: dict, pins: dict) -> dict:
    return rc.build_registry(entries, table, pins, generated_at(entries))


def readme_table(registry: dict) -> str:
    lines = [
        "| 模块 | id | 版本 | 分类 | 风险 | 来源 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for m in registry["modules"]:
        origin = "官方 · 内置" if m["builtin"] else ("官方" if m["official"] else "社区")
        lines.append(
            f"| [{m['name']}]({m['source']}) | `{m['id']}` | {m['version']} | {m['category']} | "
            f"{RISK_LABEL[m['risk']]} | {origin} |"
        )
    return "\n".join(lines)


def render_site(registry: dict, registry_sha256: str) -> str:
    modules = []
    for m in registry["modules"]:
        modules.append({
            "id": m["id"], "name": m["name"], "version": m["version"], "kind": m["kind"],
            "category": m["category"], "summary": m["summary"], "description": m.get("description", ""),
            "author": m["author"]["name"], "capabilities": m["capabilities"], "risk": m["risk"],
            "official": m["official"], "builtin": m["builtin"], "source": m["source"],
            "download": m["download"]["url"], "publishedAt": m["publishedAt"],
        })
    data = json.dumps(modules, ensure_ascii=False).replace("</", "<\\/")
    counts = {}
    for m in modules:
        counts[m["category"]] = counts.get(m["category"], 0) + 1
    chips = "".join(
        f'<button class="chip" data-cat="{html.escape(c)}">{html.escape(c)} <span>{n}</span></button>'
        for c, n in sorted(counts.items())
    )
    esc = html.escape
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>anurjs 模块仓库 · 深渊工具</title>
<meta name="description" content="深渊工具（Abyss Tools）anurjs 模块生态的官方注册表：{len(modules)} 个模块，索引经 Ed25519 签名。">
<style>
:root{{color-scheme:light dark;--bg:#0b0d12;--card:#121620;--ink:#e7ebf3;--muted:#98a2b3;--line:#232a38;--acc:#7cc4ff;--l0:#3ddc97;--l1:#ffcf5c;--l2:#ff7a7a;--l3:#c9a0ff}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Noto Sans CJK SC",sans-serif}}
header{{padding:40px 20px 16px;max-width:1040px;margin:0 auto}}
h1{{font-size:28px;margin:0 0 6px}}
p.lead{{color:var(--muted);margin:0 0 14px}}
code{{background:#1b2230;padding:2px 6px;border-radius:6px;font-size:13px}}
nav{{max-width:1040px;margin:0 auto;padding:0 20px 16px;display:flex;flex-wrap:wrap;gap:8px}}
.chip{{background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:999px;padding:6px 12px;cursor:pointer;font-size:13px}}
.chip span{{color:var(--muted);margin-left:4px}}
.chip.active{{border-color:var(--acc);color:var(--acc)}}
main{{max-width:1040px;margin:0 auto;padding:0 20px 60px;display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}}
article{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;display:flex;flex-direction:column;gap:8px}}
h2{{font-size:17px;margin:0;display:flex;align-items:center;gap:8px;flex-wrap:wrap}}
.badge{{font-size:11px;border-radius:6px;padding:2px 7px;border:1px solid var(--line);color:var(--muted)}}
.risk-L0{{color:var(--l0);border-color:var(--l0)}} .risk-L1{{color:var(--l1);border-color:var(--l1)}} .risk-L2{{color:var(--l2);border-color:var(--l2)}} .risk-L3{{color:var(--l3);border-color:var(--l3)}}
.mid{{color:var(--muted);font-size:13px;word-break:break-all}}
.caps{{display:flex;flex-wrap:wrap;gap:4px}}
.caps span{{font-size:11px;background:#1b2230;border-radius:6px;padding:2px 6px;color:var(--muted)}}
a{{color:var(--acc);text-decoration:none}} a:hover{{text-decoration:underline}}
footer{{color:var(--muted);text-align:center;padding:24px;font-size:13px}}
.empty{{grid-column:1/-1;color:var(--muted);text-align:center;padding:40px}}
@media (prefers-color-scheme:light){{:root{{--bg:#f6f7fb;--card:#fff;--ink:#111827;--muted:#5b6472;--line:#e3e6ec}} code,.caps span{{background:#eef1f6}}}}
</style>
</head>
<body>
<header>
<h1>anurjs 模块仓库</h1>
<p class="lead">深渊工具（Abyss Tools）模块生态的官方注册表。索引 <code>registry.json</code> 由 Ed25519（minisign） detached 签名保护，App 端先验签再解析；每个 <code>.anur</code> 包在入库前都经过哈希、作者签名与清单一致性校验。</p>
<p class="lead">在 App 里打开「脚本」→「模块仓库」即可浏览与安装。提交模块见 <a href="https://github.com/{rc.REPO}/blob/main/docs/ADDING_MODULES.md">提交指南</a>，协议见 <a href="https://github.com/{rc.REPO}/blob/main/policy/README.md">发布政策</a>。</p>
</header>
<nav id="chips" aria-label="分类筛选"><button class="chip active" data-cat="">全部 <span>{len(modules)}</span></button>{chips}</nav>
<main id="grid" data-registry-sha256="{registry_sha256}"></main>
<footer>anur-registry-v1 · generatedAt {esc(registry['generatedAt'])} · <a href="https://github.com/{rc.REPO}">GitHub</a> · <a href="https://github.com/{rc.REPO}/blob/main/registry.json">registry.json</a></footer>
<script>
const MODULES={data};
const grid=document.getElementById('grid');
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
function render(cat){{
  const list=MODULES.filter(m=>!cat||m.category===cat);
  grid.innerHTML=list.length?list.map(m=>`<article>
    <h2>${{esc(m.name)}}<span class="badge risk-${{esc(m.risk)}}">${{esc(m.risk)}}</span>${{m.official?'<span class="badge">'+(m.builtin?'官方 · 内置':'官方')+'</span>':'<span class="badge">社区</span>'}}<span class="badge">v${{esc(m.version)}}</span></h2>
    <div class="mid">${{esc(m.summary)}}</div>
    ${{m.description?`<div class="mid">${{esc(m.description)}}</div>`:''}}
    <div class="mid">${{esc(m.author)}} · <code>${{esc(m.id)}}</code> · ${{esc(m.category)}} · ${{esc(m.publishedAt)}}</div>
    <div class="caps">${{m.capabilities.map(c=>`<span>${{esc(c)}}</span>`).join('')}}</div>
    <div><a href="${{esc(m.source)}}" rel="noopener">源码</a> · <a href="${{esc(m.download)}}" rel="noopener">下载 .anur</a></div>
  </article>`).join(''):'<div class="empty">这个分类下还没有模块</div>';
}}
document.getElementById('chips').addEventListener('click',e=>{{
  const b=e.target.closest('.chip');if(!b)return;
  document.querySelectorAll('.chip').forEach(c=>c.classList.toggle('active',c===b));
  render(b.dataset.cat);
}});
render('');
</script>
</body>
</html>
"""


def render_readme(readme: str, registry: dict) -> str:
    if README_START not in readme or README_END not in readme:
        raise rc.RegistryError(f"README.md 缺少标记块 {README_START} … {README_END}")
    head, rest = readme.split(README_START, 1)
    _, tail = rest.split(README_END, 1)
    return head + README_START + "\n" + readme_table(registry) + "\n" + README_END + tail


def main_with(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="生成 registry.json / README 模块表 / 模块目录页")
    ap.add_argument("--check", action="store_true", help="只比对不写入")
    args = ap.parse_args(argv)
    try:
        table = rc.load_capabilities()
        pins = rc.load_pins()
        entries = rc.load_entries()
        errors = []
        seen = set()
        for e in entries:
            errors += rc.validate_entry(e, table, pins)
            if e["id"] in seen:
                errors.append(f"[{e['id']}] 重复登记")
            seen.add(e["id"])
        if errors:
            for line in errors:
                print("::error::" + line)
            return 1
        registry = build(entries, table, pins)
        registry_text = rc.canonical_json(registry)
        digest = rc.sha256_bytes(registry_text.encode("utf-8"))
        products = {
            rc.REGISTRY_PATH: registry_text,
            rc.SITE_PATH: render_site(registry, digest),
            rc.README_PATH: render_readme(rc.README_PATH.read_text(encoding="utf-8"), registry),
        }
    except rc.RegistryError as e:
        print(f"::error::{e}")
        return 1
    drift = []
    for path, text in products.items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current != text:
            drift.append(path.relative_to(rc.ROOT).as_posix())
            if not args.check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
    if drift:
        print(("[build] 已更新：" if not args.check else "::error::派生产物漂移（先运行 python3 tools/build_registry.py）：") + ", ".join(drift))
        return 1 if args.check else 0
    print(f"[build] ✓ registry.json（{len(registry['modules'])} 个模块，sha256 {digest[:12]}…）与派生产物一致")
    return 0


if __name__ == "__main__":
    sys.exit(main_with())
