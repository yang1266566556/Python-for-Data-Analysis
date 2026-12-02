# AGENTS.md

给 AI Agent 的项目约定。人类读者请从 [README.md](README.md) 和 [docs/README.md](docs/README.md) 开始。

## 项目性质

Python 数据分析与机器学习学习项目。两类内容，**不要混为一谈**：

| 目录 | 内容 | 是否可改 |
|---|---|---|
| `docs/` | 课件整理：学习笔记、配套脚本、图、文档自检工具 | 可改（本仓库主要产出） |
| `notebooks/` | 个人练习与作业的原始运行记录 | **只读引用，不要修改** |

## 环境

```bash
conda activate pda312        # Python 3.12.13 / sklearn 1.9.0 / pandas 3.0.3
```

`environment.yml` 声明依赖；实际版本以 `python -c "import sklearn;print(sklearn.__version__)"` 为准，不要照配置文件推断。

## 改动前先读

1. [docs/README.md](docs/README.md) —— 目录职责、章节对照、命名与维护约定
2. [docs/机器学习课件代码学习笔记.md](docs/机器学习课件代码学习笔记.md) —— 主笔记，各章结构固定

## 常见任务

**整理课件 PDF / 提取代码 / 补学习笔记** → 先读
[`skills/courseware-code-notes/SKILL.md`](skills/courseware-code-notes/SKILL.md)。
其中包含渲染管线、转录规则、版本坑清单与 token 预算约定。

**新增脚本** → 放 `docs/code/`，命名 `ch<章>_<内容>.py`，文件头写页码与差异说明，
产物写入 `docs/assets/figures/` 与 `docs/output/`。

**改完必做**

```bash
python docs/tools/check_docs.py --verbose     # 链接与锚点，退出码 0 才算过
```

## 硬性约束

- 不改 `notebooks/`、不改课件 PDF
- 不编造运行结果；没跑通就写清楚没跑通
- 结论与课件原文冲突时，说明原因（数据不同 / 版本不同 / 原文有误），不要悄悄改
- 提交信息用中文，说明"改了什么、为什么"
