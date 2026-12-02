# 课程报告交付物

本目录收录《人工智能与机器学习》课程作业的**报告成品**、**构建流水线**与**核验记录**。

## 1. 与其它顶层目录的分工

| 目录 | 职责 | 是否可重建 |
|---|---|---|
| `docs/` | 课件代码整理与学习笔记 | 是（脚本生成图表） |
| `notebooks/` | 练习与作业的**运行记录**、脚本、固定实验结果 | 否（原始运行记录） |
| `reports/` | 报告**成品**（PDF/DOCX）、构建脚本、图表素材、核验记录 | 是（依赖 notebooks 数据） |
| `archive/` | 一次性工程产物留档，不参与日常运行 | — |

报告**不复制**实验数据：`homework1` 的构建脚本直接读取 `notebooks/imbalanced_classification/` 下的固定实验批次，`homework2` 的图表来自 `notebooks/railway_analysis/` 的固定结果。

## 2. 目录索引

| 路径 | 作业 | 成品 |
|---|---|---|
| [homework1_imbalanced_classification/](homework1_imbalanced_classification/README.md) | 第一次：有监督不平衡分类问题求解 | 68 页 DOCX + PDF |
| [homework2_railway/](homework2_railway/README.md) | 第二次：流形学习与空间聚类（铁路网络） | DOCX + PDF |

## 3. 迁移记录

2026-12-02 从 `D:\yangz\大三上\机器学习` 迁入，原则为「交付物 + 构建脚本 + 最终图」，排版检查用的逐页渲染图不迁入：

| 来源 | 去向 | 处理 |
|---|---|---|
| `第一次作业/`（4 个文件） | `homework1_imbalanced_classification/` | 全量迁入 |
| `报告制作/`（92M，282 文件） | `homework1_imbalanced_classification/build/` | 迁入 26 个脚本/清单/封面素材；254 张页面 PNG 与 3 份排版检查 PDF 未迁入 |
| `第二次作业/`（报告与说明） | `homework2_railway/` | 迁入报告、24 篇运行说明、5 组最终图、4 份构建清单 |
| `第二次作业/railway_analysis/scripts/build_final_report.py` | `homework2_railway/build/` | 报告构建脚本，迁入时改为仓库内相对路径 |
| `第二次作业/railway_analysis/scripts/{test_*,probe_*,build_*_notebook,audit_pilot}.py`（26 个） | `notebooks/railway_analysis/scripts/` | 开发与测试工具，此前未迁入，补齐 |
| `第二次作业/railway_analysis/{data,evidence,config,environment,docs,scripts}` | `notebooks/railway_analysis/` | 此前已迁移，逐字节一致，本次不重复 |
| `第二次作业/railway_analysis/reports/qa/`（1283 张，490M） | — | 未迁入，属排版检查中间件 |
| `第二次作业/railway_analysis/figures/assistant_stage1d_quality_*` | — | 未迁入，属 AI 试跑图，报告正文未使用 |
| `代码整理_20261113/` + 3 个 `*_homework_cleanup.py` | `archive/2026-11-13_homework_cleanup/` | 全量留档，结果已落地 |
| `notebooks/railway_stage1c.ipynb` | `notebooks/railway_stage1c.ipynb` | 迁入 |

`第二次作业/railway_analysis/reports/backups/` 下 2 份改版前 DOCX（18M）未迁入，属可再生的中间备份。

## 4. 构建依赖

两份报告的构建脚本共用一套依赖，与 `docs/`、`notebooks/` 的通用环境不同，需单独安装：

```powershell
conda activate pda312
pip install python-docx lxml pandas pillow pypdf pypdfium2
```

`render_*.ps1` 通过 Word COM 导出 PDF，仅 Windows + 本机 Office 可用；无 Word 时只能生成 DOCX，无法自动刷新目录页码。
