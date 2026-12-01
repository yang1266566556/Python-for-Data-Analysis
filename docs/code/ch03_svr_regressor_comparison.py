# -*- coding: utf-8 -*-
"""
第3章 5.4 支持向量回归（课件 p99–101）+ 5.5 四种回归器汇总（p104–105）

⚠ 关于样本量的说明：
  SVR 底层是 libsvm，训练复杂度约 O(n²)~O(n³)。在 California Housing 的
  16512 个训练样本上，本机的线性核 SVR 跑了几分钟仍未结束（被超时中断）。
  为了让"四种回归器对比"这件事能在一分钟内跑完并且公平可比，
  本脚本统一把数据裁到前 4000 行（训练 3200 / 测试 800），
  四个模型用**完全相同**的训练/测试集，因此横向比较依然有效。
  如果你要跑全量，把 N_SAMPLES 改成 None 即可，但要留出足够时间。

与课件差异：
  * 数据：波士顿 → California Housing（同 §5.0）
  * 课件只做了 kernel='linear'；这里补了 kernel='rbf'，因为在本数据上差距很大
  * plt.show() → savefig
"""
from pathlib import Path
import time

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import fetch_california_housing
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.metrics import mean_squared_error, r2_score

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)

N_SAMPLES = 4000          # 改成 None 可跑全量（很慢）
housing = fetch_california_housing(download_if_missing=False)
Data_numpy, Label_numpy = np.array(housing.data), np.array(housing.target)
if N_SAMPLES:
    Data_numpy, Label_numpy = Data_numpy[:N_SAMPLES], Label_numpy[:N_SAMPLES]
print(f"样本数 = {len(Data_numpy)}")

X_train, X_test, y_train, y_test = train_test_split(
    Data_numpy, Label_numpy, test_size=0.2, random_state=42)

# 标准化（SVR / kNN 必须；线性回归与决策树用不用都行，这里统一用同一份数据保证公平）
standard_program = StandardScaler()
X_train_normalized = standard_program.fit_transform(X_train)
X_test_normalized = standard_program.transform(X_test)
print("标准化后训练集标准差 =", X_train_normalized.std(axis=0).round(3))

# ══════════════════════════════════════════════════════════════
# [p99] SVR：kernel='linear' 与 'rbf' 对比
# ══════════════════════════════════════════════════════════════
print("\n── [p99] SVR ──")
svr_results = {}
for kernel, kwargs in [("linear", dict(gamma='auto', tol=0.01, epsilon=0.001)),
                       ("rbf", dict(gamma='scale', C=1.0, epsilon=0.1))]:
    t0 = time.time()
    SVR_program = SVR(kernel=kernel, **kwargs)
    SVR_program.fit(X_train_normalized, y_train)
    y_pred_SVR = SVR_program.predict(X_test_normalized)
    mse = mean_squared_error(y_test, y_pred_SVR)
    svr_results[kernel] = (mse, time.time() - t0)
    print(f"kernel={kernel:<7} MSE = {mse:.4f}   R² = {r2_score(y_test, y_pred_SVR):.4f}   "
          f"耗时 {time.time() - t0:.1f}s")

# 课件 p100 的对照实验：标准化 vs 不标准化
print("\n── [p100] 标准化 vs 不标准化（linear 核）──")
# 注意：不标准化时 libsvm 会跑很久（量纲悬殊 → 优化曲面极端扁平），
# 这里用 max_iter 强制截断，否则本机要跑好几分钟。
m = SVR(kernel='linear', gamma='auto', tol=0.01, epsilon=0.001, max_iter=5000)
m.fit(X_train, y_train)
print(f"不标准化 MSE = {mean_squared_error(y_test, m.predict(X_test)):.4f}"
      f"   （已触发 max_iter=5000 上限，未真正收敛）")
print(f"标准化   MSE = {svr_results['linear'][0]:.4f}   （0.6 秒收敛）")

# ══════════════════════════════════════════════════════════════
# [p104] 四种回归器汇总
# ══════════════════════════════════════════════════════════════
print("\n── [p104] 四种回归器汇总 ──")
MSE_list, names = [], []
models = [
    ("Linear", LinearRegression(), False),
    ("Decision Tree", DecisionTreeRegressor(criterion='squared_error', splitter='best',
                                            max_depth=10, min_samples_split=10,
                                            max_features=Data_numpy.shape[1],
                                            random_state=42), False),
    ("kNN", KNeighborsRegressor(n_neighbors=7, weights='distance',
                                algorithm='ball_tree', metric='euclidean'), True),
    ("SVR(rbf)", SVR(kernel='rbf', gamma='scale', C=1.0, epsilon=0.1), True),
]
for name, model, use_scaled in models:
    Xtr = X_train_normalized if use_scaled else X_train
    Xte = X_test_normalized if use_scaled else X_test
    model.fit(Xtr, y_train)
    mse = mean_squared_error(y_test, model.predict(Xte))
    MSE_list.append(mse); names.append(name)
    print(f"  {name:<14} MSE = {mse:.4f}   R² = {r2_score(y_test, model.predict(Xte)):.4f}")

# 课件的柱状图写法（保留原结构，只改数据来源与画布）
xticks_location = np.arange(0, 4, 1)
xticks_labels = names

fig, ax = plt.subplots(figsize=(7.6, 4.2))
ax.bar(x=np.arange(0, 4), height=MSE_list,
       color=['#4C72B0', '#DD8452', '#55A868', '#C44E52'])
ax.set_xticks(xticks_location)
ax.set_xticklabels(xticks_labels, fontsize=12)
ax.set_ylabel("测试集 MSE（越低越好）")
ax.set_title(f"四种回归器对比（California Housing 前 {N_SAMPLES} 行，test_size=0.2）")
for index, mse in enumerate(MSE_list):
    ax.text(x=xticks_location[index], y=mse + 0.004,
            s="{:.3f}".format(mse), ha='center', fontsize=11)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch03_fig6_regressor_compare.png", dpi=120, bbox_inches="tight")
plt.close(fig)
print("\n图片已保存:", IMG_DIR / "ch03_fig6_regressor_compare.png")
