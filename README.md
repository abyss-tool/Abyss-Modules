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
| [应用统计](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/app-count) | `abyss.sample.appcount` | 1.0.0 | system | L0 只读 | 官方 · 内置 |
| [应用版本速查](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/app-info) | `abyss.sample.appinfo` | 1.0.0 | system | L0 只读 | 官方 · 内置 |
| [电量播报](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/battery-report) | `abyss.sample.battery` | 1.2.0 | battery | L0 只读 | 官方 · 内置 |
| [电量伪装](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/battery-spoof) | `abyss.sample.batteryspoof` | 1.0.0 | battery | L1 可回滚写入 | 官方 · 内置 |
| [显示密度](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/density) | `abyss.sample.density` | 1.0.0 | system | L1 可回滚写入 | 官方 · 内置 |
| [开发者状态速查](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/dev-state) | `abyss.sample.devstate` | 1.0.1 | dev | L0 只读 | 官方 · 内置 |
| [猜数字](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/guess-number) | `abyss.sample.guess` | 1.0.1 | game | L0 只读 | 官方 · 内置 |
| [提示音与震动试听](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/hint-tone) | `abyss.sample.hinttone` | 1.0.1 | toy | L0 只读 | 官方 · 内置 |
| [临时不息屏](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/keepawake) | `abyss.sample.keepawake` | 1.0.0 | system | L1 可回滚写入 | 官方 · 内置 |
| [连通性检测](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/netcheck) | `abyss.sample.netcheck` | 1.0.0 | network | L0 只读 | 官方 · 内置 |
| [公网 IP 查询](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/net-ip) | `abyss.sample.netip` | 1.0.0 | network | L0 只读 | 官方 · 内置 |
| [通知测试](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/notify-test) | `abyss.sample.notifytest` | 1.0.0 | dev | L0 只读 | 官方 · 内置 |
| [一键提速](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/perf-mode) | `abyss.sample.perfmode` | 1.2.0 | performance | L1 可回滚写入 | 官方 · 内置 |
| [久坐提醒](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/sedentary) | `abyss.sample.sedentary` | 1.0.0 | automation | L0 只读 | 官方 · 内置 |
| [充电常亮](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/stay-on) | `abyss.sample.stayon` | 1.0.0 | battery | L1 可回滚写入 | 官方 · 内置 |
| [音量预设](https://github.com/abyss-tool/Abyss-Tools/tree/main/samples/anur/volume) | `abyss.sample.volume` | 1.0.0 | media | L1 可回滚写入 | 官方 · 内置 |
| [你好模块（示例）](https://github.com/abyss-tool/anur-module-example) | `dev.abysstools.hello` | 0.1.1 | system | L0 只读 | 社区 |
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

## 写一个模块并投稿（全程在 GitHub 上，不需要服务器）

| 步骤 | 去处 |
| --- | --- |
| ① 从模板开始 | [abyss-tool/anur-module-template](https://github.com/abyss-tool/anur-module-template) —— 点 **Use this template** 即得可运行的最小模块 + 发布工作流 |
| ② 看教程 | [docs/WRITE_A_MODULE.md](docs/WRITE_A_MODULE.md)（5 分钟）· 宿主 API 与能力表：[docs/HOST_API.md](docs/HOST_API.md) |
| ③ 发布 | 在你的仓库打标签 `v1.0.0`，模板里的工作流会打包、签名、创建 Release（Secret `ANUR_AUTHOR_SEED`） |
| ④ 投稿 | 打开 [投稿 Issue 表单](https://github.com/abyss-tool/Abyss-Modules/issues/new?template=module-submit.yml) 填写 —— 机器人下载你的包做哈希 / 签名 / 清单 ↔ 条目 / 能力表校验，通过即自动开 PR（结果评论在 Issue 里）；或按 [docs/ADDING_MODULES.md](docs/ADDING_MODULES.md) 手写条目直接提 PR |
| ⑤ 审核 | 维护者按 [发布政策](policy/README.md) 审核合并；索引重签后几分钟内出现在 App「模块仓库」里 |

维护者请看 [审核清单与重签流程](docs/REVIEW_CHECKLIST.md)（机器人已校验什么、人还要看什么、合并后怎么重签）。

规则要点：`capabilities` 是唯一权限来源（只能是能力表里的 24 个标签）；`abyss.*` 前缀保留给官方模块；
`.anur` 必须发布在 GitHub Release；审核只核对「声明与包是否一致、是否违规」，不为模块功能作担保。
字段说明与常见拒绝原因：[docs/ADDING_MODULES.md](docs/ADDING_MODULES.md)。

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
- [abyss-tool/anur-module-template](https://github.com/abyss-tool/anur-module-template) —— 模块模板仓库（Use this template）
- [abyss-tool/anur-module-example](https://github.com/abyss-tool/anur-module-example) —— 从模板生成、已走完整条发布与投稿链路的示例
- [生态主页](https://abyss-tool.github.io/) —— 主程序 / 插件 / 模块的统一入口（每日从索引重新生成）

## 许可

[Ultra-Guru 受限使用许可协议（UGRL）v1.0](LICENSE)。提交到本仓的条目与文档按同一许可授权；
模块包本身的许可由各作者在 `source` 指向的仓库声明。
