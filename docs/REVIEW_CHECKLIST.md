# 维护者审核清单（投稿 PR / 举报 / 下架）

机器人只做机械校验（整包哈希、作者签名、清单 ↔ 条目、能力表、版本连续性）。下面是人要看的部分。

## 1. 审核一篇投稿 PR

PR 来源有两种：机器人自动开的（分支 `submission/<id>-v<version>`，正文带「投稿 Issue：#N」），
或作者按 [提交指南](ADDING_MODULES.md) 手写的。两种都走同一张清单。

| # | 看什么 | 怎么看 |
| --- | --- | --- |
| 1 | 源码公开且与包对应 | 打开条目的 `source`：仓库是公开的；能找到对应标签 `v<version>`；`manifest.json` 的 `id` / `version` / `author.key` 与条目一致 |
| 2 | 能力声明与脚本一致 | 粗读 `main.js` / 动作脚本 / 自检：每个 `anur.cap("…")` 与 `anur.http.get` / `anur.notify` 的标签都在条目 `capabilities` 里；没有声明用不到的能力（多报不是错，但可以问一句为什么） |
| 3 | 风险等级说得清 | L1 / L2 条目的说明里要写明「改什么、多久恢复」；没有 `autoRevert` 的写能力条目会被门禁拒绝，但措辞误导要人看 |
| 4 | 文案如实 | `summary` / `description` 不夸大、不冒充官方；`abyss.` 前缀只给官方模块 |
| 5 | 不违反政策 | 对照 [发布政策 §2](../policy/README.md)：没有夹带无关特权、没有混淆视听的名字 / 图标、没有把下载地址指向非 GitHub Release |
| 6 | 作者公钥连续 | 同一 `id` 的投稿，`author.key` 必须与已登记条目相同（机器人已校验；手写 PR 要自己看） |
| 7 | 机器校验真的跑过 | 机器人 PR 的正文里有校验输出；手写 PR 看 Registry CI。机器人开的 PR 不触发 CI，需要时对分支手动运行（合并前为 advisory 模式） |

全部满足 → 合并（squash）。不满足 → 在 PR 里写明原因并关闭；需要作者补充 → 在投稿 Issue 里留言。

## 2. 合并之后（索引重签）

索引任何改动都要重签，否则 App 会拒绝整份索引（fail-closed）。签名钥只在宿主仓库的 Secrets 里：

1. 在 `abyss-tool/Abyss-Tools` 运行 **Sign Anur Registry**（workflow_dispatch，`registry_ref` 填本仓 main 的提交哈希）；
2. 下载产物 `anur-registry-signature`，确认其中的 `registry.json` 与本仓 main 的字节一致，把 `registry.json.minisig` 提交到本仓 main；
3. 等本仓 main 的 Registry CI（严格模式）变绿；
4. 运行 **Publish Official** 发布官方模块资产；合并机器人 PR 后，`close-issue` 作业会自动关闭投稿 Issue 并删除分支。

## 3. 举报与下架

1. 举报 Issue（`moderation` 标签）→ 按 [发布政策 §4](../policy/README.md) 核实；
2. 下架：删除 `entries/<id>.json`，重建派生产物（`python3 tools/build_registry.py && python3 tools/build_docs.py`），提 PR 合并后按 §2 重签；
3. 在举报 Issue 里写明处理结果（不公开细节的可只写结论）。
