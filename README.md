# Python for Data Analysis

![Python for Data Analysis：计算实验手册。并列索引不平衡分类和铁路时间矩阵两项课程实验。](docs/assets/lab-cover.svg)

把一张实验图追溯到它的输入。这里分别保存课程笔记、可单独执行的 Python 示例、Jupyter 作业和固定实验结果。可以从一项方法开始学习，也可以沿着“报告 → 图表 → 结果表”反向核对。

[看两项实验](#两项课程实验) · [试跑距离度量](#先运行一个不依赖数据文件的例子) · [课程笔记与脚本](docs/README.md) · [报告索引](reports/README.md)

## 两项课程实验

![两条证据路径：不平衡分类从固定划分经分类比较到类别表和报告；铁路专题从固定时间矩阵经降维聚类到结果和报告。](docs/assets/lab-workflow.svg)

### 实验 A｜类别不平衡时，为什么不只看准确率？

固定批次包含 4,800 条生成样本、24 个特征、10 个类别。全样本中，最大类有 1,516 条，最小类只有 104 条。只报总体准确率会把少数类的错误淹没；作业从多数类基线出发，再比较分类器、标准化、类别权重和超参数。

![固定批次的十分类样本数，类别 0 到 9 依次为 1516、900、621、456、365、294、223、173、148、104。](docs/assets/class-profile.svg)

这张图取自[固定批次类别统计 CSV](notebooks/imbalanced_classification/runs/20261020_221259_7f297c/results/class_distribution.csv)，只画 `split=all`，不重复计入训练集和测试集。它说明**数据构成**，不是模型准确率。[题目与执行顺序](notebooks/imbalanced_classification/README.md) · [分类实验报告](reports/homework1_imbalanced_classification/README.md) · [图表生成源](docs/visual-sources/build_class_profile.py)

### 实验 B｜相近的铁路节点，指地理位置还是行程时间？

下图是报告保留的 **34 节点有向模型化时间矩阵**，不是线路图，也不是现场实测时刻表。应先读矩阵的单位与缺失结构，再比较降维对距离、邻域和聚类的保真程度。

[![实验原图：34 节点有向时间矩阵热图，点开可看完整坐标与图例。](reports/homework2_railway/figures/final_problem1_20261114/fig1_raw_directed34_final.png)](reports/homework2_railway/figures/final_problem1_20261114/fig1_raw_directed34_final.png)

[铁路实验与固定输入说明](notebooks/railway_analysis/README.md) · [图件清单与来源批次](reports/homework2_railway/figures/final_problem1_20261114/figure_manifest.json) · [34 与 33 节点分别记录的降维结果](notebooks/railway_analysis/data/analysis/user_stage2_baseline_20261114_145338_648190/baseline_metrics.csv) · [铁路实验报告](reports/homework2_railway/README.md)。优先使用保留的输入复核；重新采集的行程不是原批次。

## 先运行一个不依赖数据文件的例子

从仓库根目录，用 [Conda 环境定义](environment.yml)准备 Python 3.12：

```bash
conda env create -f environment.yml
conda activate pda312
python docs/code/ch02_scipy_distance_metrics.py
```

[脚本](docs/code/ch02_scipy_distance_metrics.py)比较向量 `0,1,…,99` 与它的两倍。两个向量方向相同，但长度不同：欧氏距离约 **573.018**，余弦距离约 **0**。这也说明“相近”必须先明确度量方式。

要按单元运行作业，使用 `jupyter notebook --notebook-dir notebooks`。铁路额外依赖列在[专题 requirements](notebooks/railway_analysis/requirements.txt)中；本机快捷启动脚本包含作者机器上的目录，换电脑请使用上面的相对路径命令。

## 资料索引

- [章节笔记](docs/机器学习课件代码学习笔记.md)与[配套脚本](docs/code/)：从 NumPy、pandas 和 SciPy，到监督学习、降维与聚类。[阈值扫描图](docs/assets/figures/ch04_fig5_threshold_sweep.png)是章节教学示例，不是上述两项作业的成绩。
- [Jupyter 作业](notebooks/)与[报告索引](reports/README.md)：Notebook 保存练习；报告目录保存交付成品、图件及构建说明。
- [协作说明](AGENTS.md)、[笔记整理流程](skills/pdf-to-notes/SKILL.md)和[历史归档](archive/)服务于课程材料维护，无需为阅读结果运行归档代码。

仓库附[木兰宽松许可证第 2 版](LICENSE)。课件和外部数据应分别核对来源及授权；本项目是课程实验记录，不是生产模型或出行服务。
