# 贡献指南

本仓是 anurjs 模块的官方注册表。两类贡献走不同的路：

## 提交 / 更新一个模块

见 [`docs/ADDING_MODULES.md`](docs/ADDING_MODULES.md)。要点：

1. `.anur` 必须先通过 ANUR-1 自检（`python3 tools/anur_tool.py verify --pkg <file>`）；
2. 资产放在你自己的 GitHub Release 上；
3. `entries/<id>.json` + `python3 tools/build_registry.py` 的派生产物一起提交；
4. PR 的 `Registry CI` 会下载你的包做 P1–P4 校验，全绿后由维护者合并。

## 改动注册表本身（契约 / 门禁 / 工作流）

- 先开 Issue 说明方案（索引字段与判据的改动会影响宿主的解析与白名单，需要与
  [`abyss-tool/Abyss-Tools`](https://github.com/abyss-tool/Abyss-Tools) 同步）；
- 门禁脚本的判据只能收紧或经讨论放宽；改 `tools/` 下的脚本请补 `tests/` 用例（坏输入必须被拒）；
- 提交信息用 Conventional commits + 中文描述：`feat(registry): …` / `fix(gate): …` / `docs: …`。

## 本地验证

```bash
python3 -m pip install pynacl jsonschema pytest
python3 -m pytest tests/ -q
python3 tools/build_registry.py --check
python3 tools/validate_registry.py --schema
```

GitHub Actions 是合并的唯一判决；本地绿灯不构成合并依据。
