# -*- coding: utf-8 -*-
"""
第7章 数据预处理（下）· 特征提取：主成分分析
对应课件：ch07 第7章
  p158–189 特征提取的意义、PCA 原理
  p185     PCA 实战：PCA() → fit → transform → explained_variance_ratio_
  p190     课堂练习：对波士顿房价 / 鸢尾花做 PCA，保留 60% / 75% / 90% 方差，
           判断不同数量特征对决策树预测器的影响
  p202–204 LDA / 多维缩放 MDS（原理页）
  p244–255 T-SNE（原理页）

课件 p185 的输出 `[9.99e-01 8.60e-04 2.80e-08] (20, 3)` 说明它用的数据是
"20 个样本、3 个特征"，且第一主成分解释了 99.9% 的方差。
本脚本在三个层次上展开：鸢尾花（4 维、3 类）→ 房价（8 维、回归）→ 手写数字（64 维、可目视重建）。
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.datasets import load_iris, load_digits, fetch_california_housing
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.metrics import accuracy_score, mean_squared_error

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)
SEED = 42

# ══════════════════════════════════════════════════════════════
# 1. 鸢尾花 PCA（4 维 → 2 维）
# ══════════════════════════════════════════════════════════════
iris = load_iris()
FeatureMatrix, Labels = iris.data, iris.target
print("FeatureMatrix.shape =", FeatureMatrix.shape)

pca_program = PCA()
pca_program.fit(FeatureMatrix)
FeatureMatrix_new = pca_program.transform(FeatureMatrix)
variance = pca_program.explained_variance_ratio_
print("explained_variance_ratio_ =", variance.round(4))
print("累计方差 =", np.cumsum(variance).round(4))
print("FeatureMatrix_new.shape =", FeatureMatrix_new.shape)

fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
axes[0].bar(range(1, len(variance) + 1), variance, color='#4C72B0', label='单个主成分')
axes[0].plot(range(1, len(variance) + 1), np.cumsum(variance), 'o-', color='#C44E52',
             label='累计解释方差')
axes[0].axhline(0.95, color='gray', ls='--', lw=1)
axes[0].text(4.1, 0.955, "95%", fontsize=9, color='gray', ha='right')
axes[0].set_xlabel("主成分序号"); axes[0].set_ylabel("解释方差比例")
axes[0].set_title("图1 · 鸢尾花：各主成分解释的方差")
axes[0].legend(fontsize=9); axes[0].grid(alpha=.3)
for i, v in enumerate(variance, 1):
    axes[0].text(i, v + .01, f"{v:.2f}", ha='center', fontsize=9)

for cls, name, color in zip(range(3), iris.target_names, ['#C44E52', '#55A868', '#4C72B0']):
    axes[1].scatter(FeatureMatrix_new[Labels == cls, 0], FeatureMatrix_new[Labels == cls, 1],
                    s=22, label=name, color=color, edgecolors='k', linewidths=.3)
axes[1].set_xlabel(f"PC1（{variance[0]:.1%} 方差）")
axes[1].set_ylabel(f"PC2（{variance[1]:.1%} 方差）")
axes[1].set_title("图2 · 降到 2 维后仍能分开三类")
axes[1].legend(fontsize=9); axes[1].grid(alpha=.3)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch07_fig4_pca_iris.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 2. 课堂练习（p190）：保留 60% / 75% / 90% 方差对决策树的影响
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("课堂练习 p190：方差保留比例 → 特征数 → 决策树精度")

Xi_tr, Xi_te, yi_tr, yi_te = train_test_split(FeatureMatrix, Labels, test_size=0.3,
                                              random_state=SEED, stratify=Labels)
base_acc = accuracy_score(DecisionTreeClassifier(random_state=SEED).fit(Xi_tr, yi_tr).predict(Xi_te), yi_te)
print(f"不降维（4 维）Accuracy = {base_acc:.4f}")

rows = []
for ratio in [0.60, 0.75, 0.90, 0.95]:
    p = PCA(n_components=ratio).fit(Xi_tr)          # 只在训练集上 fit！
    Xi_tr_p, Xi_te_p = p.transform(Xi_tr), p.transform(Xi_te)
    acc = accuracy_score(DecisionTreeClassifier(random_state=SEED).fit(Xi_tr_p, yi_tr).predict(Xi_te_p), yi_te)
    rows.append((ratio, p.n_components_, acc))
    print(f"保留 {ratio:.0%} 方差 → {p.n_components_} 维 → Accuracy = {acc:.4f}")

# 房价（回归任务）—— 先看"不标准化"会发生什么
housing = fetch_california_housing(download_if_missing=False)
Xh_tr, Xh_te, yh_tr, yh_te = train_test_split(housing.data, housing.target,
                                              test_size=0.2, random_state=SEED)
mse_base = mean_squared_error(yh_te, DecisionTreeRegressor(max_depth=10, random_state=SEED)
                              .fit(Xh_tr, yh_tr).predict(Xh_te))
print(f"\n房价不降维（8 维）MSE = {mse_base:.4f}")

# ⚠ 课件没强调的一点：PCA 对量纲极其敏感。
#   Population 的量级是 10^4，MedInc 是 10^0，不标准化时第一主成分几乎就等于 Population。
pca_raw = PCA().fit(Xh_tr)
print("未标准化时 explained_variance_ratio_ =", pca_raw.explained_variance_ratio_.round(4))
print("→ 第 1 主成分就解释了 99% 以上，看起来'降维很成功'，其实是量纲在主导")

scaler_h = StandardScaler().fit(Xh_tr)
Xh_tr_s, Xh_te_s = scaler_h.transform(Xh_tr), scaler_h.transform(Xh_te)
pca_std = PCA().fit(Xh_tr_s)
print("标准化后 explained_variance_ratio_ =", pca_std.explained_variance_ratio_.round(4))

rows_h = []
for ratio in [0.60, 0.75, 0.90, 0.99]:
    p = PCA(n_components=ratio).fit(Xh_tr_s)      # 标准化后再 PCA
    mse = mean_squared_error(yh_te, DecisionTreeRegressor(max_depth=10, random_state=SEED)
                             .fit(p.transform(Xh_tr_s), yh_tr).predict(p.transform(Xh_te_s)))
    rows_h.append((ratio, p.n_components_, mse))
    print(f"标准化 + 保留 {ratio:.0%} 方差 → {p.n_components_} 维 → MSE = {mse:.4f}")

fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
axes[0].bar([f"{r:.0%}\n({n}维)" for r, n, _ in rows], [a for *_, a in rows], color='#55A868')
axes[0].axhline(base_acc, color='gray', ls='--', lw=1, label=f"不降维 {base_acc:.3f}")
axes[0].set_ylabel("测试集 Accuracy"); axes[0].set_title("图3 · 鸢尾花：PCA 保留方差 vs 决策树精度")
axes[0].legend(fontsize=9); axes[0].set_ylim(0.8, 1.02)
for i, (*_, a) in enumerate(rows):
    axes[0].text(i, a, f"{a:.3f}", ha='center', va='bottom', fontsize=9)

axes[1].bar([f"{r:.0%}\n({n}维)" for r, n, _ in rows_h], [m for *_, m in rows_h], color='#DD8452')
axes[1].axhline(mse_base, color='gray', ls='--', lw=1, label=f"不降维 {mse_base:.3f}")
axes[1].set_ylabel("测试集 MSE"); axes[1].set_title("图4 · 房价（先标准化）：PCA 保留方差 vs 决策树 MSE")
axes[1].legend(fontsize=9)
for i, (*_, m) in enumerate(rows_h):
    axes[1].text(i, m, f"{m:.3f}", ha='center', va='bottom', fontsize=9)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch07_fig5_pca_exercise.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 3. 手写数字：用重建误差直观理解"主成分保留了多少信息"
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("扩展：8×8 手写数字的 PCA 重建")
digits = load_digits()
X_d, y_d = digits.data, digits.target           # (1797, 64)
print("X_d.shape =", X_d.shape)
pca_full = PCA().fit(X_d)
cum = np.cumsum(pca_full.explained_variance_ratio_)
n90 = int(np.searchsorted(cum, 0.90) + 1)
print(f"保留 90% 方差需要 {n90} 个主成分（原 64 维）")

ks = [2, 5, 10, 20, 40]
sample = X_d[0]
fig, axes = plt.subplots(1, len(ks) + 2, figsize=(15, 3))
axes[0].imshow(sample.reshape(8, 8), cmap='gray_r')
axes[0].set_title(f"原图（{y_d[0]}）", fontsize=9)
axes[0].axis('off')
for i, k in enumerate(ks, start=1):
    p = PCA(n_components=k).fit(X_d)
    rec = p.inverse_transform(p.transform(sample.reshape(1, -1)))
    err = np.linalg.norm(rec - sample) / np.linalg.norm(sample)
    axes[i].imshow(rec.reshape(8, 8), cmap='gray_r')
    axes[i].set_title(f"k={k}\n相对误差 {err:.2f}", fontsize=9)
    axes[i].axis('off')
axes[-1].plot(range(1, 65), cum, 'o-', ms=2)
axes[-1].axhline(0.9, color='gray', ls='--', lw=1)
axes[-1].set_xlabel("主成分个数"); axes[-1].set_ylabel("累计方差")
axes[-1].set_title("累计解释方差", fontsize=9); axes[-1].grid(alpha=.3)
fig.suptitle("图5 · 用 k 个主成分重建同一个数字：k 越大越清晰")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch07_fig6_pca_reconstruct.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 4. PCA vs LDA（p202）：有监督的降维更"会分"
# ══════════════════════════════════════════════════════════════
lda = LinearDiscriminantAnalysis(n_components=2).fit(FeatureMatrix, Labels)
X_lda = lda.transform(FeatureMatrix)
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
for cls, name, color in zip(range(3), iris.target_names, ['#C44E52', '#55A868', '#4C72B0']):
    axes[0].scatter(FeatureMatrix_new[Labels == cls, 0], FeatureMatrix_new[Labels == cls, 1],
                    s=20, label=name, color=color, edgecolors='k', linewidths=.3)
    axes[1].scatter(X_lda[Labels == cls, 0], X_lda[Labels == cls, 1],
                    s=20, label=name, color=color, edgecolors='k', linewidths=.3)
axes[0].set_title("PCA：无监督，最大化方差")
axes[1].set_title("LDA：有监督，最大化类间/类内比")
for ax in axes:
    ax.legend(fontsize=8); ax.grid(alpha=.3)
fig.suptitle("图6 · 同样是降到 2 维，PCA 与 LDA 的差别（鸢尾花）")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch07_fig7_pca_vs_lda.png", dpi=120, bbox_inches="tight")
plt.close(fig)

print("\n图片已保存到:", IMG_DIR)
