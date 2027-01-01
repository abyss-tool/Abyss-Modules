# 变更日志（ChangeLog）

本文件登记**注册表契约**（索引 schema、条目字段、门禁判据、签名与发布流程）的变更；
单个模块的版本变化见 `entries/` 与各模块自己的 Release，不在此登记。
格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，日期用 UTC。

## [1.0.1] - 2027-01-02

### 修复

- 门禁自测 `test_validate_registry_cli_on_repo` 改为与 `Registry CI` 的 PR 语义一致（`--signature-advisory`）：
  此前任何改动索引的 PR 都会先在「单测」步骤红灯（签名只能在合并后重签，`--signature-advisory` 轮不到生效）。
  签名强制仍由 main 推送与 `Publish Official` 的 `--require-signature` 负责；新增 R4 拒绝路径用例
  （`test_check_signature_require_mode_rejects_stale_signature`）。

## [1.0.0] - 2027-01-01

### 新增

- `anur-registry-v1` 索引：`schema` / `registryVersion` / `generatedAt` / `modules[]`，确定性序列化
  （`generatedAt` 取条目 `publishedAt` 最大值，不含墙上时钟），由 `registry.json.minisig`（minisign 兼容
  Ed25519 detached 签名）保护。
- 条目文件 `entries/<id>.json`（`anur-registry-entry-v1`）：id / name / version / kind / category / summary /
  description / author{name,key} / capabilities / minApp / official / builtin / source / homepage / download /
  publishedAt；未知键一律拒绝。
- 风险等级由能力表推导（L0 / L1 / L2，未知标签 L3），能力表 `schema/capabilities.json` 与宿主源码
  （`AnurCapability.kt`，按 `official/sources.lock.json` 锁定提交）比对，漂移即红。
- 官方内置模块同步：`tools/sync_official.py` 按锁定提交取回宿主资产，断言 SHA-256 == 固定哈希表、
  ANUR-1 校验通过、清单 id == 固定表；`tools/publish_official.py` 幂等发布 Release 并读回断言。
- 包校验 P1–P4（`tools/verify_package.py`）：整包哈希 / 字节数、ANUR-1 完整校验、id·version·author.key
  一致（密钥连续性）、capabilities 不得少报。
- 门禁 `tools/validate_registry.py`：R0 Schema、R1 条目、R2 派生产物零漂移（registry.json / README 表 /
  目录页）、R3 能力表 ↔ 宿主、R4 签名（PR 告警、main 强制）、R5 包校验。
- 工作流：`Registry CI`（PR 与 main 推送）、`Publish Official`（官方资产发布 + 索引签名）、`Pages`（模块目录页）。
- 文档：提交指南、发布政策、安全策略。

### 约束

- `abyss.*` 命名空间保留给官方条目；`builtin: true` 只允许官方条目且必须命中固定哈希表。
- 资产只认 GitHub Release 路径（`https://github.com/<owner>/<repo>/releases/download/<tag>/<file>.anur`），包体 ≤ 8 MiB。
