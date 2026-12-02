# 第二次作业：流形学习与空间聚类（铁路网络）

## 1. 交付物

| 文件 | 说明 |
|---|---|
| `第二次作业_铁路网络降维与聚类分析_刘阳_20261114.docx` | 报告成品 |
| `第二次作业_铁路网络降维与聚类分析_刘阳2024901637.pdf` | 提交版 PDF |
| `作业二 流形学习与空间聚类.docx` | 题目原始要求 |

## 2. 目录

| 路径 | 内容 |
|---|---|
| `build/build_final_report.py` | 报告构建脚本（604 行）：从固定实验批次与 `figures/` 生成 DOCX，并写出构建清单；以第一次作业的封面为模板 |
| `figures/` | 5 组最终分析图（R 生成，含 PDF/PNG、绘图脚本与 provenance 记录），共 23M |
| `build_manifests/` | 报告构建与核验记录：`report_build_manifest.json`、`report_final_verification.json`、两次版式修订清单、`nodes_34_final_with_geographic_reference.csv` |
| `运行说明/` | 24 篇分阶段运行说明（采集、补采、矩阵核验、参数比较、聚类稳定性等），按「核心代码 1—35」编号组织，每篇可独立运行 |

`figures/` 各组对应关系：

| 目录 | 内容 |
|---|---|
| `final_problem1_20261114/` | 问题 1：34 节点有向图、算法对比、有限时间分布、惩罚权重敏感性 |
| `stage2_baseline_20261114/` | 问题 2：三算法基线 |
| `stage2_parameters_20261114/` | 问题 2：参数扫描与种子稳定性 |
| `stage2_geography_20261114/` | 问题 2：地理参考与相似变换对照 |
| `stage3_clustering_20261114/` | 问题 3：三种聚类与表示稳定性 |

## 3. 复现

```powershell
conda activate pda312
pip install python-docx lxml pandas pillow
cd "D:\Python for Data Analysis\reports\homework2_railway\build"
python build_final_report.py
```

脚本会读取 `notebooks/railway_analysis/data/` 下 6 个固定批次，以 `reports/homework1_imbalanced_classification/作业封面.docx` 为封面模板，输出 `../第二次作业_…_刘阳_20261114.docx`。封面与各批次数据均带 SHA256 断言，任一文件被改动会直接报错而不是静默生成错报告。

图表由 `notebooks/railway_analysis/scripts/` 下的 R 脚本生成（`stage1_final_R_figures.R`、`stage2_*_R_figures.R`、`stage3_R_figures.R`），需要 R 环境。

## 4. 数据与脚本在哪

本目录只放成品。**数据、脚本、原始响应、处理矩阵与实验结果**在 [`notebooks/railway_analysis/`](../../notebooks/railway_analysis/README.md)，Notebook 阅读入口为 `notebooks/hw02_01`—`hw02_08`。

## 5. 未迁入内容

| 来源 | 体积 | 原因 |
|---|---|---|
| `railway_analysis/reports/qa/`（1283 文件） | 490M | 逐页排版检查渲染图与联系表，属中间件，可由 Word 重新导出 |
| `railway_analysis/reports/backups/`（2 份 DOCX） | 18M | 改版前备份，可再生 |
| `railway_analysis/figures/assistant_stage1d_quality_*`（2 组） | 1.7M | AI 试跑图，报告正文未使用 |
| `railway_analysis/scripts/__pycache__/`（51 文件） | — | 字节码缓存 |

## 6. 注意

原 2026 年 11 月的采集窗口已结束，`运行说明/` 中的采集类脚本重跑会生成新批次，不能复现报告里的数字；阅读与复算请直接用 `notebooks/railway_analysis/` 中的固定结果。
