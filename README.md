<picture>
  <source media="(max-width: 600px)" srcset="docs/assets/analysis-papers-phone.svg">
  <img src="docs/assets/analysis-papers.svg" alt="数据分析实验手记。图版为 33 个铁路节点在 MDS 的真实二维坐标，示意时间距离结构，而非地理位置。" width="100%">
</picture>

# 数据分析实验手记

**一个分数能否代表少数类？一张二维图能否保留原来的距离？** 这两项课程实验共用一种读法：先看图，再查度量，最后回到生成它的那张表。一个研究分类，一个研究铁路时间矩阵；它们的结果不能合并排名。

[读分类实验](#分类器的两种分数) · [读铁路实验](#时间不是经纬度) · [运行一个例子](#动手算一次距离) · [查阅报告](reports/README.md)

## 分类器的两种分数

固定批次有 **4,800 条合成样本、24 个特征和 10 类**。最大的类别有 1,516 条，最小的只有 104 条。总体准确率按样本计数；Macro-F1 则先算各类 F1，再对类别等权平均。

![同一 Q3 批次：空心圆为准确率、实心圆为宏平均 F1，横轴 0 至 100%。四种分类器的两个分数均有差异。](docs/assets/q3-paired-metrics.svg)

**怎样读图：** 在固定 Q3 比较中，SVC 的准确率是 **79.50%**，Macro-F1 是 **66.99%**。这两个数描述不同问题，不能相减当作“性能下降”。要定位被忽略的类别，应继续看[分类别结果](notebooks/imbalanced_classification/q3_runs/20261021_111602_87b2fd/q3_per_class.csv)，而不只看冠军是哪一个。

<details>
<summary>查看四种模型的可复制数据与图源</summary>

| Q3 模型 | 准确率 | Macro-F1 |
| --- | ---: | ---: |
| SVC | 79.50% | 66.99% |
| KNN | 72.83% | 59.82% |
| Logistic Regression | 56.58% | 38.68% |
| Decision Tree | 49.58% | 35.91% |

来源：[Q3 模型汇总 CSV](notebooks/imbalanced_classification/q3_runs/20261021_111602_87b2fd/q3_summary.csv)；样本数取自[全样本分类计数](notebooks/imbalanced_classification/runs/20261020_221259_7f297c/results/class_distribution.csv)的 `split=all`。两者分别描述模型评价和样本组成。[图版生成器](docs/visual-sources/build_native_plates.py) · [完整作业报告](reports/homework1_imbalanced_classification/README.md)

</details>

---

## 时间不是经纬度

两座城市在这里“接近”，指的是模型中的铁路行程时间接近，不是地图上的直线距离短。先读**有向矩阵**，再问二维表示保留了多少原始结构。

[![原报告图：34 个节点的有向模型化时间矩阵；点击查看带坐标和单位的原图。](reports/homework2_railway/figures/final_problem1_20261114/fig1_raw_directed34_final.png)](reports/homework2_railway/figures/final_problem1_20261114/fig1_raw_directed34_final.png)

**图与图不能混读。** 上图是报告的 **34 节点**有向矩阵，不是实时刻表；封面用的是 **33 节点** `access_60_n33` 基线的 MDS 坐标。在这份固定输入、seed 42 上，二维 MDS 的距离 Spearman 为 **0.9670**，五近邻重合度为 **0.7455**。前者说明远近排序较一致，后者提示局部邻居没有全部保留。旋转坐标图不会改变点间距离。

[原图与 SHA-256 清单](reports/homework2_railway/figures/final_problem1_20261114/figure_manifest.json) · [33 节点坐标表](notebooks/railway_analysis/data/analysis/user_stage2_baseline_20261114_145338_648190/access_60_n33_MDS_seed42_coordinates.csv) · [分情景指标表](notebooks/railway_analysis/data/analysis/user_stage2_baseline_20261114_145338_648190/baseline_metrics.csv) · [铁路报告](reports/homework2_railway/README.md)

## 动手算一次距离

从仓库根目录执行，不需要额外下载数据：

```bash
conda env create -f environment.yml
conda activate pda312
python docs/code/ch02_scipy_distance_metrics.py
```

[这个脚本](docs/code/ch02_scipy_distance_metrics.py)比较向量 `0,1,…,99` 与它的两倍：欧氏距离约 **573.018**，余弦距离约 **0**。方向没变，长度变了。交互运行作业可用 `jupyter notebook --notebook-dir notebooks`；铁路专题另有[依赖说明](notebooks/railway_analysis/requirements.txt)。

<details>
<summary>资料目录、教学示例与使用边界</summary>

[章节笔记](docs/机器学习课件代码学习笔记.md) · [独立脚本](docs/code/) · [Jupyter 作业](notebooks/) · [报告索引](reports/README.md) · [维护说明](AGENTS.md) · [历史归档](archive/)

[章节阈值扫描](docs/assets/figures/ch04_fig5_threshold_sweep.png)是教学示例，并非两个专题的实验成绩。课件及外部数据须分别核对来源和授权；仓库附[木兰宽松许可证第 2 版](LICENSE)。本仓库不提供实时出行服务。

</details>
