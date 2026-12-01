# -*- coding: utf-8 -*-
"""
第3章 有监督回归器 · 3.3 决策树回归实战（课件 p65–70）+ 3.4 课堂练习（p71）

课堂练习：使用决策树回归器预测房价；测试不同参数的效果；可视化计算结果。
修正说明：max_features=13（波士顿 13 特征）→ 8（California 8 特征）；加 random_state。
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn import metrics
from sklearn.datasets import fetch_california_housing
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeRegressor

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(exist_ok=True)

housing = fetch_california_housing(download_if_missing=False)
Data_numpy, Label_numpy = np.array(housing.data), np.array(housing.target)
X_train, X_test, y_train, y_test = train_test_split(Data_numpy, Label_numpy, test_size=0.2, random_state=42)

# ── [p65] 课件原始流程 ──
print("── [p65] DecisionTreeRegressor ──")
DT_program = DecisionTreeRegressor(criterion='squared_error',
                                   splitter='best',
                                   max_depth=10,
                                   min_samples_split=10,
                                   max_features=8,          # 课件写 13（波士顿 13 个特征）
                                   random_state=42)          # 新增：可复现

DT_program.fit(X_train, y_train)
y_pred_DT = DT_program.predict(X_test)
print('MSE of decision tree:', metrics.mean_squared_error(y_test, y_pred_DT))
print('RMSE:', np.sqrt(metrics.mean_squared_error(y_test, y_pred_DT)),
      '| R^2:', metrics.r2_score(y_test, y_pred_DT))
print("树的实际深度 =", DT_program.get_depth(), "| 叶子数 =", DT_program.get_n_leaves())

# ── [p71 课堂练习] 测试不同参数：max_depth ──
print("\n── [p71] 不同 max_depth ──")
depth_list = [2, 3, 4, 5, 6, 8, 10, 12, None]
mse_test, mse_train = [], []
for depth in depth_list:
    m = DecisionTreeRegressor(max_depth=depth, min_samples_split=10, random_state=42).fit(X_train, y_train)
    mse_tr = metrics.mean_squared_error(y_train, m.predict(X_train))
    mse_te = metrics.mean_squared_error(y_test, m.predict(X_test))
    mse_train.append(mse_tr); mse_test.append(mse_te)
    print(f"max_depth = {str(depth):<4} 训练 MSE = {mse_tr:.4f}   测试 MSE = {mse_te:.4f}")

# ── [p71 课堂练习] 测试不同参数：min_samples_split / criterion ──
print("\n── [p71] 不同 min_samples_split（max_depth=10）──")
for mss in [2, 10, 50, 200]:
    m = DecisionTreeRegressor(max_depth=10, min_samples_split=mss, random_state=42).fit(X_train, y_train)
    print(f"min_samples_split = {mss:<4} 测试 MSE = {metrics.mean_squared_error(y_test, m.predict(X_test)):.4f}")
print("\n── [p71] criterion：squared_error vs absolute_error vs friedman_mse ──")
for c in ['squared_error', 'absolute_error', 'friedman_mse']:
    m = DecisionTreeRegressor(criterion=c, max_depth=10, min_samples_split=10, random_state=42).fit(X_train, y_train)
    print(f"criterion = {c:<15} 测试 MSE = {metrics.mean_squared_error(y_test, m.predict(X_test)):.4f}")

# ── [p71 课堂练习] 可视化 ──
labels = [str(d) if d is not None else "None" for d in depth_list]
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
axes[0].plot(labels, mse_train, marker='o', label="训练集 MSE")
axes[0].plot(labels, mse_test, marker='s', label="测试集 MSE")
axes[0].set_xlabel("max_depth"); axes[0].set_ylabel("MSE")
axes[0].set_title("决策树 max_depth vs MSE（训练/测试）"); axes[0].legend()
axes[1].scatter(y_test, y_pred_DT, s=8, alpha=0.4)
axes[1].plot([0, 5], [0, 5], 'r--', lw=1)
axes[1].set_xlabel("Actual Prices"); axes[1].set_ylabel("Predicted Prices")
axes[1].set_title(f"决策树 (depth=10)：真实 vs 预测  MSE={metrics.mean_squared_error(y_test, y_pred_DT):.3f}")
fig.tight_layout(); fig.savefig(IMG_DIR / "ch03_fig3_dt_depth_mse.png", dpi=120, bbox_inches="tight"); plt.close(fig)

# 特征重要性（决策树特有属性，便于与线性回归 coef_ 对照）
imp = pd.Series(DT_program.feature_importances_, index=housing.feature_names).sort_values(ascending=False)
print("\n── 特征重要性 feature_importances_（depth=10）──")
print(imp.round(4).to_string())
fig, ax = plt.subplots(figsize=(6, 3.5))
imp.sort_values().plot.barh(ax=ax, color="#55A868")
ax.set_title("决策树 feature_importances_（depth=10）"); ax.set_xlabel("重要性")
fig.tight_layout(); fig.savefig(IMG_DIR / "ch03_fig4_dt_feature_importance.png", dpi=120, bbox_inches="tight"); plt.close(fig)
print("\n图片已保存: ch03_fig3_dt_depth_mse.png, ch03_fig4_dt_feature_importance.png")
