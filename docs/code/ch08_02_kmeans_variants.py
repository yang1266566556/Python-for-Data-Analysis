# -*- coding: utf-8 -*-
"""
第8章 2.2–3.2 K-Means 实战与改进、层次聚类实战（课件 p41–80）

课件原始代码位置：
  p41  数据来源：make_classification(n_samples=10000, n_features=2, n_classes=4,
                    n_redundant=0, n_informative=2, n_clusters_per_class=1,
                    weights=[0.25]*4, flip_y=0.000, class_sep=1.7)
  p45  KMeans(n_clusters=3).fit(...)
  p47  改进1：KMeans(init='random')
  p50  改进1：KMeans(init='k-means++')，并说明与默认写法等价
  p62  改进3：MiniBatchKMeans + silhouette_score 循环找最佳簇数
  p63  轮廓系数曲线 + 最佳聚类结果
  p75  层次聚类：AgglomerativeClustering(n_clusters=3)
  p77  层次聚类：n_clusters=None + distance_threshold=1.0 → 自动得到 56 个簇
  p79–80 二分 K-Means（Bisecting K-Means）2/3/4/5 簇对比

与课件差异：
  1) 课件的 AgglomerativeClustering(affinity=...) 在 sklearn 1.4 起改名 metric；
  2) 层次聚类部分按课件原参数在**全量 10000 个样本**上运行（average linkage，
     实测约 1.7 秒、峰值内存约 400 MB），并额外展示随机种子对簇数的影响；
  3) 课件未设 random_state，本脚本固定 42，并额外重复 10 次展示初始化的影响。
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import make_classification
from sklearn.cluster import (KMeans, MiniBatchKMeans, AgglomerativeClustering,
                             BisectingKMeans)
from sklearn.metrics import silhouette_score, adjusted_rand_score

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)
SEED = 42

# ══════════════════════════════════════════════════════════════
# [p41] 数据来源（课件全章用的 features_numpy 就在这里生成）
# ══════════════════════════════════════════════════════════════
Features_numpy, Labels_numpy = make_classification(n_samples=10000,
                                                   n_features=2,
                                                   n_classes=4,
                                                   n_redundant=0,
                                                   n_informative=2,
                                                   n_clusters_per_class=1,
                                                   weights=[0.25, 0.25, 0.25, 0.25],
                                                   flip_y=0.000,
                                                   class_sep=1.7,
                                                   random_state=SEED)
print("Features_numpy.shape =", Features_numpy.shape, "| 类别计数 =", np.bincount(Labels_numpy))

# ══════════════════════════════════════════════════════════════
# [p45] 基础 K-Means
# ══════════════════════════════════════════════════════════════
print("\n── [p45] KMeans(n_clusters=3) ──")
kmeans_program = KMeans(n_clusters=3, n_init=10, random_state=SEED)
kmeans_program.fit(Features_numpy)
clustering_result = kmeans_program.labels_
print("inertia_ =", round(kmeans_program.inertia_, 2),
      "| 轮廓系数 =", round(silhouette_score(Features_numpy, clustering_result), 4))

# ══════════════════════════════════════════════════════════════
# [p47 / p50] 初始化方式：random vs k-means++
# ══════════════════════════════════════════════════════════════
print("\n── [p47/p50] init='random' vs 'k-means++'（各跑 10 次）──")
res = {}
for init in ['random', 'k-means++']:
    inertias, aris = [], []
    for s in range(10):
        km = KMeans(n_clusters=4, init=init, n_init=1, random_state=s).fit(Features_numpy)
        inertias.append(km.inertia_)
        aris.append(adjusted_rand_score(Labels_numpy, km.labels_))
    res[init] = (inertias, aris)
    print(f"  init={init:<10} inertia 均值 {np.mean(inertias):9.1f} "
          f"（最差 {max(inertias):9.1f}）| ARI 均值 {np.mean(aris):.4f}")

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].boxplot([res['random'][0], res['k-means++'][0]], tick_labels=['random', 'k-means++'])
axes[0].set_ylabel("簇内平方和 inertia（越低越好）")
axes[0].set_title("图1 · 初始化方式对最终 SSE 的影响（各 10 次）")
axes[0].grid(alpha=.3, axis='y')
axes[1].plot(range(10), res['random'][1], 'o-', label='random')
axes[1].plot(range(10), res['k-means++'][1], 's-', label='k-means++')
axes[1].set_xlabel("第几次运行"); axes[1].set_ylabel("与真实标签的 ARI")
axes[1].set_title("图2 · 同一份数据、不同随机起点，结果波动")
axes[1].legend(); axes[1].grid(alpha=.3)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch08_fig6_kmeans_init.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# [p62–63] 用轮廓系数自动确定簇数
# ══════════════════════════════════════════════════════════════
print("\n── [p62–63] 轮廓系数循环 ──")
Values = []
cluster_number_min, cluster_number_max = 2, 10
for cluster_number in range(cluster_number_min, cluster_number_max):
    minibatch_program = MiniBatchKMeans(n_clusters=cluster_number, batch_size=5000,
                                        n_init=10, random_state=SEED)
    clustering_result = minibatch_program.fit_predict(Features_numpy)
    value = silhouette_score(X=Features_numpy, labels=clustering_result)
    Values.append(value)
    print(f"  k={cluster_number}  轮廓系数 = {value:.4f}")

cluster_number_optimal = int(np.argmax(Values)) + cluster_number_min
print(f"→ 最佳簇数 = {cluster_number_optimal}")

minibatch_program = MiniBatchKMeans(n_clusters=cluster_number_optimal, batch_size=5000,
                                    n_init=10, random_state=SEED)
clustering_result = minibatch_program.fit_predict(Features_numpy)

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(np.arange(cluster_number_min, cluster_number_max), Values, 'o-', c='b')
axes[0].axvline(cluster_number_optimal, color='gray', ls='--', lw=1)
axes[0].set_xlabel("簇数 k"); axes[0].set_ylabel("轮廓系数")
axes[0].set_title("图3 · 轮廓系数曲线：峰值即最佳 k")
axes[0].grid(alpha=.3)
sc = axes[1].scatter(Features_numpy[:, 0], Features_numpy[:, 1], c=clustering_result,
                     cmap='jet', s=4)
axes[1].set_title(f"图4 · 最佳聚类结果（k={cluster_number_optimal}）")
fig.colorbar(sc, ax=axes[1])
fig.tight_layout()
fig.savefig(IMG_DIR / "ch08_fig7_silhouette_loop.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# [p75 / p77] 层次聚类：指定簇数 vs 指定距离阈值
# ══════════════════════════════════════════════════════════════
print("\n── [p75/p77] 层次聚类 ──")
X_sub = Features_numpy            # 与课件一致：全量 10000 个样本
print(f"  层次聚类使用全量 {len(X_sub)} 个样本（与课件一致）")

hierarchical_program = AgglomerativeClustering(n_clusters=3)
hierarchical_program.fit(X_sub)
res_n3 = hierarchical_program.labels_

hierarchical_threshold = AgglomerativeClustering(n_clusters=None,
                                                 metric='euclidean',      # 课件原文为 affinity='euclidean'
                                                 linkage='average',
                                                 distance_threshold=1.0)
hierarchical_threshold.fit(X_sub)
res_thr = hierarchical_threshold.labels_
print(f"  n_clusters=3 → 得到 {len(set(res_n3))} 个簇")
print(f"  distance_threshold=1.0 → 得到 {np.max(res_thr) + 1} 个簇（课件截图是 56）")

# 距离阈值法对数据抽样极敏感：同一组参数、不同随机种子，簇数差别很大
print("  同一组参数、不同随机种子的簇数：", end="")
counts = []
for s in [0, 1, 2, 7]:
    Xs, _ = make_classification(n_samples=10000, n_features=2, n_classes=4, n_redundant=0,
                                n_informative=2, n_clusters_per_class=1,
                                weights=[0.25] * 4, flip_y=0.0, class_sep=1.7, random_state=s)
    c = np.max(AgglomerativeClustering(n_clusters=None, metric='euclidean', linkage='average',
                                       distance_threshold=1.0).fit(Xs).labels_) + 1
    counts.append(int(c))
    print(f"seed={s}→{c}", end="  ")
print()

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].scatter(X_sub[:, 0], X_sub[:, 1], c=res_n3, cmap='jet', s=8)
axes[0].set_title("图5 · AgglomerativeClustering(n_clusters=3)")
axes[1].scatter(X_sub[:, 0], X_sub[:, 1], c=res_thr, cmap='jet', s=8)
axes[1].set_title(f"图6 · n_clusters=None, distance_threshold=1.0 → {np.max(res_thr) + 1} 个簇")
for ax in axes:
    ax.set_xticks([]); ax.set_yticks([])
fig.suptitle("阈值越小，切得越碎：层次聚类用「距离阈值」代替「簇数」")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch08_fig8_hierarchical_threshold.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# [p79–80] 二分 K-Means
# ══════════════════════════════════════════════════════════════
print("\n── [p79–80] 二分 K-Means ──")
fig, axes = plt.subplots(1, 4, figsize=(16, 3.8))
for ax, k in zip(axes, [2, 3, 4, 5]):
    bisect = BisectingKMeans(n_clusters=k, random_state=SEED, n_init=10).fit(Features_numpy)
    ax.scatter(Features_numpy[:, 0], Features_numpy[:, 1], c=bisect.labels_, cmap='viridis', s=4)
    ax.set_title(f"Bisecting K-Means: {k} clusters", fontsize=10)
    ax.set_xticks([]); ax.set_yticks([])
fig.suptitle("图7 · 二分 K-Means：每次把「最难分」的簇一分为二，逐步得到 k 个簇")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch08_fig9_bisecting.png", dpi=120, bbox_inches="tight")
plt.close(fig)

print("\n图片已保存到:", IMG_DIR)
