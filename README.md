# Abyss-Modules · anurjs 模块仓库

[![Registry CI](https://github.com/abyss-tool/Abyss-Modules/actions/workflows/ci.yml/badge.svg)](https://github.com/abyss-tool/Abyss-Modules/actions/workflows/ci.yml)
[![模块目录](https://img.shields.io/badge/模块目录-GitHub%20Pages-7cc4ff)](https://abyss-tool.github.io/Abyss-Modules/)
[![索引签名](https://img.shields.io/badge/registry.json-Ed25519%20签名-3ddc97)](registry.json.minisig)

> 深渊工具（[Abyss Tools](https://github.com/abyss-tool/Abyss-Tools)）anurjs 模块生态的**官方仓库与注册表**，
> 对标 MCP 官方的 [registry](https://github.com/modelcontextprotocol/registry) + [servers](https://github.com/modelcontextprotocol/servers)：
> 一份经签名的索引（[`registry.json`](registry.json)）列出全部可安装模块，官方模块的包发布在本仓的 Releases，
> 社区模块通过 PR 登记自己的 Release 资产。App 的「脚本 → 模块仓库」只读这份索引。

## 它解决什么

| 之前 | 现在 |
| --- | --- |
| 模块只能靠文件选择器侧载、「打开方式」或随 APK 内置的两个示例 | 在 App 里浏览、搜索、一键安装 / 升级 |
| 不知道模块是否可信、是否适配当前宿主 | 每条条目带能力清单与风险等级、`minApp` 门槛、作者公钥；索引经官方钥签名 |
| 作者没有分发渠道 | 把 `.anur` 发到自己仓库的 Release，再向本仓提一个条目文件 |

## 模块总览

<!-- anur-registry:modules-start -->
| 模块 | id | 版本 | 分类 | 风险 | 来源 |
| --- | --- | --- | --- | --- | --- |
| [电量播报](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/battery-report) | `abyss.sample.battery` | 1.2.0 | battery | L0 只读 | 官方 · 内置 |
| [电量伪装](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/battery-spoof) | `abyss.sample.batteryspoof` | 1.0.0 | battery | L1 可回滚写入 | 官方 · 内置 |
| [临时不息屏](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/keepawake) | `abyss.sample.keepawake` | 1.0.0 | system | L1 可回滚写入 | 官方 · 内置 |
| [连通性检测](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/netcheck) | `abyss.sample.netcheck` | 1.0.0 | network | L0 只读 | 官方 · 内置 |
| [一键提速](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/perf-mode) | `abyss.sample.perfmode` | 1.2.0 | performance | L1 可回滚写入 | 官方 · 内置 |
| [音量预设](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/volume) | `abyss.sample.volume` | 1.0.0 | media | L1 可回滚写入 | 官方 · 内置 |
<!-- anur-registry:modules-end -->

> 表格由 `python3 tools/build_registry.py` 从 `entries/` 生成（门禁核对零漂移）。完整的分类目录与筛选见 [模块目录页](https://abyss-tool.github.io/Abyss-Modules/)。

## 信任链（fail-closed，逐层可验证）

```text
registry.json ──(Ed25519 minisig · registry.json.minisig)──▶ App 先验签再解析
      │  每条：download.sha256 / author.key / capabilities / minApp
      ▼
.anur 包 ──(整包 SHA-256 == 条目)──▶ ANUR-1 安装链：ZIP 结构 → 哈希清单 → 作者签名 → 信任裁决
```

1. **索引签名**：`registry.json.minisig` 由官方发布钥签名（私钥只在 GitHub Actions secrets
   `RELEASE_SIGNING_KEY`，公钥内置于 App 的 `ChannelSignatureVerifier.TRUSTED_KEYS`）。签名缺失或验不过，
   App 把整个仓库当作不可用，而不是「拉到什么用什么」。
2. **字节一致**：下载回来的包先比对 SHA-256 与字节数，再进入与侧载完全相同的安装链（固定哈希表 → 作者签名）。
3. **密钥连续性**：同一个 `id` 的后续版本必须沿用同一把作者公钥；入库校验（P3）与 App 下载校验都会拒绝换钥的包。
4. **官方内置模块**：随 APK 分发的示例按「内置固定哈希表」信任。本仓按 [`official/sources.lock.json`](official/sources.lock.json)
   锁定的宿主提交取回同一份字节，断言哈希与固定表一致后才上架 —— 仓库下发的就是 APK 里的那份。
5. **入库门禁**（`tools/validate_registry.py`）：词法与 JSON Schema、能力标签必须是宿主认识的 24 个之一、
   资产只认 GitHub Release 路径、条目 ↔ 包逐项一致（`verify_package.py` P1–P4）、能力表 ↔ 宿主源码一致。

## 提交一个模块

1. 按 [ANUR-1 规范](https://github.com/abyss-tool/Abyss-Tools/blob/main/docs/abyss-specs/07-%E6%95%B0%E6%8D%AE%E5%A5%91%E7%BA%A6/DC-022-anur-1%E6%A8%A1%E5%9D%97%E5%8C%85%E4%B8%8E%E5%AE%BF%E4%B8%BB%E6%95%B0%E6%8D%AE%E5%A5%91%E7%BA%A6.md)
   写模块，用 [`anur_tool.py`](tools/anur_tool.py) `keygen` / `build` 打包并签名（私钥自己保管，永不提交）。
2. 在**你自己的** GitHub 仓库建一个 Release，把 `.anur` 作为资产上传。
3. 在 `entries/` 新增 `<模块 id>.json`（字段见 [`docs/ADDING_MODULES.md`](docs/ADDING_MODULES.md)），运行
   `python3 tools/build_registry.py`，提 PR。
4. CI 会下载你的包做 P1–P4 校验并核对派生产物；全绿后由维护者合并。App 端在索引缓存过期后即可看到。

细节、字段说明与常见拒绝原因：[docs/ADDING_MODULES.md](docs/ADDING_MODULES.md)。发布政策与下架流程：[policy/README.md](policy/README.md)。

## 仓库布局

```text
registry.json              注册表索引（anur-registry-v1，确定性生成，客户端唯一读取点）
registry.json.minisig      索引的 detached 签名
entries/<id>.json          每个模块一条登记（官方 / 社区同构）
official/
  sources.lock.json        内置官方模块的宿主提交锁（事实源 = Abyss-Tools）
  pins.json                内置固定哈希表镜像（由 tools/sync_official.py 生成）
  registry.pubkey          索引签名公钥（与宿主内置公钥同源）
schema/                    JSON Schema（索引 / 条目）与宿主能力表镜像
tools/                     构建 / 校验 / 发布 / 签名脚本（纯标准库 + pynacl）
tests/                     门禁脚本自身的单测（坏输入必须被拒）
docs/                      提交指南 + GitHub Pages 模块目录（docs/index.html 为生成物）
policy/                    发布政策、审核与下架
```

## 本地开发

```bash
python3 -m pip install pynacl jsonschema pytest   # 验签 / Schema / 单测
python3 tools/build_registry.py                   # 由 entries/ 生成 registry.json、README 表、目录页
python3 tools/validate_registry.py --verify-packages --cross-check --token <PAT>
python3 -m pytest tests/ -q
```

GitHub Actions 是唯一的合并判决：PR 与 push 都跑 [Registry CI](.github/workflows/ci.yml)（语法编译 → 单测 → 门禁 →
包校验 → 能力表比对 → 派生产物零漂移）。官方模块的 Release 由 [Publish Official](.github/workflows/release.yml) 发布。

## 相关仓库

- [abyss-tool/Abyss-Tools](https://github.com/abyss-tool/Abyss-Tools) —— 宿主 App（`:core:anur` 运行时与安装链、`samples/anur` 内置示例源码）
- [abyss-tool/Abyss-Plugins](https://github.com/abyss-tool/Abyss-Plugins) —— 插件中心（APK 插件索引，与本仓平行的另一条生态线）
- [abyss-tool/Abyss-Tools-Release](https://github.com/abyss-tool/Abyss-Tools-Release) —— App 发布仓

## 许可

[Ultra-Guru 受限使用许可协议（UGRL）v1.0](LICENSE)。提交到本仓的条目与文档按同一许可授权；
模块包本身的许可由各作者在 `source` 指向的仓库声明。
