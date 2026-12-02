# -*- coding: utf-8 -*-
"""
第4章（下）2.3 样本重采样（课件 p84–99）

课件 p84–99 是三种重采样的**示意图**（过采样复制少数类、欠采样丢弃多数类、
SMOTE 在少数类之间插值），没有可运行代码。本脚本用 imbalanced-learn 补上实现，
并与 §7.4 的 class_weight 方案放在同一份数据上对比。

依赖：imbalanced-learn（项目 environment.yml 已加入；未安装时执行
      pip install imbalanced-learn -i https://pypi.org/simple）

与课件的对应关系：
  p84–87  欠采样 / 过采样示意  → RandomUnderSampler / RandomOverSampler
  p88–99  SMOTE 插值示意       → SMOTE
  p82     class_weight         → 作为对照基线（无需重采样）
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score,
                             f1_score, confusion_matrix)
from imblearn.over_sampling import RandomOverSampler, SMOTE
from imblearn.under_sampling import RandomUnderSampler

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)
SEED = 42

# ══════════════════════════════════════════════════════════════
# 数据：与 §7.4 的 class_weight 实验完全一致，便于横向对比
# ══════════════════════════════════════════════════════════════
X, y = make_classification(n_samples=4000, n_features=20, n_informative=6,
                           n_redundant=4, weights=[0.9, 0.1],
                           flip_y=0.02, class_sep=1.0, random_state=SEED)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3,
                                          random_state=SEED, stratify=y)
print(f"训练集 {X_tr.shape} | 少数类占比 {y_tr.mean():.3f} | 测试集少数类 {int(y_te.sum())} 个")


def evaluate(name, X_fit, y_fit, class_weight=None):
    """训练决策树并返回四项指标（均以少数类为正类）。"""
    clf = DecisionTreeClassifier(criterion='entropy', max_depth=4, min_samples_leaf=10,
                                 class_weight=class_weight, random_state=SEED)
    clf.fit(X_fit, y_fit)
    pred = clf.predict(X_te)
    row = [accuracy_score(y_te, pred), precision_score(y_te, pred, zero_division=0),
           recall_score(y_te, pred, zero_division=0), f1_score(y_te, pred, zero_division=0)]
    print(f"  {name:<22} 训练样本 {len(y_fit):>5}（少数类 {int(y_fit.sum()):>4}）  "
          f"Acc={row[0]:.4f}  P={row[1]:.4f}  R={row[2]:.4f}  F1={row[3]:.4f}")
    return row, confusion_matrix(y_te, pred)


# ══════════════════════════════════════════════════════════════
# 五种策略对比
# ══════════════════════════════════════════════════════════════
print("\n── 重采样策略对比 ──")
results, names = [], []

row, _ = evaluate("基线（不处理）", X_tr, y_tr)
results.append(row); names.append("基线")

row, _ = evaluate("class_weight=balanced", X_tr, y_tr, class_weight='balanced')
results.append(row); names.append("class_weight")

X_ros, y_ros = RandomOverSampler(random_state=SEED).fit_resample(X_tr, y_tr)
row, _ = evaluate("RandomOverSampler", X_ros, y_ros)
results.append(row); names.append("过采样")

X_rus, y_rus = RandomUnderSampler(random_state=SEED).fit_resample(X_tr, y_tr)
row, _ = evaluate("RandomUnderSampler", X_rus, y_rus)
results.append(row); names.append("欠采样")

X_sm, y_sm = SMOTE(random_state=SEED, k_neighbors=5).fit_resample(X_tr, y_tr)
row, cm_sm = evaluate("SMOTE", X_sm, y_sm)
results.append(row); names.append("SMOTE")

results = np.array(results)

fig, ax = plt.subplots(figsize=(9, 4.4))
x = np.arange(len(names)); w = 0.2
for i, (metric, color) in enumerate(zip(['Accuracy', 'Precision', 'Recall', 'F1'],
                                        ['#4C72B0', '#DD8452', '#55A868', '#C44E52'])):
    ax.bar(x + (i - 1.5) * w, results[:, i], width=w, label=metric, color=color)
ax.set_xticks(x); ax.set_xticklabels(names)
ax.set_ylim(0, 1.05); ax.legend(ncol=4, fontsize=9)
ax.set_ylabel("测试集指标（少数类为正类）")
ax.set_title("图1 · 五种不平衡处理策略对比（少数类占 10.8%）")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch04_fig9_resampling.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# SMOTE 到底"造"了什么：二维可视化
# ══════════════════════════════════════════════════════════════
print("\n── SMOTE 合成样本可视化 ──")
X2, y2 = make_classification(n_samples=600, n_features=2, n_informative=2, n_redundant=0,
                             weights=[0.85, 0.15], class_sep=1.2, flip_y=0.01,
                             random_state=SEED)
X2_sm, y2_sm = SMOTE(random_state=SEED, k_neighbors=5).fit_resample(X2, y2)
print(f"  原始：多数类 {int((y2==0).sum())} / 少数类 {int((y2==1).sum())}")
print(f"  SMOTE 后：多数类 {int((y2_sm==0).sum())} / 少数类 {int((y2_sm==1).sum())}")

fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
axes[0].scatter(X2[y2 == 0, 0], X2[y2 == 0, 1], s=14, c='#4C72B0', label='多数类', alpha=.7)
axes[0].scatter(X2[y2 == 1, 0], X2[y2 == 1, 1], s=22, c='#C44E52', label='少数类', alpha=.9)
axes[0].set_title("重采样前"); axes[0].legend(fontsize=9); axes[0].grid(alpha=.3)

n_orig = len(y2)
axes[1].scatter(X2_sm[:n_orig][y2_sm[:n_orig] == 0, 0], X2_sm[:n_orig][y2_sm[:n_orig] == 0, 1],
                s=14, c='#4C72B0', label='多数类', alpha=.5)
axes[1].scatter(X2_sm[:n_orig][y2_sm[:n_orig] == 1, 0], X2_sm[:n_orig][y2_sm[:n_orig] == 1, 1],
                s=22, c='#C44E52', label='原始少数类', alpha=.9)
axes[1].scatter(X2_sm[n_orig:, 0], X2_sm[n_orig:, 1], s=22, marker='^', c='#55A868',
                label='SMOTE 合成', alpha=.9)
axes[1].set_title("SMOTE 后（绿三角为插值生成）")
axes[1].legend(fontsize=9); axes[1].grid(alpha=.3)
fig.suptitle("图2 · SMOTE 不是复制，而是在少数类的近邻之间做线性插值")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch04_fig10_smote_visual.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 提醒：重采样必须在划分之后、且只对训练集做
# ══════════════════════════════════════════════════════════════
print("\n── 常见错误：先重采样再划分 ──")
X_all_sm, y_all_sm = SMOTE(random_state=SEED).fit_resample(X, y)
Xa_tr, Xa_te, ya_tr, ya_te = train_test_split(X_all_sm, y_all_sm, test_size=0.3,
                                              random_state=SEED)
clf = DecisionTreeClassifier(max_depth=4, min_samples_leaf=10, random_state=SEED).fit(Xa_tr, ya_tr)
print(f"  先 SMOTE 再划分（错误）：F1 = {f1_score(ya_te, clf.predict(Xa_te)):.4f}"
      "   ← 测试集里混入了合成样本，指标不可信")
print("  正确做法：先划分 → 只对训练集 SMOTE（见上面的对比表）")

print("\n图片已保存到:", IMG_DIR)
