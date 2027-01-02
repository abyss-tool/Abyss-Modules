# 宿主 API 与能力表（anurjs v1）

> 面向模块作者。规范正文在宿主仓库：[FEAT-048 · anurjs 模块生态](https://github.com/abyss-tool/Abyss-Tools/blob/main/docs/abyss-specs/05-新增能力/FEAT-048-anurjs模块生态.md) ·
> [DC-022 · ANUR-1 模块包与宿主数据契约](https://github.com/abyss-tool/Abyss-Tools/blob/main/docs/abyss-specs/07-数据契约/DC-022-anur-1模块包与宿主数据契约.md) ·
> [SEC-012 · 安全模型](https://github.com/abyss-tool/Abyss-Tools/blob/main/docs/abyss-specs/06-平台与安全/SEC-012-anurjs模块生态安全模型.md)。
> 本页是「能直接照着写」的速查；与规范冲突时以规范为准。能力表由 `tools/build_docs.py` 从 `schema/capabilities.json` 生成（CI 零漂移）。

## 1. 模块是什么

一个 `.anur` 包 = 纯 ZIP（注释 `ANUR/1`）里的 `manifest.json` + 脚本 + 图标，用 **Rhino 1.8.1** 在宿主托管的沙箱里运行。
模块不能直接碰系统：每件事都要通过 `anur.cap(tag, args)` 向宿主申请，宿主按清单里**声明过的能力**裁决。
没有声明的能力一律拒绝；清单里不能写 `*`。

## 2. 清单 `manifest.json`

```json
{
  "spec": 1,
  "id": "com.yourname.yourmodule",
  "name": "你的模块",
  "version": "1.0.0",
  "kind": "tool",
  "runtime": "rhino",
  "entry": "main.js",
  "capabilities": ["ui.toast", "settings.global.read"],
  "triggers": ["manual"],
  "author": { "name": "你的名字", "key": "ed25519:<43 位 Base64>" }
}
```

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `spec` | ✓ | 恒为 `1` |
| `id` | ✓ | 小写字母 / 数字 / `_` / `.`，3–255 位，建议反向域名；**`abyss.` 前缀保留给官方模块** |
| `name` / `version` / `kind` | ✓ | `kind` ∈ `tool` / `toy` / `game`；`version` 语义化 |
| `runtime` / `entry` | ✓ | `rhino`；入口脚本路径 |
| `capabilities` | ✓ | **唯一权限来源**，只能是下文能力表里的 24 个标签 |
| `triggers` | ✓ | 必含 `manual`；可选 `interval:<n>[smhd]`（清单 ≥60s，宿主后台调度下限 15 分钟）/ `broadcast:ACTION[:category]` / `boot` |
| `author` | ✓ | `key` 是签包用的 Ed25519 公钥（`anur_tool.py keygen` 产出） |
| `autoRevert` | 写状态时必填 | 写系统状态多少秒后自动恢复（秒） |
| `params` | 可选 | 卡片可调参数：`int`（min/max/step）/ `enum`（values）/ `bool` |
| `instances` | 可选 | ≤8 组参数预设，详情页一键套用 |
| `faces` | 可选 | `session` 恰一个、`action` ≤4 |
| `fallback` | 可选 | `{ "on": "<能力>", "do": "degrade" }`：该能力不可用时仍打开会话，脚本读到降级标记改走演示分支 |
| `selftest` | 可选 | 自检脚本：装完即在只读沙箱里跑一遍 |
| `ui.card` | 可选 | 卡片 DSL（见 §5）；不写则由入口 `anur.ui.render()` 渲染 |

## 3. 能力表（24 个标签；宿主按此裁决）

风险等级：**L0 只读或只影响本应用界面**；**L1 写系统状态**（用户装后同意一次，到点自动回滚）；**L2 敏感**（每次执行都确认）。
后台运行（间隔 / 广播 / 开机触发）与自检**只放行 L0**。

<!-- anur-docs:capabilities-start -->
<!-- 由 tools/build_docs.py 生成，勿手改 -->
| 能力标签 | 风险 | 说明 |
| --- | --- | --- |
| `bus.emit` | L0 | 向总线发一条消息 |
| `bus.subscribe` | L0 | 订阅总线事件 |
| `device.status` | L0 | 读电量与供电状态 |
| `display.brightness.read` | L0 | 读屏幕亮度 |
| `media.tone` | L0 | 播放一个提示音 |
| `net.fetch` | L0 | 发起一次 HTTPS GET 请求 |
| `pkg.info` | L0 | 查应用是否安装与版本 |
| `pkg.list` | L0 | 列出已安装应用 |
| `settings.global.read` | L0 | 读 global 设置 |
| `settings.secure.read` | L0 | 读 secure 设置 |
| `settings.system.read` | L0 | 读 system 设置 |
| `ui.haptic` | L0 | 让设备震一下 |
| `ui.notify` | L0 | 发一条通知 |
| `ui.open` | L0 | 打开链接或应用 |
| `ui.toast` | L0 | 弹一条短提示 |
| `device.battery` | L1 | 伪装电量状态 |
| `display.density` | L1 | 改显示密度（DPI） |
| `media.volume` | L1 | 设一路音量 |
| `pkg.freeze` | L1 | 冻结一个应用（挂起） |
| `settings.global.write` | L1 | 写 global 设置 |
| `settings.secure.write` | L1 | 写 secure 设置 |
| `settings.system.write` | L1 | 写 system 设置 |
| `display.size` | L2 | 改显示分辨率 |
| `pkg.hide` | L2 | 隐藏一个应用 |

共 L0 × 15、L1 × 7、L2 × 2。

<!-- anur-docs:capabilities-end -->

## 4. 宿主对象 `anur`

脚本顶层可直接使用 `anur`。所有能力调用都是同步的；被网关拒绝时抛出的是**字符串**（不是 `Error`），`catch (e)` 里请同时兼容两种形态：

```js
try {
  anur.cap("net.fetch", { url: "https://example.com/", maxBytes: 512 });
} catch (e) {
  var reason = (e && e.message) ? e.message : e;   // 字符串或 Error 都取到原因
}
```

| API | 说明 |
| --- | --- |
| `anur.cap(tag, args)` | 调用一项能力；参数按能力表（例如 `settings.global.read` 要 `{ key }`，`media.volume` 要 `{ stream, level }`） |
| `anur.action(name, function (a) { … })` | 注册一个动作，卡片按钮 / 动作条触发；返回值显示在动作区 |
| `anur.ui.render(items)` | 重渲卡片（卡片 DSL 数组） |
| `anur.ui.state(obj)` | 设置卡片 `bind` 模板引用的状态变量 |
| `anur.ui.toast(text)` | 短提示 |
| `anur.notify(title, text)` | 系统通知（需要 `ui.notify`） |
| `anur.log(text)` | 写宿主日志 |
| `anur.on(event, handler)` / `anur.emit(event, payload)` | 总线：订阅 / 发布（需要 `bus.subscribe` / `bus.emit`）；事件全名 `<模块 id>:<短名>` |
| `anur.store.get(key)` / `set(key, value)` / `del(key)` | 模块自己的键值存储（≤64 键，值 ≤4 KiB；卸载时清除） |
| `anur.http.get(url)` | HTTPS GET（需要 `net.fetch`）；v1 只支持 GET |
| `anur.self.id` / `.version` / `.face` | 模块 id、版本、当前入口 |
| `anur.self.params` | 当前入口已保存的参数（`select` / `slider` / `switch` 回写后的值） |
| `anur.self.degraded` / `.missing` / `.degradeReason` | 降级标记：能力不可用时为 `true`、缺的标签、人话原因 |

### 运行预算

指令预算 10M（超限直接终止，JS 的 `catch / finally` 拦不住）；**动作 3 秒**、自检 5 秒、单次能力调用 8 秒。
因此一个动作里不要串行做多件慢事（例如联网探测多个站点——分成多个按钮）。

## 5. 卡片 DSL（十种控件）

`{ "type": "status" | "slider" | "switch" | "select" | "button" | "row" | "divider" | "note" | "progress" | "text", … }`

- `status` / `progress` / `text` 用 `bind: "{变量}"` 绑定 `anur.ui.state()` 设置的值；
- `slider` / `switch` / `select` 用 `param` 绑定清单 `params`，用户改动会按清单校验后保存并重开会话（`anur.self.params` 随之更新）；
- `button` 用 `action` 指向 `anur.action()` 注册过的动作；
- `row` 可把多个控件并排（里面不能再嵌 `row`）；不认识的控件类型会导致**拒装**。

## 6. 受保护的东西

- 这些设置键不可写：`adb_enabled`、`adb_wifi_enabled`、`development_settings_enabled`、`package_verifier_enable`、`accessibility_enabled`、`enabled_accessibility_services`、`always_on_vpn_*`、`low_power` 等（宿主维护的受保护清单）；
- 系统核心应用（`com.android.*`、`com.google.android.*`）、桌面与宿主自身不能被冻结 / 隐藏；
- 网络只接受 `https://` 链接（`http://` 直接拒绝）；
- 包体 ≤ 8 MiB，包内图片 ≤ 256 KiB 且边长 ≤ 4096。

## 7. 调试与打包

```bash
# 生成作者密钥（只做一次；seed 自己保管，绝不提交）
python3 anur_tool.py keygen --out ~/.anur/author.seed --name "你的名字"
# 打包 + 校验
python3 anur_tool.py build --dir module --key ~/.anur/author.seed --out dist/yourmodule-1.0.0.anur
python3 anur_tool.py verify --pkg dist/yourmodule-1.0.0.anur
```

在 App 里用「脚本 → 已安装 → 安装」侧载 `.anur` 调试；模块详情页有 Playground 可直接跑片段，
审计页能看到每次能力调用的裁决与原因（被拒绝的原因都写在那里）。
