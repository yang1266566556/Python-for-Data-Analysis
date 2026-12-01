# -*- coding: utf-8 -*-
"""
第2章 · 扩展示例（全部已在 pda312 环境运行验证）

  E1  Pandas · 一次读取全部 sheet，对比两个表的结构                  （基础变式）
  E2  Pandas · 读取项目自带的 MNIST.test.csv 前若干行，统计标签频率   （贴近项目：第4章不平衡分类）
  E3  NumPy  · 布尔掩码 + np.where / np.unravel_index：找出 Math>100 的学生位置（基础变式）
  E4  NumPy  · 按列标准化 (x-mean)/std —— 第7章数据预处理的雏形       （贴近项目）
  E5  SciPy  · pdist/squareform 求 4 个学生两两距离矩阵 —— KNN 的核心步骤（贴近项目：Unit3-k Nearest）
  E6  SciPy  · stats.zscore / stats.describe                          （基础变式）
"""
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.spatial.distance as scipy_distance
from scipy import stats

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = PROJECT_ROOT / "notebooks" / "Unit2_Quiz.xlsx"
MNIST_TRAIN = PROJECT_ROOT / "notebooks" / "MNIST.train.csv"   # 带 label 列；test.csv 只有像素列
MNIST_PRED = PROJECT_ROOT / "notebooks" / "Prediction.csv"      # 对 test.csv 的预测结果（序号, Label）

print("═" * 20, "E1 Pandas · 一次读取全部 sheet", "═" * 20)
sheets = pd.read_excel(DATA_FILE, sheet_name=None)      # None → dict{表名: DataFrame}
for name, df in sheets.items():
    print(f"[{name}] shape={df.shape} columns={list(df.columns)}")

print("\n═" * 20, "E2 Pandas · MNIST 标签频率", "═" * 20)
print(f"文件: {MNIST_TRAIN.name}  大小={MNIST_TRAIN.stat().st_size/1024/1024:.0f} MB（只读前 2000 行）")
mnist = pd.read_csv(MNIST_TRAIN, nrows=2000)
print("shape:", mnist.shape, "| 前 5 列:", list(mnist.columns[:5]))
label_col = mnist.columns[0]                            # 第 1 列是 label
print(mnist[label_col].value_counts().sort_index())
print("→ 10 个类别各约 200 个，近似均衡；GroupBy 用法在分类任务里随处可见")
pred = pd.read_csv(MNIST_PRED, index_col=0)
print(f"\n{MNIST_PRED.name}: shape={pred.shape} 列={list(pred.columns)}（test 集 28000 张图的预测标签）")
print(pred["Label"].value_counts().sort_index())

print("\n═" * 20, "E3 NumPy · 找出 Math>100 的学生位置", "═" * 20)
df = pd.read_excel(DATA_FILE, sheet_name="Sheet2")
arr = df.drop(columns=["Name"]).to_numpy()
math_col = list(df.columns).index("Math") - 1           # 去掉 Name 后的列号
mask = arr[:, math_col] > 100
print("Math 列:", arr[:, math_col], "\n布尔掩码:", mask)
print("np.where(mask) → 一维位置:", np.where(mask)[0])
print("np.argwhere(arr > 100) → 所有 >100 的 [行,列] 坐标:\n", np.argwhere(arr > 100))
print("对应学生:", df.loc[mask, "Name"].tolist())

print("\n═" * 20, "E4 NumPy · 按列标准化", "═" * 20)
mu = arr.mean(axis=0)                                   # axis=0：沿行方向压缩 → 每列一个均值
sd = arr.std(axis=0)
z = (arr - mu) / sd                                     # 广播： (4,7) - (7,)
print("每列均值:", np.round(mu, 2))
print("每列标准差:", np.round(sd, 2))
print("标准化后（前 2 行）:\n", np.round(z[:2], 2))
print("验证：标准化后每列均值 ≈ 0 →", np.round(z.mean(axis=0), 6))

print("\n═" * 20, "E5 SciPy · 4 个学生两两欧氏距离矩阵", "═" * 20)
condensed = scipy_distance.pdist(arr, metric="euclidean")   # 压缩形式：6 个数 = C(4,2)
D = scipy_distance.squareform(condensed)                    # 展开成 4×4 对称矩阵
dist_df = pd.DataFrame(np.round(D, 2), index=df["Name"], columns=df["Name"])
print(dist_df)
print("→ 与 Liu 最接近的同学:", dist_df["Liu"].drop("Liu").idxmin())

print("\n═" * 20, "E6 SciPy · stats.zscore / describe", "═" * 20)
math = df["Math"].to_numpy()
print("zscore(Math) =", np.round(stats.zscore(math), 3))
print("describe(Math):", stats.describe(math))
