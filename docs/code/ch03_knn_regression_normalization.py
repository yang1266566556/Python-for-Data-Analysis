# -*- coding: utf-8 -*-
"""
第3章 有监督回归器 · 4.3 k近邻实战（课件 p78–90）+ 4.4 课堂练习（p91）

知识点：StandardScaler 归一化 → KNeighborsRegressor → 归一化对精度的影响 → %%time（改为 perf_counter）
      → algorithm='ball_tree' vs 'brute' 的运行时间
修正说明：%%time 是 Jupyter 魔法命令，脚本中用 time.perf_counter()；其余保持课件写法。
"""
import time
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn import metrics
from sklearn.datasets import fetch_california_housing
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(exist_ok=True)


def load_data():
    housing = fetch_california_housing(download_if_missing=False)
    return train_test_split(np.array(housing.data), np.array(housing.target), test_size=0.2, random_state=42)


X_train, X_test, y_train, y_test = load_data()
print("训练集原始取值范围（每列 min → max）：")
for name, col in zip(["MedInc", "HouseAge", "AveRooms", "AveOccup", "Population", "Latitude", "Longitude"],
                     [0, 1, 2, 5, 4, 6, 7]):
    print(f"  {name:<11} {X_train[:, col].min():9.3f} → {X_train[:, col].max():10.3f}")

# ── [p78] 课件原始流程 ──
print("\n── [p78] StandardScaler + KNeighborsRegressor ──")
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler

standard_program = StandardScaler()
X_train_normalized = standard_program.fit_transform(X_train)   # 课件直接覆盖 X_train；这里另存变量，便于与未归一化对比
X_test_normalized = standard_program.transform(X_test)
print("归一化后训练集均值 ≈ 0：", np.round(X_train_normalized.mean(axis=0), 6))
print("归一化后训练集标准差 = 1：", np.round(X_train_normalized.std(axis=0), 6))

kNN_program = KNeighborsRegressor(n_neighbors=7,
                                  weights='distance',
                                  algorithm='ball_tree',
                                  metric='euclidean')

kNN_program.fit(X_train_normalized, y_train)
y_pred_kNN = kNN_program.predict(X_test_normalized)
print('MSE of decision tree:', metrics.mean_squared_error(y_test, y_pred_kNN))   # 课件 print 标签原文如此


def knn_mse_time(Xtr, Xte, algorithm='ball_tree', k=7, weights='distance'):
    """返回 (MSE, 总耗时 s, 仅 predict 耗时 s)"""
    t0 = time.perf_counter()
    m = KNeighborsRegressor(n_neighbors=k, weights=weights, algorithm=algorithm, metric='euclidean')
    m.fit(Xtr, y_train)
    t1 = time.perf_counter()
    pred = m.predict(Xte)
    t2 = time.perf_counter()
    return metrics.mean_squared_error(y_test, pred), t2 - t0, t2 - t1


# ── [p83–84] 特征归一化的意义 ──
print("\n── [p83] 归一化 vs 未归一化 ──")
mse_n, t_n, _ = knn_mse_time(X_train_normalized, X_test_normalized)
mse_r, t_r, _ = knn_mse_time(X_train, X_test)
print(f"归一化后   MSE of knn: {mse_n:.5f}   Wall time: {t_n*1000:.1f} ms")
print(f"未归一化   MSE of knn: {mse_r:.5f}   Wall time: {t_r*1000:.1f} ms")

# ── [p85–90] 记录代码的运行时间：ball_tree vs brute ──
print("\n── [p85] algorithm = 'ball_tree' vs 'brute'（归一化数据，p90 建议：只比较 predict 并扩大数据）──")
for algo in ['ball_tree', 'kd_tree', 'brute']:
    mse, t_total, t_pred = knn_mse_time(X_train_normalized, X_test_normalized, algorithm=algo)
    print(f"{algo:<10} MSE = {mse:.5f}   总耗时 {t_total*1000:8.1f} ms   其中 predict {t_pred*1000:8.1f} ms")

# ── [p91 课堂练习] 测试不同参数：k 与 weights ──
print("\n── [p91] 不同 k（weights='distance'）──")
k_list = [1, 3, 5, 7, 9, 11, 15, 21]
mse_k = []
for k in k_list:
    mse, _, _ = knn_mse_time(X_train_normalized, X_test_normalized, k=k)
    mse_k.append(mse)
    print(f"k = {k:<3} MSE = {mse:.4f}")
print("\n── [p91] weights = 'uniform' vs 'distance'（k=7）──")
for w in ['uniform', 'distance']:
    mse, _, _ = knn_mse_time(X_train_normalized, X_test_normalized, weights=w)
    print(f"weights = {w:<9} MSE = {mse:.4f}")
print("\n── [p91] metric 换成 manhattan（k=7）──")
m = KNeighborsRegressor(n_neighbors=7, weights='distance', metric='manhattan').fit(X_train_normalized, y_train)
print('MSE of knn:', metrics.mean_squared_error(y_test, m.predict(X_test_normalized)))

# ── 可视化 ──
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
axes[0].bar(["归一化", "未归一化"], [mse_n, mse_r], color=["#4C72B0", "#C44E52"])
for i, v in enumerate([mse_n, mse_r]):
    axes[0].text(i, v + 0.02, f"{v:.3f}", ha='center')
axes[0].set_ylabel("测试集 MSE"); axes[0].set_title("特征归一化对 kNN 的影响（k=7）")
axes[1].plot(k_list, mse_k, marker='o')
axes[1].set_xlabel("k（n_neighbors）"); axes[1].set_ylabel("测试集 MSE")
axes[1].set_title("k 值 vs MSE（归一化后，weights='distance'）")
fig.tight_layout(); fig.savefig(IMG_DIR / "ch03_fig5_knn_normalization_k.png", dpi=120, bbox_inches="tight"); plt.close(fig)
print("\n图片已保存: ch03_fig5_knn_normalization_k.png")
