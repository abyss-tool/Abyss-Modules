# 提交模块（Adding a module）

本指南面向模块作者：怎样把一个 `.anur` 模块登记进 anurjs 注册表，让它在 App 的「脚本 → 模块仓库」里出现。
规范正文（包格式 / 清单 / 能力标签）在宿主仓库：
[DC-022 · ANUR-1 模块包与宿主数据契约](https://github.com/abyss-tool/Abyss-Tools/blob/main/docs/abyss-specs/07-数据契约/DC-022-anur-1模块包与宿主数据契约.md) ·
[FEAT-048 · anurjs 模块生态](https://github.com/abyss-tool/Abyss-Tools/blob/main/docs/abyss-specs/05-新增能力/FEAT-048-anurjs模块生态.md)。

## 三步上架

### 1. 打包并签名

```bash
# 一、生成作者密钥（只做一次；seed 文件自己保管，绝不提交到任何仓库）
python3 tools/anur_tool.py keygen --out ~/.anur/author.seed --name "你的名字"
#    会同时打印 author.key（ed25519:…），写进清单的 author.key

# 二、按 ANUR-1 写模块目录：manifest.json（首条目）/ main.js / icon.png …
python3 tools/anur_tool.py build --dir my-module --key ~/.anur/author.seed --out my-module-1.0.0.anur
python3 tools/anur_tool.py verify --pkg my-module-1.0.0.anur
```

### 2. 发布到你自己的 GitHub Release

在你的仓库建一个 Release（例如 tag `v1.0.0`），把 `my-module-1.0.0.anur` 作为资产上传。
资产地址必须是这个形态（注册表与 App 只认 GitHub Release 路径）：

```text
https://github.com/<owner>/<repo>/releases/download/<tag>/<file>.anur
```

取整包 SHA-256 与字节数（Linux / macOS）：`sha256sum my-module-1.0.0.anur && stat -f%z my-module-1.0.0.anur`。

### 3. 向本仓提 PR

新建 `entries/<模块 id>.json`（文件名 = 清单里的 `id`）：

```json
{
  "id": "com.example.battery-dog",
  "name": "电量看门狗",
  "version": "1.0.0",
  "kind": "tool",
  "category": "battery",
  "summary": "电量低于阈值时发一条提醒通知",
  "description": "可选：更长的说明，最多 600 字。",
  "author": { "name": "你的名字", "key": "ed25519:<43 位 Base64>" },
  "capabilities": ["device.status", "ui.notify"],
  "minApp": "0.12.80",
  "official": false,
  "builtin": false,
  "source": "https://github.com/<owner>/<repo>",
  "publishedAt": "2027-01-01",
  "download": {
    "url": "https://github.com/<owner>/<repo>/releases/download/v1.0.0/my-module-1.0.0.anur",
    "sha256": "<64 位小写十六进制>",
    "sizeBytes": 4096
  }
}
```

然后生成派生产物并提交：

```bash
python3 tools/build_registry.py     # 更新 registry.json / README 模块表 / 目录页
git add entries/ registry.json README.md docs/index.html
```

## 字段说明

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `id` | ✓ | 与包内清单 `id` 逐字相等；反向域名写法，小写字母 / 数字 / `_` / `.`，3–255 位 |
| `name` | ✓ | 1–40 字 |
| `version` | ✓ | 语义化版本，与包内清单一致 |
| `kind` | ✓ | `tool` / `toy` / `game` |
| `category` | ✓ | `system` `performance` `battery` `network` `media` `automation` `data` `dev` `toy` `game` |
| `summary` | ✓ | 1–120 字，列表页一行 |
| `description` | | 最多 600 字，详情说明 |
| `author` | ✓ | `name` 1–40 字；`key` 是签包的 Ed25519 公钥（`ed25519:` + 43 位 Base64） |
| `capabilities` | ✓ | 必须包含包内清单声明的全部能力；每个标签都要是宿主认识的 24 个之一（见 `schema/capabilities.json`） |
| `minApp` | ✓ | 能运行该模块的最低宿主版本；低于它的 App 不会显示这个模块 |
| `official` / `builtin` | ✓ | 社区作者两个都填 `false`（`official` 只由维护者在本仓发布时使用） |
| `source` | ✓ | https 源码页面 |
| `homepage` | | https 主页 |
| `download` | 社区必填 | `url` / `sha256` / `sizeBytes`；官方条目由固定表推导，可省略 |
| `publishedAt` | ✓ | 该版本首次发布日期 `YYYY-MM-DD` |

条目的 JSON Schema：[`schema/anur-registry-entry-v1.schema.json`](../schema/anur-registry-entry-v1.schema.json)。
注册表不认的键一律拒绝（不会被静默忽略）。

## CI 会检查什么

`Registry CI` 对每个 PR 做：

1. **Schema 与词法**：字段齐全、键白名单、正则规则；
2. **能力表**：标签必须存在于宿主能力表，并与宿主源码（按 `official/sources.lock.json` 锁定提交）一致；
3. **派生产物零漂移**：`registry.json`、README 模块表、目录页必须等于 `build_registry.py` 的输出；
4. **包校验（P1–P4）**：下载你的 `.anur` ——
   - P1 整包 SHA-256 与字节数等于条目声明；
   - P2 ANUR-1 完整校验通过（ZIP 结构 / 哈希清单 / 作者签名）；
   - P3 包内清单的 `id` / `version` / `author.key` 与条目逐字相等；
   - P4 包内清单的 `capabilities` 全部出现在条目里。

## 常见拒绝原因

| 提示 | 处理 |
| --- | --- |
| `能力标签「x.y」宿主不认识` | 用 `schema/capabilities.json` 里的标签，或等宿主支持后再提交 |
| `download.url 必须是 GitHub Release 资产路径` | 资产放在 GitHub Release 上，路径不要带查询串 |
| `P1 整包 SHA-256 不符` | 重新计算已上传资产的哈希（上传后不要替换文件；替换 = 新版本） |
| `P3 包内作者公钥与条目 author.key 不一致` | 条目里写**签包**用的那把公钥 |
| `派生产物漂移` | 运行 `python3 tools/build_registry.py` 并把生成文件一起提交 |
| `download.sizeBytes 须在 1~8388608 之间` | 包体上限 8 MiB（宿主安装链同样拒收更大的包） |

## 发新版本

1. 升级清单 `version`，重新打包、发布新的 Release 资产；
2. 更新条目的 `version` / `download` / `publishedAt`（`id` 与 `author.key` 不变）；
3. `build_registry.py` → PR。App 端对已安装旧版本的用户显示「可更新」。

**不要**替换已发布 Release 里的同名资产：App 与注册表都按哈希核对字节，替换会让旧条目对不上号。

## 审核与下架

见 [policy/README.md](../policy/README.md)。简要：能力声明必须与实际行为一致；不得夹带与声明无关的特权操作、
混淆代码或冒充他人模块；维护者可先行下架再讨论。
