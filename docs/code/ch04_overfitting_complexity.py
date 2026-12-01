# -*- coding: utf-8 -*-
"""
第4章（下）过拟合与欠拟合
对应课件：ch04b p107–117
  p110  用 SVC(C=0.1, degree=10) 循环 1000 次划分，打印训练/测试精度 → 过拟合
  p113  把 C 改成 0.001 → 加大惩罚项，训练精度下降、测试精度略升
  p114–115 预测器复杂度与精度的关系

课件原始代码有一个**逻辑错误**：循环里每次重新划分数据集，但最后打印的是
最后一次的 accuracy_SVC_training（标量），np.mean() 实际没有对 1000 次求平均。
本脚本保留原始写法（注释标出），并给出修正版：把每次结果 append 后取平均。
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split, learning_curve
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)
SEED = 42

# 课件 p110 之前的数据未展示加载代码；这里造一个"有噪声、边界不清"的二分类任务
Features_numpy, Labels_numpy = make_classification(
    n_samples=2000, n_features=20, n_informative=5, n_redundant=5,
    n_classes=2, weights=[0.5, 0.5], flip_y=0.15, class_sep=0.8, random_state=SEED)
print("Features_numpy.shape =", Features_numpy.shape)

# ══════════════════════════════════════════════════════════════
# [p110] 课件原始写法（保留，用于对比）
# ══════════════════════════════════════════════════════════════
print("\n── [p110] 课件原始写法（C=0.1, degree=10）──")
Accuracy_training = []
Accuracy_testing = []
for iteration in range(1000):
    training_features, testing_features, training_labels, testing_labels = train_test_split(
        Features_numpy, Labels_numpy, test_size=0.7)
    support_vector_program = SVC(C=0.1, kernel='poly', degree=10, tol=0.01)
    support_vector_program.fit(training_features, training_labels)

    prediction_labels_training = support_vector_program.predict(training_features)
    accuracy_SVC_training = accuracy_score(prediction_labels_training, training_labels)
    prediction_labels_testing = support_vector_program.predict(testing_features)
    accuracy_SVC_testing = accuracy_score(prediction_labels_testing, testing_labels)
    Accuracy_training.append(accuracy_SVC_training)
    Accuracy_testing.append(accuracy_SVC_testing)

# 课件原文：print(f'Training accuracy {np.mean(accuracy_SVC_training)}')
#   → accuracy_SVC_training 是标量，np.mean 等于它本身，并没有对 1000 次求平均
print(f"课件写法 np.mean(标量) = {np.mean(accuracy_SVC_training):.4f}   ← 只是最后一次的结果")
print(f"修正写法 训练精度均值 = {np.mean(Accuracy_training):.4f}")
print(f"修正写法 测试精度均值 = {np.mean(Accuracy_testing):.4f}")
print(f"两者差距（过拟合程度）= {np.mean(Accuracy_training) - np.mean(Accuracy_testing):.4f}")

# ══════════════════════════════════════════════════════════════
# [p113] C 从 0.1 改成 0.001：加大惩罚 → 模型变简单
# ══════════════════════════════════════════════════════════════
print("\n── [p113] C=0.001 对比 ──")
acc_tr2, acc_te2 = [], []
for iteration in range(300):          # 300 次足够稳定，节省时间
    tr_x, te_x, tr_y, te_y = train_test_split(Features_numpy, Labels_numpy,
                                              test_size=0.7, random_state=iteration)
    m = SVC(C=0.001, kernel='poly', degree=10, tol=0.01).fit(tr_x, tr_y)
    acc_tr2.append(accuracy_score(m.predict(tr_x), tr_y))
    acc_te2.append(accuracy_score(m.predict(te_x), te_y))
print(f"C=0.001  训练精度均值 = {np.mean(acc_tr2):.4f}")
print(f"C=0.001  测试精度均值 = {np.mean(acc_te2):.4f}")

# ══════════════════════════════════════════════════════════════
# [p114–115] 复杂度扫描：degree × C 网格 → 训练/测试精度
# ══════════════════════════════════════════════════════════════
print("\n── [p114] 复杂度扫描 ──")
X_tr, X_te, y_tr, y_te = train_test_split(Features_numpy, Labels_numpy,
                                          test_size=0.3, random_state=SEED, stratify=Labels_numpy)
Cs = [1e-3, 1e-2, 1e-1, 1, 10, 100]
degrees = [1, 3, 5, 8]
grid_train, grid_test = np.zeros((len(degrees), len(Cs))), np.zeros((len(degrees), len(Cs)))
for i, d in enumerate(degrees):
    for j, c in enumerate(Cs):
        m = SVC(C=c, kernel='poly', degree=d, gamma='scale', tol=1e-4).fit(X_tr, y_tr)
        grid_train[i, j] = accuracy_score(m.predict(X_tr), y_tr)
        grid_test[i, j] = accuracy_score(m.predict(X_te), y_te)
    print(f"degree={d}: 训练 {grid_train[i].round(3)} | 测试 {grid_test[i].round(3)}")

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
for ax, grid, title in zip(axes, [grid_train, grid_test], ['训练集精度', '测试集精度']):
    im = ax.imshow(grid, cmap='viridis', vmin=0.5, vmax=1.0, aspect='auto')
    ax.set_xticks(range(len(Cs))); ax.set_xticklabels([f"{c:g}" for c in Cs])
    ax.set_yticks(range(len(degrees))); ax.set_yticklabels([f"degree={d}" for d in degrees])
    ax.set_xlabel("C（惩罚系数的倒数：C 越大越复杂）")
    ax.set_title(title)
    for i in range(grid.shape[0]):
        for j in range(grid.shape[1]):
            ax.text(j, i, f"{grid[i, j]:.2f}", ha='center', va='center', fontsize=8,
                    color='white' if grid[i, j] < 0.85 else 'black')
    fig.colorbar(im, ax=ax, fraction=0.046)
fig.suptitle("图1 · 模型复杂度（degree × C）与精度的关系：左=训练，右=测试")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch04_fig7_complexity_grid.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 扩展 E1：学习曲线（样本量 vs 精度）
# ══════════════════════════════════════════════════════════════
print("\n── 扩展 E1：学习曲线 ──")
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
for ax, (name, est) in zip(axes, [("决策树（max_depth=None，容易过拟合）",
                                   DecisionTreeClassifier(random_state=SEED)),
                                  ("决策树（max_depth=3，偏简单）",
                                   DecisionTreeClassifier(max_depth=3, random_state=SEED))]):
    sizes, tr_scores, te_scores = learning_curve(
        est, Features_numpy, Labels_numpy, cv=5, train_sizes=np.linspace(0.1, 1.0, 8),
        scoring='accuracy', random_state=SEED)
    ax.plot(sizes, tr_scores.mean(1), 'o-', label='训练集')
    ax.plot(sizes, te_scores.mean(1), 's-', label='交叉验证')
    ax.fill_between(sizes, tr_scores.mean(1) - tr_scores.std(1),
                    tr_scores.mean(1) + tr_scores.std(1), alpha=.15)
    ax.fill_between(sizes, te_scores.mean(1) - te_scores.std(1),
                    te_scores.mean(1) + te_scores.std(1), alpha=.15)
    ax.set_title(name, fontsize=10); ax.set_xlabel("训练样本数"); ax.set_ylabel("Accuracy")
    ax.legend(fontsize=9); ax.grid(alpha=.3)
    print(f"{name[:12]}  末点训练={tr_scores.mean(1)[-1]:.3f}  末点验证={te_scores.mean(1)[-1]:.3f}")
fig.suptitle("图2 · 学习曲线：训练/验证精度随样本量的变化")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch04_fig8_learning_curve.png", dpi=120, bbox_inches="tight")
plt.close(fig)

print("\n图片已保存到:", IMG_DIR)
