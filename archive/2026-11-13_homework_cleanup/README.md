# 2026-11-13 作业入口整理工程（归档）

## 1. 这是什么

2026-11-13 把第一次作业的 7 份 `homework*.ipynb` 与 8 个专题 Python 脚本改成「Notebook 阅读入口 + 公共初始化」结构的一次性工程记录。**结果早已落地**，本目录只作留档与追溯，不参与日常运行。

改动内容：修改 15 个现有文件，新增 `common.py`、`README.md`、`requirements.txt` 与作业级 `.gitignore`，共 19 个文件。目录结构未移动，旧入口、R 脚本、原始数据保留。

## 2. 已落地的证据

`代码整理_20261113/staged/` 下的 19 个文件与 `notebooks/` 当前文件**逐字节相同**（已抽查 `homework1.ipynb`、`imbalanced_classification/common.py`、`q1_initialization.py`），对应提交 `f3fbdea 整理不平衡分类作业入口、公共初始化和复现说明`。

## 3. 三段脚本

| 脚本 | 作用 |
|---|---|
| `prepare_homework_cleanup.py` | 生成 `代码整理_20261113/plan.json` 与 `staged/` 候选文件 |
| `verify_homework_cleanup.py` | 校验：7 份 Notebook 的输出/元数据/非初始化代码不变、9 个 py 语法通过、7 个初始化单元在阻止写目录的条件下可执行、目录导入与环境数据哈希一致 |
| `apply_homework_cleanup.py` | 按 `plan.json` 的 19 文件白名单落地，落地前逐项比对 `protected_hashes`，任一文件在检查后变化即中止 |

`代码整理_20261113/` 内的 `applied.json` 记录实际落地清单，`validation.json` 记录校验结论，`自行提交推送.md` 是当时准备给用户自行执行的 git 命令。

## 4. 注意事项

1. **路径硬编码**。三个脚本中的 `REPO = Path(r'D:\Python for Data Analysis')` 写死了仓库位置，仓库换路径或换机器后不能直接重跑。
2. **不要重跑 `apply_*.py`**。它对 `plan['new']` 有「目标已存在即停止」的断言，重跑只会中止；如需再次整理，应重新跑 `prepare` 生成新 plan。
3. **备份是旧版**。`代码整理_20261113/原文件备份_20261113_151816/` 保存改动前的 15 个文件，与当前 `notebooks/` 不同，仅用于对比回滚。
4. **当时未执行 git 操作**。`git add`/`commit`/`push` 均由用户自行完成，`自行提交推送.md` 保留原始指令与目标远端（`gitee.com/yangzaizzz/python-for-data-analysis`）。
