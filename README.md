# Python for Data Analysis

**Python 数据分析与机器学习课程实验。** 从 NumPy、pandas 和统计计算到监督学习、降维与聚类。课件笔记、Jupyter 实验与报告分开维护，便于从概念找到代码，也便于从结果向回追溯。

[课件与代码](docs/README.md) · [课程实验](#课程实验) · [环境与启动](#环境与启动) · [报告索引](reports/README.md)

![阅读路线：课件与脚本、Notebook 实验、报告与证据。](docs/assets/readme-map.svg)

## 选一个入口

| 目标 | 从哪里开始 | 内容 |
| :--- | :--- | :--- |
| 跟着课件学 | [机器学习课件代码学习笔记](docs/机器学习课件代码学习笔记.md) | 章节讲解、代码适配和图表解读 |
| 跑章节示例 | [配套 Python 脚本](docs/code/) | 以章节和主题命名的独立脚本 |
| 阅读原始实验 | [Jupyter Notebook 目录](notebooks/) | 个人练习、课程作业和原始运行记录 |
| 查看结论与证据 | [课程报告](reports/README.md) | 成品、图表、构建脚本以及核验记录 |

## 课程实验

| 专题 | 实验方法 | 实验和报告 |
| :--- | :--- | :--- |
| **有监督不平衡分类** | 建立常数基线，比较分类器，考察标准化、类权重与超参数对结果的影响 | [专题说明](notebooks/imbalanced_classification/README.md) · [报告](reports/homework1_imbalanced_classification/README.md) |
| **铁路网络降维与聚类** | 从多站点行程构造时间矩阵，通过 MDS、UMAP 等方法降维，对照站点地理关系并检验聚类 | [专题说明](notebooks/railway_analysis/README.md) · [报告](reports/homework2_railway/README.md) |

### 结果预览

| 分类阈值示例 | 铁路行程时间矩阵 |
| :--- | :--- |
| [![课件示例：分类阈值扫描](docs/assets/figures/ch04_fig5_threshold_sweep.png)](docs/assets/figures/ch04_fig5_threshold_sweep.png) | [![铁路实验：34 节点有向模型历时矩阵](reports/homework2_railway/figures/final_problem1_20261114/fig1_raw_directed34_final.png)](reports/homework2_railway/figures/final_problem1_20261114/fig1_raw_directed34_final.png) |
| 来自配套课件脚本，第 4 章。 | 来自铁路专题保留的 34 节点批次，为模型历时而非现场计时。 |

点击图片可查看原图。两图各自使用所属章节或实验的口径，不构成跨实验比较。

## 环境与启动

安装 Anaconda 或 Miniconda，在仓库根目录运行：

```bash
conda env create -f environment.yml
conda activate pda312
jupyter notebook --notebook-dir notebooks
```

[environment.yml](environment.yml) 配置 Python 3.12 和通用学习依赖。Windows 也可运行仓库的 [PowerShell 启动脚本](start-jupyter.ps1) 或 [批处理启动脚本](start-jupyter.bat)。

铁路专题额外依赖和固定数据批次见 [专题复现说明](notebooks/railway_analysis/README.md) 与 [requirements.txt](notebooks/railway_analysis/requirements.txt)。历史采集窗口已结束；查阅原实验请选择保留产物，不将新抓取的数据当作同一批。

## 结构与维护

- [`docs/`](docs/README.md)：课件整理、配套脚本、生成图与[文档自检](docs/tools/check_docs.py)。
- [`notebooks/`](notebooks/)：个人练习、课程作业与固定实验输入。
- [`reports/`](reports/README.md)：报告成品、构建流程与结果核验。
- [`skills/pdf-to-notes/`](skills/pdf-to-notes/SKILL.md)：PDF 转结构化笔记的维护流程。[AGENTS.md](AGENTS.md) 记录本仓库的协作规则。
- [`archive/`](archive/)：历史整理记录，不参与正常运行。

## 许可证

仓库许可证见 [木兰宽松许可证，第 2 版](LICENSE)。引用课程材料或第三方数据时，应分别核对原材料的来源和相关使用条款。
