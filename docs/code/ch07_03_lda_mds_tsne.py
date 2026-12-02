# -*- coding: utf-8 -*-
"""
第7章 4.3–4.5 特征提取：LDA / MDS / t-SNE（课件 p191–256）

课件原始代码位置：
  p196–197  LDA 实战：LinearDiscriminantAnalysis().fit_transform(FeatureMatrix, Labels)
  p226–228  MDS 实战：MDS(n_components=2, dissimilarity='precomputed')，输入是城市距离矩阵
  p243      t-SNE 实战：TSNE(n_components=2, metric='precomputed', perplexity=2,
                            init='random', learning_rate=1.0, n_iter=10000)
  p229      课堂练习：查中国若干城市间的高铁/高速通行时间，做成距离矩阵后用 MDS 画交通连接图

与课件差异（详见学习文档 §10.6–10.8）：
  1) TSNE 的 n_iter 在 sklearn 1.5 起改名为 max_iter，直接抄会报 TypeError；
  2) AgglomerativeClustering 的 affinity 在 1.4 起改名 metric（本文件未用，见 ch08_02）；
  3) 课件的 FeatureMatrix / Distance_Matrix 未展示来源，这里用 iris 与自建城市距离矩阵；
  4) plt.show() → savefig 到 docs/assets/figures/。
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import load_iris
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.decomposition import PCA
from sklearn.manifold import MDS, TSNE

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)
SEED = 42

iris = load_iris()
FeatureMatrix, Labels = iris.data, iris.target          # (150, 4) / (150,)

# ══════════════════════════════════════════════════════════════
# 1. LDA 实战（p196–197）
# ══════════════════════════════════════════════════════════════
print("=" * 62)
print("1. LDA（课件 p196–197）")
lda_program = LinearDiscriminantAnalysis()               # 不指定 n_components
FeatureMaxtrix_new = lda_program.fit_transform(FeatureMatrix, Labels)
print("explained_variance_ratio_ =", lda_program.explained_variance_ratio_)
print("降维后形状 =", FeatureMaxtrix_new.shape)
print("前 5 行:\n", FeatureMaxtrix_new[:5].round(4))

# 二分类情形：LDA 最多降到 类别数−1 = 1 维（对应课件"只保留了1个特征"）
mask2 = Labels < 2
lda2 = LinearDiscriminantAnalysis().fit(FeatureMatrix[mask2], Labels[mask2])
X2 = lda2.transform(FeatureMatrix[mask2])
print(f"\n二分类（setosa/versicolor）：降到 {X2.shape[1]} 维，"
      f"explained_variance_ratio_ = {lda2.explained_variance_ratio_.round(4)}")

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
colors = ['#C44E52', '#55A868', '#4C72B0']
for cls, name, c in zip(range(3), iris.target_names, colors):
    axes[0].scatter(FeatureMaxtrix_new[Labels == cls, 0], FeatureMaxtrix_new[Labels == cls, 1],
                    s=22, label=name, color=c, edgecolors='k', linewidths=.3)
axes[0].set_xlabel("LD1"); axes[0].set_ylabel("LD2")
axes[0].set_title("三分类：LDA 降到 2 维（类别数−1）")
axes[0].legend(fontsize=8); axes[0].grid(alpha=.3)

for cls, name, c in zip([0, 1], iris.target_names, colors):
    axes[1].scatter(X2[Labels[mask2] == cls, 0], np.zeros((X2[Labels[mask2] == cls, 0].shape[0],)),
                    s=22, label=name, color=c, edgecolors='k', linewidths=.3)
axes[1].set_xlabel("LD1"); axes[1].set_yticks([])
axes[1].set_title("二分类：只能降到 1 维")
axes[1].legend(fontsize=8); axes[1].grid(alpha=.3)
fig.suptitle("图1 · LDA：有监督降维，最多降到「类别数−1」维")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch07_fig8_lda.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 2. MDS 实战（p226–228）：输入是"距离矩阵"
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 62)
print("2. MDS（课件 p226–228）")
Distance_Matrix = np.array([[0, 1, 2, 3],
                            [1, 0, 6, 7],
                            [2, 6, 0, 1],
                            [3, 7, 1, 0]], dtype=float)     # 4 个城市的距离
City_name = ['A', 'B', 'C', 'D']

# 课件原文：MDS(n_components=2, dissimilarity='precomputed')
# sklearn 1.9 起 dissimilarity 已弃用（1.10 移除），改名 metric；init 显式指定以消除告警
mds_program = MDS(n_components=2, metric='precomputed', init='random',
                  random_state=SEED, n_init=4)
locations = mds_program.fit_transform(Distance_Matrix)
print("MDS 坐标:\n", locations.round(3))
print("stress =", round(mds_program.stress_, 4))

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
sc = axes[0].scatter(locations[:, 0], locations[:, 1], c=np.arange(0, 4), cmap='jet', s=120)
for index in range(len(locations)):
    axes[0].text(locations[index, 0], locations[index, 1], City_name[index], fontsize=15)
axes[0].set_title("4 个城市（距离矩阵 4×4）→ 2 维")
fig.colorbar(sc, ax=axes[0])

# 扩展：对 iris 样本的欧氏距离做 MDS，与 PCA 对比
from scipy.spatial.distance import pdist, squareform
D_iris = squareform(pdist(FeatureMatrix))
mds_iris = MDS(n_components=2, metric='precomputed', init='random',
               random_state=SEED, n_init=4)
X_mds = mds_iris.fit_transform(D_iris)
X_pca = PCA(n_components=2).fit_transform(FeatureMatrix)
for cls, name, c in zip(range(3), iris.target_names, colors):
    axes[1].scatter(X_mds[Labels == cls, 0], X_mds[Labels == cls, 1],
                    s=18, label=f"MDS·{name}", color=c, alpha=.75, edgecolors='none')
axes[1].set_title("iris 的距离矩阵 → MDS（与 PCA 结果高度相似）")
axes[1].legend(fontsize=7); axes[1].grid(alpha=.3)
fig.suptitle("图2 · MDS：只给距离，也能还原出相对位置")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch07_fig9_mds.png", dpi=120, bbox_inches="tight")
plt.close(fig)

corr = np.corrcoef(X_mds[:, 0], X_pca[:, 0])[0, 1]
print(f"MDS 第 1 维与 PCA 第 1 维的相关系数 = {corr:.4f}（欧氏距离下两者等价）")

# ══════════════════════════════════════════════════════════════
# 3. t-SNE 实战（p243）
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 62)
print("3. t-SNE（课件 p243）")
# 课件写法：n_iter=10000；sklearn ≥1.5 改为 max_iter
tsne_program = TSNE(n_components=2,
                    metric='precomputed',
                    perplexity=2,
                    init='random',
                    learning_rate=1.0,
                    max_iter=10000,          # ← 课件原文为 n_iter=10000
                    random_state=SEED)
locations_tsne = tsne_program.fit_transform(Distance_Matrix)
print("t-SNE 坐标:\n", locations_tsne.round(3))

fig, axes = plt.subplots(1, 3, figsize=(15, 4))
sc = axes[0].scatter(locations_tsne[:, 0], locations_tsne[:, 1],
                     c=np.arange(0, 4), cmap='jet', s=120)
for index in range(len(locations_tsne)):
    axes[0].text(locations_tsne[index, 0], locations_tsne[index, 1],
                 City_name[index], fontsize=15)
axes[0].set_title("4 个城市 → t-SNE（perplexity=2）")
fig.colorbar(sc, ax=axes[0])

# 扩展：不同 perplexity 对结构的影响（在 iris 上，用普通特征输入）
for ax, perp in zip(axes[1:], [5, 30]):
    Xt = TSNE(n_components=2, perplexity=perp, init='pca',
              learning_rate='auto', max_iter=1000, random_state=SEED).fit_transform(FeatureMatrix)
    for cls, name, c in zip(range(3), iris.target_names, colors):
        ax.scatter(Xt[Labels == cls, 0], Xt[Labels == cls, 1], s=16, color=c,
                   label=name, alpha=.8, edgecolors='none')
    ax.set_title(f"iris · perplexity={perp}")
    ax.legend(fontsize=7); ax.grid(alpha=.3)
fig.suptitle("图3 · t-SNE：perplexity 决定「看多远的邻居」，太小会碎、太大会糊")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch07_fig10_tsne.png", dpi=120, bbox_inches="tight")
plt.close(fig)

print("\n图片已保存到:", IMG_DIR)
