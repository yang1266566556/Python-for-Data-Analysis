# -*- coding: utf-8 -*-
"""
第4章（下）分类质量评价与不平衡分类
对应课件：ch04b 第4章 分类质量评价与不平衡分类
  p31   混淆矩阵（新冠检测案例）
  p36–39 查准率 / 查全率
  p40–47 P-R 曲线
  p48–52 F1 得分、average 参数（p60–62）
  p53–57 ROC 曲线
  p59   accuracy_score 打印四种分类器
  p82   class_weight 在决策树中的实战
  p84–99 样本重采样

本脚本把"指标计算 → 曲线 → 不平衡处理"串成一条可运行的流水线。
与课件差异：新冠检测数据未提供，改用 sklearn 自带 breast_cancer（569×30，二分类，
恶性 212 / 良性 357，天然轻度不平衡），并在 §3 用 make_classification 造一个
9:1 的强不平衡数据集复现 p82 的 class_weight 实验。
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import load_breast_cancer, make_classification
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (accuracy_score, confusion_matrix, precision_score,
                             recall_score, f1_score, classification_report,
                             roc_curve, auc, precision_recall_curve,
                             average_precision_score)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)
SEED = 42

# ══════════════════════════════════════════════════════════════
# 1. 二分类数据：breast_cancer
# ══════════════════════════════════════════════════════════════
data = load_breast_cancer()
X, y = data.data, data.target          # 0 = malignant（恶性）, 1 = benign（良性）
print("X.shape =", X.shape, "| 类别计数:", np.bincount(y))
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=SEED, stratify=y)

model = LogisticRegression(max_iter=5000)
model.fit(X_train, y_train)
y_pred = model.predict(X_test)
y_score = model.predict_proba(X_test)[:, 1]     # 正类（benign）的概率，画曲线要用它

# ══════════════════════════════════════════════════════════════
# 2. 混淆矩阵（p31）
# ══════════════════════════════════════════════════════════════
cm = confusion_matrix(y_test, y_pred)
tn, fp, fn, tp = cm.ravel()
print("\n── [p31] 混淆矩阵 ──")
print(cm)
print(f"TN={tn}  FP={fp}  FN={fn}  TP={tp}")

fig, ax = plt.subplots(figsize=(4.6, 4))
im = ax.imshow(cm, cmap='Blues')
ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
ax.set_xticklabels(['预测 恶性(0)', '预测 良性(1)'])
ax.set_yticklabels(['真实 恶性(0)', '真实 良性(1)'])
for i in range(2):
    for j in range(2):
        ax.text(j, i, cm[i, j], ha='center', va='center', fontsize=16,
                color='white' if cm[i, j] > cm.max() / 2 else 'black')
ax.set_title("图1 · 混淆矩阵（breast_cancer，逻辑回归）")
fig.colorbar(im, ax=ax, fraction=0.046)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch04_fig3_confusion_matrix.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 3. 查准率 / 查全率 / F1（p36–52）
# ══════════════════════════════════════════════════════════════
print("\n── [p36–52] 四项指标 ──")
print(f"Accuracy  = {accuracy_score(y_test, y_pred):.4f}")
print(f"Precision = {precision_score(y_test, y_pred):.4f}   TP/(TP+FP)")
print(f"Recall    = {recall_score(y_test, y_pred):.4f}   TP/(TP+FN)")
print(f"F1        = {f1_score(y_test, y_pred):.4f}   2PR/(P+R)")
print("\nclassification_report:")
print(classification_report(y_test, y_pred, target_names=['malignant', 'benign'], digits=4))

# ══════════════════════════════════════════════════════════════
# 4. P-R 曲线与 ROC 曲线（p40–57）
# ══════════════════════════════════════════════════════════════
fpr, tpr, _ = roc_curve(y_test, y_score)
roc_auc = auc(fpr, tpr)
prec, rec, _ = precision_recall_curve(y_test, y_score)
ap = average_precision_score(y_test, y_score)
print(f"\n── [p55] ROC AUC = {roc_auc:.4f} | AP (P-R 曲线下面积) = {ap:.4f}")

fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
axes[0].plot(fpr, tpr, color='#C44E52', lw=2, label=f'Logistic (AUC={roc_auc:.3f})')
axes[0].plot([0, 1], [0, 1], 'k--', lw=1, label='No Skill（随机猜测）')
axes[0].set_xlabel("假正例率 FPR"); axes[0].set_ylabel("真正例率 TPR")
axes[0].set_title("ROC 曲线"); axes[0].legend(loc='lower right'); axes[0].grid(alpha=.3)

axes[1].plot(rec, prec, color='#4C72B0', lw=2, label=f'Logistic (AP={ap:.3f})')
axes[1].axhline(y_test.mean(), color='k', ls='--', lw=1, label='正类占比基线')
axes[1].set_xlabel("查全率 Recall"); axes[1].set_ylabel("查准率 Precision")
axes[1].set_title("P-R 曲线"); axes[1].legend(loc='lower left'); axes[1].grid(alpha=.3)
fig.suptitle("图2 · ROC 曲线与 P-R 曲线（阈值从 0 扫到 1 得到）")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch04_fig4_roc_pr.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 5. 阈值移动：观察 P/R/F1 的此消彼长（p57「寻找平衡点」）
# ══════════════════════════════════════════════════════════════
thresholds = np.linspace(0.05, 0.95, 19)
rows = []
for t in thresholds:
    pred_t = (y_score >= t).astype(int)
    rows.append([precision_score(y_test, pred_t, zero_division=0),
                 recall_score(y_test, pred_t, zero_division=0),
                 f1_score(y_test, pred_t, zero_division=0)])
rows = np.array(rows)
best = thresholds[np.argmax(rows[:, 2])]
print(f"\n── [p57] F1 最大的阈值 = {best:.2f}  (F1={rows[:, 2].max():.4f})")

fig, ax = plt.subplots(figsize=(7, 4.2))
ax.plot(thresholds, rows[:, 0], 'o-', ms=3, label='Precision')
ax.plot(thresholds, rows[:, 1], 's-', ms=3, label='Recall')
ax.plot(thresholds, rows[:, 2], '^-', ms=3, label='F1')
ax.axvline(best, color='gray', ls='--', lw=1)
ax.text(best + 0.01, 0.05, f"F1 最大 @ {best:.2f}", fontsize=9, color='gray')
ax.set_xlabel("判定阈值（y_score ≥ 阈值 → 判为正类）")
ax.set_ylabel("指标值")
ax.set_title("图3 · 阈值移动如何改变查准率 / 查全率 / F1")
ax.legend(); ax.grid(alpha=.3)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch04_fig5_threshold_sweep.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 6. 多分类的 average 参数（p60–62）
# ══════════════════════════════════════════════════════════════
from sklearn.datasets import load_iris
from sklearn.neighbors import KNeighborsClassifier

Xi, yi = load_iris(return_X_y=True)
Xi_tr, Xi_te, yi_tr, yi_te = train_test_split(Xi, yi, test_size=0.3, random_state=SEED, stratify=yi)
knn = KNeighborsClassifier(n_neighbors=5).fit(Xi_tr, yi_tr)
yi_pred = knn.predict(Xi_te)
print("\n── [p60–62] 多分类 F1 的 average 参数 ──")
for avg in ['micro', 'macro', 'weighted']:
    print(f"average='{avg}': F1 = {f1_score(yi_te, yi_pred, average=avg):.4f}")

# ══════════════════════════════════════════════════════════════
# 7. 不平衡分类：class_weight（p82）
# ══════════════════════════════════════════════════════════════
Xb, yb = make_classification(n_samples=4000, n_features=20, n_informative=6,
                             n_redundant=4, weights=[0.9, 0.1],
                             flip_y=0.02, class_sep=1.0, random_state=SEED)
print("\n── [p82] 强不平衡数据集 ──")
print("类别计数:", np.bincount(yb), f"→ 少数类占比 {yb.mean():.3f}")
Xb_tr, Xb_te, yb_tr, yb_te = train_test_split(Xb, yb, test_size=0.3, random_state=SEED, stratify=yb)

settings = [("class_weight=None", None),
            ("class_weight={0:1,1:2}", {0: 1, 1: 2}),
            ("class_weight={0:1,1:9}", {0: 1, 1: 9}),
            ("class_weight='balanced'", 'balanced')]
res = []
for name, cw in settings:
    clf = DecisionTreeClassifier(criterion='entropy', max_depth=4,
                                 min_samples_leaf=10, class_weight=cw, random_state=SEED)
    clf.fit(Xb_tr, yb_tr)
    p = clf.predict(Xb_te)
    res.append([accuracy_score(yb_te, p), precision_score(yb_te, p, zero_division=0),
                recall_score(yb_te, p, zero_division=0), f1_score(yb_te, p, zero_division=0)])
    print(f"{name:<28} Acc={res[-1][0]:.4f}  P={res[-1][1]:.4f}  R={res[-1][2]:.4f}  F1={res[-1][3]:.4f}")
res = np.array(res)

labels = ['None', '{0:1,1:2}', '{0:1,1:9}', "'balanced'"]
x = np.arange(len(labels)); w = 0.2
fig, ax = plt.subplots(figsize=(8, 4.4))
for i, (metric, color) in enumerate(zip(['Accuracy', 'Precision', 'Recall', 'F1'],
                                        ['#4C72B0', '#DD8452', '#55A868', '#C44E52'])):
    ax.bar(x + (i - 1.5) * w, res[:, i], width=w, label=metric, color=color)
ax.set_xticks(x); ax.set_xticklabels(labels)
ax.set_xlabel("class_weight 设置"); ax.set_ylabel("测试集指标值")
ax.set_ylim(0, 1.05)
ax.set_title("图4 · class_weight 对不平衡分类的影响（决策树，少数类占 10%）")
ax.legend(ncol=4, fontsize=9)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch04_fig6_class_weight.png", dpi=120, bbox_inches="tight")
plt.close(fig)

print("\n图片已保存到:", IMG_DIR)
