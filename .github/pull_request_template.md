<!-- PR 的 Registry CI 会下载条目对应的 .anur 做 P1–P4 校验；派生产物（registry.json / README 表 / 目录页）
     必须由 `python3 tools/build_registry.py` 生成后一起提交。 -->

## 变更类型

- [ ] 新增 / 更新模块条目（`entries/`）
- [ ] 注册表契约 / 门禁 / 工作流
- [ ] 文档

## 变更要点

<!-- 做了什么、为什么 -->

## 模块条目（如适用）

- 模块 id 与版本：
- 能力清单与风险等级（由注册表推导）：
- 资产地址（GitHub Release）：

## 自查

- [ ] `python3 -m pytest tests/ -q` 通过
- [ ] `python3 tools/validate_registry.py --schema` 通过
- [ ] 派生产物已由 `build_registry.py` 重新生成并一起提交

🤖 本模板由 abyss-tool 维护者维护。
