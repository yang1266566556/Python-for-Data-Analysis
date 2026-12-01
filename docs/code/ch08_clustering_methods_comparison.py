# -*- coding: utf-8 -*-
"""
第8章 聚类
对应课件：ch08 第8章 聚类（157 页）
  p32–45  K-Means 原理与实战（KMeans(n_clusters=3).fit(...).labels_）
  p47–55  簇数量选择（手肘法 / 轮廓系数）
  p57–64  K-Means 的改进（K-Means++、二分 K-Means、MiniBatch）
  p66–94  层次聚类（4 种 linkage：complete / average / single / ward）
  p96–129 谱聚类（SpectralClustering，affinity='precomputed' 的用法）
  p131–153 密度聚类 DBSCAN(eps, min_samples)
  p108–121 聚类质量评价：Rand index、互信息（mutual_info / adjusted / normalized）

与课件差异：课件数据 features_numpy 未展示来源，这里用
  make_blobs（3 簇球状）→ 对应 K-Means / 层次 / 谱聚类
  make_moons（月牙）      → 展示密度聚类的优势
两个数据集都带真实标签，才能算 Rand index / NMI。
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import dendrogram, linkage
from sklearn.cluster import KMeans, AgglomerativeClustering, SpectralClustering, DBSCAN
from sklearn.datasets import make_blobs, make_moons
from sklearn.metrics import (silhouette_score, rand_score,
                             normalized_mutual_info_score,
                             adjusted_mutual_info_score, mutual_info_score)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)
SEED = 42

blobs_X, blobs_y = make_blobs(n_samples=600, centers=3, cluster_std=1.0, random_state=SEED)
moons_X, moons_y = make_moons(n_samples=600, noise=0.06, random_state=SEED)
print("blobs:", blobs_X.shape, "| moons:", moons_X.shape)

# ══════════════════════════════════════════════════════════════
# 1. 从零实现 K-Means，观察迭代过程（p34–45）
# ══════════════════════════════════════════════════════════════
def kmeans_scratch(X, k, iters=6, seed=SEED):
    """交替执行：① 分配样本到最近质心 ② 用簇内均值更新质心。"""
    rng = np.random.default_rng(seed)
    centers = X[rng.choice(len(X), k, replace=False)]     # 随机初始化
    snaps = []
    for _ in range(iters):
        d = ((X[:, None, :] - centers[None, :, :]) ** 2).sum(-1)
        labels = d.argmin(1)
        snaps.append((centers.copy(), labels.copy()))
        for j in range(k):
            if (labels == j).any():
                centers[j] = X[labels == j].mean(0)
    d = ((X[:, None, :] - centers[None, :, :]) ** 2).sum(-1)
    snaps.append((centers.copy(), d.argmin(1)))
    return centers, snaps


centers, snaps = kmeans_scratch(blobs_X, 3)
fig, axes = plt.subplots(1, 4, figsize=(16, 4))
for ax, (i, (c, lb)) in zip(axes, [(0, snaps[0]), (1, snaps[1]), (2, snaps[3]), (3, snaps[-1])]):
    ax.scatter(blobs_X[:, 0], blobs_X[:, 1], c=lb, cmap='viridis', s=12, alpha=.8)
    ax.scatter(c[:, 0], c[:, 1], marker='X', s=180, c='red', edgecolors='k', zorder=5)
    ax.set_title(f"第 {i} 次迭代", fontsize=10)
    ax.set_xticks([]); ax.set_yticks([])
fig.suptitle("图1 · 从零实现 K-Means：红叉 = 质心，颜色 = 当前分配（质心逐步移到簇中心）")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch08_fig1_kmeans_iterations.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 2. 如何选 k：手肘法 + 轮廓系数（p47–55）
# ══════════════════════════════════════════════════════════════
ks = range(2, 9)
inertia, sil = [], []
for k in ks:
    km = KMeans(n_clusters=k, n_init=10, random_state=SEED).fit(blobs_X)
    inertia.append(km.inertia_)
    sil.append(silhouette_score(blobs_X, km.labels_))
    print(f"k={k}  簇内平方和 SSE={inertia[-1]:8.1f}  轮廓系数={sil[-1]:.4f}")

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(list(ks), inertia, 'o-', color='#4C72B0')
axes[0].set_xlabel("簇数 k"); axes[0].set_ylabel("簇内平方和 SSE（inertia_）")
axes[0].set_title("图2 · 手肘法：找 SSE 下降变缓的拐点")
axes[0].grid(alpha=.3)
axes[1].plot(list(ks), sil, 's-', color='#55A868')
best_k = list(ks)[int(np.argmax(sil))]
axes[1].axvline(best_k, color='gray', ls='--', lw=1)
axes[1].text(best_k + .1, min(sil), f"最大 @ k={best_k}", fontsize=9, color='gray')
axes[1].set_xlabel("簇数 k"); axes[1].set_ylabel("轮廓系数（越大越好，范围 −1~1）")
axes[1].set_title("图3 · 轮廓系数法")
axes[1].grid(alpha=.3)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch08_fig2_k_selection.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 3. 层次聚类：树状图 + 四种 linkage（p66–94）
# ══════════════════════════════════════════════════════════════
sub = blobs_X[:60]
fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
for ax, method in zip(axes, ['ward', 'single']):
    Z = linkage(sub, method=method)
    dendrogram(Z, ax=ax, no_labels=True)
    ax.set_title(f"linkage = '{method}'（{method == 'ward' and '簇内方差最小' or '最近样本距离'}）",
                 fontsize=10)
    ax.set_ylabel("合并时的距离")
fig.suptitle("图4 · 层次聚类的树状图：在哪个高度切一刀，就得到几个簇")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch08_fig3_dendrogram.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 4. 四种聚类方法在同一数据上的表现（p104–106 / p148）
# ══════════════════════════════════════════════════════════════
# 每个数据集用各自合适的 k / eps（课件也是"一种方法一个参数"，没有通用最优值）
configs = [
    ("球状 3 簇", blobs_X, blobs_y, dict(k=3, eps=0.6)),
    ("月牙 2 簇", moons_X, moons_y, dict(k=2, eps=0.15)),
]
fig, axes = plt.subplots(2, 4, figsize=(16, 7.2))
for row, (dname, X, y, cfg) in enumerate(configs):
    k, eps = cfg["k"], cfg["eps"]
    methods = [
        ("K-Means", lambda: KMeans(n_clusters=k, n_init=10, random_state=SEED)),
        ("Agglomerative", lambda: AgglomerativeClustering(n_clusters=k)),
        ("Spectral", lambda: SpectralClustering(n_clusters=k, random_state=SEED,
                                                affinity='nearest_neighbors')),
        (f"DBSCAN(eps={eps})", lambda: DBSCAN(eps=eps, min_samples=5)),
    ]
    for col, (name, maker) in enumerate(methods):
        model = maker()
        lb = model.fit_predict(X)
        n_cluster = len(set(lb)) - (1 if -1 in lb else 0)
        ri = rand_score(y, lb)
        nmi = normalized_mutual_info_score(y, lb)
        ax = axes[row, col]
        ax.scatter(X[:, 0], X[:, 1], c=lb, cmap='viridis', s=10)
        ax.set_title(f"{name}\n簇数={n_cluster} RI={ri:.2f} NMI={nmi:.2f}", fontsize=9)
        ax.set_xticks([]); ax.set_yticks([])
        print(f"{dname} · {name:<22} 簇数={n_cluster}  Rand={ri:.4f}  NMI={nmi:.4f}")
fig.suptitle("图5 · 同一份数据、四种方法：球状数据差别不大，月牙数据只有密度聚类能分开")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch08_fig4_methods_compare.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 5. 聚类质量评价（p108–121）
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print("聚类质量评价（p113–121）")
labels_true = [0, 0, 0, 1, 1, 1]
labels_pred = [0, 0, 1, 1, 2, 2]
print("课件 p113 示例 rand_score =", rand_score(labels_true, labels_pred))
print("课件 p118 示例 adjusted_mutual_info_score =",
      round(adjusted_mutual_info_score(labels_true, labels_pred), 4))
print("三个版本的互信息：",
      round(mutual_info_score(labels_true, labels_pred), 4),
      round(adjusted_mutual_info_score(labels_true, labels_pred), 4),
      round(normalized_mutual_info_score(labels_true, labels_pred), 4))

km3 = KMeans(n_clusters=3, n_init=10, random_state=SEED).fit(blobs_X)
hc3 = AgglomerativeClustering(n_clusters=3).fit(blobs_X)
sp3 = SpectralClustering(n_clusters=3, random_state=SEED, affinity='nearest_neighbors').fit(blobs_X)
res = {"K-Means": km3.labels_, "层次聚类": hc3.labels_, "谱聚类": sp3.labels_}
print("\n在球状 3 簇数据上比较（真实标签已知）:")
for name, lb in res.items():
    print(f"  {name:<8} Rand={rand_score(blobs_y, lb):.4f}  "
          f"NMI={normalized_mutual_info_score(blobs_y, lb):.4f}  "
          f"轮廓系数={silhouette_score(blobs_X, lb):.4f}")

fig, ax = plt.subplots(figsize=(7, 4))
names = list(res.keys())
x = np.arange(len(names))
ri = [rand_score(blobs_y, lb) for lb in res.values()]
nmi = [normalized_mutual_info_score(blobs_y, lb) for lb in res.values()]
ax.bar(x - .18, ri, width=.36, label='Rand index', color='#4C72B0')
ax.bar(x + .18, nmi, width=.36, label='NMI', color='#DD8452')
ax.set_xticks(x); ax.set_xticklabels(names)
ax.set_ylim(0, 1.1); ax.legend()
ax.set_title("图6 · 三种聚类结果与真实标签的一致性（越接近 1 越好）")
for i, (a, b) in enumerate(zip(ri, nmi)):
    ax.text(i - .18, a, f"{a:.2f}", ha='center', va='bottom', fontsize=9)
    ax.text(i + .18, b, f"{b:.2f}", ha='center', va='bottom', fontsize=9)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch08_fig5_metrics.png", dpi=120, bbox_inches="tight")
plt.close(fig)

print("\n图片已保存到:", IMG_DIR)
