# 5 分钟写一个 anurjs 模块

> 面向第一次写模块的人。只需要会一点 JavaScript；全程在 GitHub 上完成，不需要服务器。
> API 细节见 [宿主 API 与能力表](HOST_API.md)，规则见 [发布政策](../policy/README.md)。

整个生态都跑在 GitHub 上：

```
你的仓库（模板仓库一键复制）── Actions 打包签名 ──► 你的 GitHub Release（.anur）
        │                                                   │
        └─ 投稿：Issue 表单（或 PR）──► 本仓库 Action 自动校验 ──► PR ──► 人工审核合并
                                                                      │
                                     宿主 App「脚本 → 模块仓库」◄── 签名索引 registry.json（raw）
```

## 第 0 步：从模板开始

打开 [abyss-tool/anur-module-template](https://github.com/abyss-tool/anur-module-template)，点 **Use this template → Create a new repository**。
你会得到一个能跑的最小模块（一个按钮 + 一条提示）、一个发布工作流，以及这份教程里用到的目录结构：

```
module/
├── manifest.json     清单：id、能力、作者公钥……
├── main.js           入口脚本
├── selftest.js       装完后的只读自检（可选但推荐）
└── icon.png          96×96 图标
```

## 第 1 步：生成你的作者密钥

```bash
python3 anur_tool.py keygen --out ~/.anur/author.seed --name "你的名字"
# 会打印 author.key：ed25519:……，写进 manifest.json 的 author.key
```

`anur_tool.py` 在[宿主仓库](https://github.com/abyss-tool/Abyss-Tools/blob/main/tools/anur_tool.py)（纯标准库）。**seed 只放在两处**：你自己的电脑，以及仓库 Secrets 里的 `ANUR_AUTHOR_SEED`（发布工作流签名用）。不要提交到任何仓库。

## 第 2 步：写清单

```json
{
  "spec": 1,
  "id": "com.yourname.hello",
  "name": "你好模块",
  "version": "0.1.0",
  "kind": "tool",
  "runtime": "rhino",
  "entry": "main.js",
  "capabilities": ["ui.toast", "device.status"],
  "triggers": ["manual"],
  "author": { "name": "你的名字", "key": "ed25519:<你的公钥>" },
  "selftest": "selftest.js"
}
```

`capabilities` 是你**唯一**的权限来源，只能写[能力表](HOST_API.md#3-能力表24-个标签宿主按此裁决)里的标签。
只想弹提示、读电量？`ui.toast` + `device.status`（都是 L0，用户无需任何授权）就够了。
要写系统设置（L1）就必须再加 `autoRevert`（秒）——宿主会在时限后自动恢复。

## 第 3 步：写脚本

```js
// 入口顶层：会话打开时执行一次
anur.ui.render([
  { type: "status", label: "电量", bind: "{level}" },
  { type: "button", label: "打个招呼", action: "hello" }
]);

function readLevel() {
  var s = anur.cap("device.status", {});
  return s && s.levelPercent !== undefined ? s.levelPercent : "?";
}
anur.ui.state({ level: readLevel() + "%" });

anur.action("hello", function () {
  anur.ui.toast("你好，当前电量 " + readLevel() + "%");
  return "done";
});
```

要点：

- `anur.cap(tag, args)` 被拒绝时抛出的是**字符串**，`catch (e)` 里用 `(e && e.message) ? e.message : e` 取原因；
- 一个动作只有 **3 秒**预算，慢事（联网）要拆成多个按钮；
- 用了写状态的能力时，声明 `fallback`，让没有 Shizuku / Root 的用户也能打开会话走演示分支：

```json
"fallback": { "on": "settings.system.write", "do": "degrade" }
```

```js
if (anur.self.degraded) { anur.ui.toast("演示模式：" + anur.self.degradeReason); return "demo"; }
```

## 第 4 步：本地试跑

```bash
python3 anur_tool.py build --dir module --key ~/.anur/author.seed --out dist/hello-0.1.0.anur
python3 anur_tool.py verify --pkg dist/hello-0.1.0.anur
```

把 `.anur` 传到手机，在 App「脚本 → 已安装 → 安装」侧载。模块详情页底部有 **Playground** 可以直接跑片段，
「审计」页能看到每次能力调用的裁决——被拒绝的原因都写在那里。

## 第 5 步：发布到 GitHub Release

在你的仓库 → Settings → Secrets and variables → Actions 里添加 `ANUR_AUTHOR_SEED`（第 1 步的 seed 内容）。
然后打一个标签：

```bash
git tag v0.1.0 && git push origin v0.1.0
```

模板里的发布工作流会：打包 → 校验 → 创建 Release 并上传 `<id>-<版本>.anur`。Release 地址就是投稿要填的下载地址。

## 第 6 步：投稿到模块仓库

两种方式，任选其一：

**A. Issue 表单（推荐，不需要任何令牌）**
打开 [投稿表单](https://github.com/abyss-tool/Abyss-Modules/issues/new?template=module-submit.yml)，按提示填写
（id、版本、Release 地址、SHA-256、字节数、能力……）。机器人会下载你的包做全部校验（哈希 / 签名 / 清单一致性 / 能力表），
通过则把登记分支推到模块仓库并开 PR（仓库未开放「Actions 开 PR」权限时，会在 Issue 里给出对比链接，由维护者点一下开 PR），维护者审核合并；不通过则在 Issue 里告诉你原因，编辑 Issue 即可重新校验。

**B. 直接提 PR**
按 [提交指南](ADDING_MODULES.md) 手写 `entries/<id>.json` 并运行 `python3 tools/build_registry.py`。

合并后索引会重签，几分钟内出现在所有用户的「模块仓库」里。发新版本只需重复第 5、6 步（`id` 与 `author.key` 不变）。

## 接下来

- 想让模块在后台定时跑？`triggers` 加 `interval:30m`，后台只放行 L0 能力；
- 想让卡片可调？在清单里声明 `params`，卡片用 `slider` / `switch` / `select` 绑定；
- 想看看能做什么：[模块目录](https://abyss-tool.github.io/Abyss-Modules/) 里的六个官方模块源码都在宿主仓库的 `samples/anur/`。

有问题到 [讨论区](https://github.com/abyss-tool/Abyss-Modules/discussions) 或按「提交模块时遇到问题」开 Issue。
