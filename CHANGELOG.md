# 变更日志（ChangeLog）

本文件登记**注册表契约**（索引 schema、条目字段、门禁判据、签名与发布流程）的变更；
单个模块的版本变化见 `entries/` 与各模块自己的 Release，不在此登记。
格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，日期用 UTC。

## [1.0.3] - 2027-01-02

### 变更

- 投稿机器人在仓库勾选「Allow GitHub Actions to create and approve pull requests」后直接开 PR
  （未勾选时仍回退为推送分支 + 对比链接）；已用真实投稿（Issue #11 → PR #12）验证。
- `Registry CI` 的签名模式：只有 main 的推送用 `--require-signature`，PR 与手动触发的运行用 `--signature-advisory`
  （机器人开出的 PR 不触发 CI，维护者手动运行时不再因未重签而先红）。

### 新增

- 维护者审核清单与重签流程 `docs/REVIEW_CHECKLIST.md`；Dependabot 每周检查 GitHub Actions 版本。

## [1.0.2] - 2027-01-02

### 新增

- 可复用的作者发布工作流 `.github/workflows/author-release.yml`（`workflow_call`）：模块仓库打标签即打包、
  校验、创建 Release 并上传 `.anur`；模板仓库 [abyss-tool/anur-module-template](https://github.com/abyss-tool/anur-module-template) 默认接入。
- Issue 投稿表单 `.github/ISSUE_TEMPLATE/module-submit.yml` 与投稿机器人 `submit-bot.yml` / `tools/submit_bot.py`：
  作者不需要任何令牌，机器人下载 Release 资产做哈希 / 作者签名 / 清单 ↔ 条目 / 能力表核对，结果评论回 Issue。

### 变更

- 投稿机器人在仓库未勾选「Allow GitHub Actions to create and approve pull requests」时不再失败：
  照常把登记分支推到本仓，并在 Issue 里给出对比链接由维护者一键开 PR；PR 合并后自动关闭对应投稿 Issue 并删除分支。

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
