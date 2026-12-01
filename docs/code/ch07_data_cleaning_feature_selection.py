# -*- coding: utf-8 -*-
"""
第7章 数据预处理（上）· 数据清洗与特征选择
对应课件：ch07 第7章 数据预处理（256 页）
  p38–54 缺失值：SimpleImputer（mean / most_frequent / constant / 指定 missing_values）
         + IterativeImputer（多变量，p46 / p54）
  p63–86 异常值：EllipticEnvelope / OneClassSVM / IsolationForest / LocalOutlierFactor
  p111–114 VarianceThreshold
  p115–121 相关系数矩阵
  p129–140 互信息 mutual_info_regression / mutual_info_classif / SelectKBest
  p147–153 序列特征选择 SequentialFeatureSelector

与课件差异：课件用 4×3 的玩具矩阵，输出只能"看形状"；本脚本在
(1) 玩具矩阵（复现课件输出）与 (2) California Housing 真实数据（注入 10% 缺失）
两个层次上运行，便于对照"公式对不对"和"实际效果如何"。
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.impute import SimpleImputer
from sklearn.experimental import enable_iterative_imputer  # noqa: F401  必须先 import
from sklearn.impute import IterativeImputer
from sklearn.neighbors import KNeighborsRegressor, LocalOutlierFactor
from sklearn.covariance import EllipticEnvelope
from sklearn.svm import OneClassSVM
from sklearn.ensemble import IsolationForest
from sklearn.feature_selection import (VarianceThreshold, mutual_info_classif,
                                       mutual_info_regression, SelectKBest, f_classif, chi2)
from sklearn.datasets import fetch_california_housing, make_classification

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)
SEED = 42
rng = np.random.default_rng(SEED)

# ══════════════════════════════════════════════════════════════
# 1. 缺失值：复现课件 p38 的玩具矩阵
# ══════════════════════════════════════════════════════════════
print("=" * 60)
print("1. SimpleImputer（课件 p38–44）")
Feature_Matrix = np.array([[0, 1, np.nan], [np.nan, 2, 3], [6, np.nan, 7], [0, 1, 7]])
print("原始矩阵:\n", Feature_Matrix)

for strategy, kwargs in [('mean', {}), ('median', {}), ('most_frequent', {}),
                         ('constant', {'fill_value': 10})]:
    imp = SimpleImputer(missing_values=np.nan, strategy=strategy, **kwargs)
    out = imp.fit_transform(Feature_Matrix)
    print(f"strategy={strategy:<12}\n{out}")
    print("statistics_（学到的填充值）=", imp.statistics_)

# 课件 p44：自定义缺失值标记（用 -1 表示缺失）
Feature_Matrix_m1 = np.array([[0, 1, -1], [-1, 2, 3], [6, -1, 7], [0, 1, 7]])
imp = SimpleImputer(missing_values=-1, strategy='mean')
print("\nmissing_values=-1 的结果:\n", imp.fit_transform(Feature_Matrix_m1))

# ══════════════════════════════════════════════════════════════
# 2. 缺失值：IterativeImputer（多变量，p46）
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("2. IterativeImputer（课件 p46）")
Feature_Matrix5 = np.array([[0, 1, np.nan], [np.nan, 2, 3], [6, np.nan, 7], [0, 1, 7], [6, 10, 6]])
iter_imp = IterativeImputer(estimator=KNeighborsRegressor(n_neighbors=1),
                            missing_values=np.nan, max_iter=100, random_state=0)
print("原始:\n", Feature_Matrix5)
print("KNN 迭代填充:\n", iter_imp.fit_transform(Feature_Matrix5))

# ══════════════════════════════════════════════════════════════
# 3. 真实数据上对比三种填充策略（扩展）
# ══════════════════════════════════════════════════════════════
housing = fetch_california_housing(download_if_missing=False)
X_real = housing.data.copy()
X_small = X_real[rng.choice(len(X_real), 2000, replace=False)]
mask = rng.random(X_small.shape) < 0.10          # 人为挖掉 10%
X_missing = X_small.copy()
X_missing[mask] = np.nan
print(f"\n真实数据 {X_missing.shape}，挖掉 {mask.sum()} 个值（{mask.mean():.1%}）")

results = {}
for strategy in ['mean', 'median', 'most_frequent']:
    imp = SimpleImputer(strategy=strategy)
    filled = imp.fit_transform(X_missing)
    results[strategy] = (np.abs(filled - X_small) / X_small.std(axis=0))[mask].mean()
imp = IterativeImputer(max_iter=10, random_state=0)
filled_iter = imp.fit_transform(X_missing)
results['iterative'] = (np.abs(filled_iter - X_small) / X_small.std(axis=0))[mask].mean()
for k, v in results.items():
    print(f"  {k:<14} 缺失位置的相对误差 = {v:.4f}（|误差| / 该列标准差）")

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].bar(list(results.keys()), list(results.values()),
            color=['#4C72B0', '#DD8452', '#55A868', '#C44E52'])
axes[0].set_ylabel("缺失位置的相对误差（|误差| / 列标准差）")
axes[0].set_title("图1 · 四种填充策略的还原误差（越低越好）")
for i, v in enumerate(results.values()):
    axes[0].text(i, v, f"{v:.3f}", ha='center', va='bottom', fontsize=9)

col = 0   # MedInc
axes[1].hist(X_small[:, col], bins=40, alpha=.5, label='原始', color='gray')
axes[1].hist(filled_iter[:, col], bins=40, alpha=.5, label='迭代填充后', color='#C44E52')
axes[1].set_title(f"图2 · 第 {col} 列（{housing.feature_names[col]}）填充前后的分布")
axes[1].set_xlabel("取值"); axes[1].set_ylabel("频数"); axes[1].legend()
fig.tight_layout()
fig.savefig(IMG_DIR / "ch07_fig1_imputation.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 4. 异常值检测（p63–86）：四种方法对比
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("3. 异常值检测（课件 p63–86）")
# 课件 p63 的两个数据集：Dataset0 = 单簇 + 均匀噪声；Dataset1 = 双簇 + 均匀噪声
Normal = np.random.normal(loc=0.0, scale=1.0, size=(300, 2))
Outlier = np.random.uniform(low=-4.0, high=4.0, size=(100, 2))
Dataset0 = np.concatenate([Normal, Outlier])
Normal_0 = np.random.normal(loc=0.0, scale=1.0, size=(300, 2))
Normal_1 = np.random.normal(loc=6.0, scale=1.0, size=(300, 2))
Outlier1 = np.random.uniform(low=-10.0, high=10.0, size=(100, 2))
Dataset1 = np.concatenate([Normal_0, Normal_1, Outlier1])
print("Dataset0.shape =", Dataset0.shape, "| Dataset1.shape =", Dataset1.shape)

detectors = [
    ("EllipticEnvelope", lambda: EllipticEnvelope(contamination=0.1, random_state=SEED)),
    ("OneClassSVM", lambda: OneClassSVM(kernel='rbf', nu=0.2)),
    ("IsolationForest", lambda: IsolationForest(n_estimators=100, contamination=0.1,
                                                random_state=SEED)),
    ("LocalOutlierFactor", lambda: LocalOutlierFactor(n_neighbors=20, contamination=0.1)),
]
fig, axes = plt.subplots(2, 5, figsize=(18, 7.4))
for row, (D, name) in enumerate([(Dataset0, "Dataset0（单簇）"), (Dataset1, "Dataset1（双簇）")]):
    axes[row, 0].scatter(D[:, 0], D[:, 1], s=12, c='#4C72B0', alpha=.7)
    axes[row, 0].set_title(f"{name} 原始数据", fontsize=10)
    for col, (dname, maker) in enumerate(detectors, start=1):
        prog = maker()
        pred = prog.fit_predict(D)          # LOF 用 fit_predict，其余也可
        n_out = int((pred == -1).sum())
        print(f"  {name} · {dname:<20} 判为异常 {n_out} 个")
        axes[row, col].scatter(D[:, 0], D[:, 1], c=pred, cmap='coolwarm', s=12)
        axes[row, col].set_title(f"{dname}\n异常点 {n_out} 个", fontsize=9)
for ax in axes.ravel():
    ax.set_xticks([]); ax.set_yticks([])
fig.suptitle("图3 · 四种异常值检测方法（红色 = 判为异常，contamination=0.1）")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch07_fig2_outlier.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 5. 特征选择：VarianceThreshold / 相关系数 / 互信息
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("4. 特征选择（课件 p111–140）")
# p113 原例
FeatureMatrix = np.array([[0, 0, 1], [0, 1, 2], [0, 2, 3]])
selector = VarianceThreshold(threshold=0.0001)
print("VarianceThreshold 前:\n", FeatureMatrix)
print("后:\n", selector.fit_transform(FeatureMatrix))
print("每列方差:", FeatureMatrix.var(axis=0), "→ 第 0 列方差为 0，被删")

# 真实数据：相关系数矩阵 + 互信息
feature_names = housing.feature_names
corr = np.corrcoef(X_small.T)
fig, axes = plt.subplots(1, 2, figsize=(13, 5))
im = axes[0].imshow(corr, cmap='coolwarm', vmin=-1, vmax=1)
axes[0].set_xticks(range(len(feature_names))); axes[0].set_xticklabels(feature_names, rotation=45, ha='right')
axes[0].set_yticks(range(len(feature_names))); axes[0].set_yticklabels(feature_names)
for i in range(len(feature_names)):
    for j in range(len(feature_names)):
        axes[0].text(j, i, f"{corr[i, j]:.2f}", ha='center', va='center', fontsize=7)
axes[0].set_title("图4 · 特征间相关系数矩阵（p115–121）")
fig.colorbar(im, ax=axes[0], fraction=0.046)

mi = mutual_info_regression(X_small, housing.target[:2000], random_state=SEED)
order = np.argsort(mi)
axes[1].barh(np.array(feature_names)[order], mi[order], color='#55A868')
axes[1].set_xlabel("互信息得分（与房价的关系强度）")
axes[1].set_title("图5 · 各特征与目标值的互信息（p129）")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch07_fig3_corr_mi.png", dpi=120, bbox_inches="tight")
plt.close(fig)
print("互信息得分:")
for n, v in sorted(zip(feature_names, mi), key=lambda t: -t[1]):
    print(f"  {n:<12} {v:.4f}")

# ══════════════════════════════════════════════════════════════
# 6. SelectKBest 三种打分函数对比（p137–138）
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("5. SelectKBest（课件 p137–140）")
Features_numpy, Labels_numpy = make_classification(
    n_samples=10000, n_features=30, n_classes=2, n_informative=20, n_redundant=10,
    n_clusters_per_class=3, weights=[0.4, 0.6], random_state=1, flip_y=0.01)
for name, scorer, X_use in [("mutual_info_classif", mutual_info_classif, Features_numpy),
                             ("f_classif", f_classif, Features_numpy),
                             ("chi2", chi2, np.abs(Features_numpy))]:
    out = SelectKBest(scorer, k=10).fit_transform(X_use, Labels_numpy)
    print(f"  {name:<20} 形状 {out.shape}")

sel = SelectKBest(mutual_info_classif, k=10).fit(Features_numpy, Labels_numpy)
idx = np.sort(sel.get_support(indices=True))
print("被选中的特征下标（get_support 直接给出，比课件 p140 的差值法更稳）:", idx.tolist())

print("\n图片已保存到:", IMG_DIR)
