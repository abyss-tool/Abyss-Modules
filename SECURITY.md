# 安全策略（Security Policy）

## 举报

- **安全问题**（恶意模块、签名 / 校验绕过、沙箱逃逸）：请用
  [GitHub 私有漏洞报告](https://github.com/abyss-tool/Abyss-Modules/security/advisories/new)，不要公开开 Issue。
- **违反发布政策**的模块：开 Issue 说明模块 id 与原因（见 [`policy/README.md`](policy/README.md)）。

## 信任模型（摘要）

| 层 | 机制 | 失败时的行为 |
| --- | --- | --- |
| 索引 | `registry.json.minisig`（官方 Ed25519，公钥内置于 App） | 签名缺失 / 验不过 → 整个仓库不可用（fail-closed） |
| 包字节 | 条目 `download.sha256` / `sizeBytes` | 不符 → 拒绝安装 |
| 包身份 | ANUR-1 作者签名 + 哈希清单；条目 `author.key` 钉死公钥 | 不符 → 拒绝安装 |
| 运行时 | 宿主能力网关（24 个标签白名单、L1 同意 / L2 逐次确认、自动回滚、Rhino 沙箱） | 未声明 / 未知标签 → 拒绝 |

## 支持范围

注册表随宿主 App 版本演进；只对 `registryVersion` 当前大版本的条目做校验。宿主自身的安全问题请到
[abyss-tool/Abyss-Tools · SECURITY](https://github.com/abyss-tool/Abyss-Tools/blob/main/docs/SECURITY.md) 举报。
