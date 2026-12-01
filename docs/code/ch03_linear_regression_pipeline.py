# -*- coding: utf-8 -*-
"""
第3章 有监督回归器 · 2.4 线性回归器实战（课件 p33–50，修正后的可运行代码）

知识点：train_test_split → LinearRegression → fit/predict → 评价指标 → coef_/intercept_ → 可视化
老师原始代码见《机器学习课件代码学习笔记》§5.1；本文件为适配 pda312 的修正版：
  * 波士顿房价（sklearn 1.2 起移除）→ California Housing（20640×8），变量名沿用课件的 Data_numpy / Label_numpy
  * train_test_split 加 random_state=42，保证结果可复现
  * plt.show() → savefig 到 docs/assets/figures/
"""
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn import metrics
from sklearn.datasets import fetch_california_housing
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(exist_ok=True)

# ── 准备数据（课件在此前已把波士顿房价放进 Data_numpy / Label_numpy，本章截图未展示加载代码）──
housing = fetch_california_housing(download_if_missing=False)
Data_numpy = np.array(housing.data)      # 课件：(506, 13)  这里：(20640, 8)
Label_numpy = np.array(housing.target)   # 课件：千美元   这里：10 万美元
print("Data_numpy.shape =", Data_numpy.shape, "| Label_numpy.shape =", Label_numpy.shape)
print("特征名:", list(housing.feature_names))

# ── [p33] 第一步：划分训练集 / 测试集 ──
print("\n── [p33] train_test_split ──")
# Splitting to training and testing data
X_train, X_test, y_train, y_test = train_test_split(Data_numpy, Label_numpy, test_size=0.2, random_state=42)

print(X_train.shape)
print(X_test.shape)
print(y_train.shape)
print(y_test.shape)

# ── [p35–39] 第二~五步：引入 → 创建 → 训练 → 预测 ──
print("\n── [p35–39] LinearRegression ──")
# Import library for Linear Regression
# Create a linear regressor
LR_program = LinearRegression()

# Train the model using the training sets
LR_program.fit(X_train, y_train)
print(LR_program)                               # Jupyter 中 Out[10]: LinearRegression()

# Model prediction on train data   （课件注释原文如此，实际预测的是 X_test）
y_pred = LR_program.predict(X_test)

# ── [p40] 第六步：比较预测值与真实值 ──
print("\n── [p40] 第 1 个测试样本 ──")
print(y_pred[0])
print(y_test[0])

print("\n── [p41] 欧氏距离 ──")
distance = scipy.spatial.distance.euclidean(y_pred, y_test)
print(distance)

print("\n── [p41] Model Evaluation ──")
print('R^2:', metrics.r2_score(y_test, y_pred))
print('Adjusted R^2:', 1 - (1 - metrics.r2_score(y_test, y_pred)) * (len(y_train) - 1) / (len(y_train) - X_train.shape[1] - 1))
print('MAE:', metrics.mean_absolute_error(y_test, y_pred))
print('MSE:', metrics.mean_squared_error(y_test, y_pred))
print('RMSE:', np.sqrt(metrics.mean_squared_error(y_test, y_pred)))
print('score() =', LR_program.score(X_test, y_test), "  ← 等于 R^2")

# ── [p45] 第七步：回归器属性 ──
print("\n── [p45] coef_ / intercept_ / n_features_in_ ──")
print(LR_program.coef_)
print(LR_program.intercept_)
print(LR_program.n_features_in_)
print("rank_ =", LR_program.rank_, "| singular_.shape =", LR_program.singular_.shape)

# ── [p47–50] 第八步：可视化（3 + 2 张图，这里合并为两个画布）──
fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
axes[0].scatter(y_test, y_pred, s=8, alpha=0.4)
axes[0].plot([0, 5], [0, 5], 'r--', lw=1)
axes[0].set_xlabel("Prices"); axes[0].set_ylabel("Predicted prices")
axes[0].set_title("Prices vs Predicted prices")
axes[1].scatter(y_pred, y_test - y_pred, s=8, alpha=0.4)
axes[1].axhline(0, color='r', ls='--', lw=1)
axes[1].set_title("Predicted vs residuals"); axes[1].set_xlabel("Predicted"); axes[1].set_ylabel("Residuals")
axes[2].hist(y_test - y_pred, bins=10, rwidth=0.77)   # 课件原文写作 plt.hist(y_test,y_pred,...)
axes[2].set_title("Histogram of Residuals"); axes[2].set_xlabel("Residuals"); axes[2].set_ylabel("Frequency")
fig.suptitle("图1 · 线性回归：真实值 vs 预测值 / 残差 / 残差直方图（California Housing）")
fig.tight_layout(); fig.savefig(IMG_DIR / "ch03_fig1_lr_diagnostics.png", dpi=120, bbox_inches="tight"); plt.close(fig)

fig, axes = plt.subplots(1, 2, figsize=(10, 4))
axes[0].scatter(y_pred, np.abs(y_test - y_pred), s=8, alpha=0.4)
axes[0].set_title("Predicted vs |residuals|"); axes[0].set_xlabel("Predicted"); axes[0].set_ylabel("Residuals")
axes[1].hist(np.abs(y_test - y_pred), bins=10, rwidth=0.77)
axes[1].set_title("Histogram of |Residuals|"); axes[1].set_xlabel("Residuals"); axes[1].set_ylabel("Frequency")
fig.suptitle("图2 · 统计残差的绝对值（课件 p49–50）")
fig.tight_layout(); fig.savefig(IMG_DIR / "ch03_fig2_lr_abs_residual.png", dpi=120, bbox_inches="tight"); plt.close(fig)
print("\n图片已保存:", IMG_DIR / "ch03_fig1_lr_diagnostics.png", "|", IMG_DIR / "ch03_fig2_lr_abs_residual.png")
