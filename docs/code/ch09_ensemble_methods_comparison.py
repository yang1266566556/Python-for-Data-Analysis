# -*- coding: utf-8 -*-
"""
第9章 集成学习
对应课件：ch09 第9章 集成学习（135 页）
  p37–56  Bagging：从零实现"有放回抽样训练 7 棵树 → 多数投票"（p45 / p48）
  p52     单棵决策树作为基准（benchmark）
  p55     sklearn.ensemble.BaggingClassifier 文档
  p62–70  随机森林 RandomForestClassifier
  p80–100 Boosting 原理 / AdaBoost 实战（p100 为课堂练习）
  p101–113 Gradient Boosting 原理与实战
  p115–131 Stacking（p131 为课堂练习）

与课件差异（重要）：
  * 课件 p55 的 BaggingClassifier(base_estimator=...) 在 sklearn 1.2 起改名为
    estimator=，1.4 起 base_estimator 已彻底移除 → 直接抄课件代码会报 TypeError。
  * 课件用 make_classification 造 4 类数据，本脚本沿用（n_classes=4），
    另加一个不平衡二分类任务复现 p100 课堂练习。
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import (BaggingClassifier, RandomForestClassifier,
                              AdaBoostClassifier, GradientBoostingClassifier,
                              StackingClassifier)
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, f1_score

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)
SEED = 42
rng = np.random.default_rng(SEED)

# ══════════════════════════════════════════════════════════════
# 数据（课件 p42 make_classification，4 类）
# ══════════════════════════════════════════════════════════════
Features_numpy, labels_numpy = make_classification(
    n_samples=10000, n_features=10, n_classes=4, n_redundant=2,
    n_informative=7, n_clusters_per_class=1, weights=[0.25, 0.25, 0.25, 0.25],
    random_state=SEED)
training_features, testing_features, training_labels, testing_labels = train_test_split(
    Features_numpy, labels_numpy, test_size=0.2, random_state=SEED)
print("训练集", training_features.shape, "| 测试集", testing_features.shape,
      "| 类别数", len(np.unique(labels_numpy)))

# ══════════════════════════════════════════════════════════════
# 1. 基准：单棵决策树（p52）
# ══════════════════════════════════════════════════════════════
decision_tree_program = DecisionTreeClassifier(criterion='entropy', max_depth=4,
                                               min_samples_leaf=10, random_state=SEED)
decision_tree_program.fit(training_features, training_labels)
individual_prediction = decision_tree_program.predict(testing_features)
acc_single = accuracy_score(individual_prediction, testing_labels)
print(f"\n── [p52] 单棵决策树基准 Accuracy = {acc_single:.4f}")

# ══════════════════════════════════════════════════════════════
# 2. 从零实现 Bagging（p45 / p48）：有放回抽样 + 多数投票
# ══════════════════════════════════════════════════════════════
Number_Individual_Classifier = 7
Training_Subset_size = 6000
Number_category = 4


def bagging_scratch(n_clf, subset_size=Training_Subset_size, seed=SEED):
    rng_local = np.random.default_rng(seed)
    Individual_Classifier = []
    for _ in range(n_clf):
        # training subset generation：有放回抽样（bootstrap）
        idx = rng_local.choice(np.arange(training_labels.shape[0]), size=subset_size, replace=True)
        subset = np.copy(training_features[idx])
        subset_labels = np.copy(training_labels[idx])
        tree = DecisionTreeClassifier(criterion='entropy', max_depth=4,
                                      min_samples_leaf=10, random_state=seed)
        tree.fit(subset, subset_labels)
        Individual_Classifier.append(tree)

    # testing step：每个基分类器各投一票
    Bagging_Prediction = []
    for tree in Individual_Classifier:
        Bagging_Prediction.extend(tree.predict(testing_features).tolist())
    Bagging_Prediction = np.array(Bagging_Prediction).reshape(n_clf, -1)

    # 多数投票
    Bagging_Prediction_results = []
    for i in range(Bagging_Prediction.shape[1]):
        votes = np.bincount(Bagging_Prediction[:, i], minlength=Number_category)
        Bagging_Prediction_results.append(int(np.argmax(votes)))
    return np.array(Bagging_Prediction_results), Individual_Classifier


print("\n── [p45/p48] 从零实现 Bagging ──")
for n in [1, 3, 7, 15, 31]:
    pred, _ = bagging_scratch(n)
    print(f"  基分类器 {n:>2} 个 → Accuracy = {accuracy_score(pred, testing_labels):.4f}")

# ══════════════════════════════════════════════════════════════
# 3. sklearn 各集成方法横向对比
# ══════════════════════════════════════════════════════════════
models = {
    "单棵决策树": DecisionTreeClassifier(criterion='entropy', max_depth=4,
                                          min_samples_leaf=10, random_state=SEED),
    "Bagging(7 棵树)": BaggingClassifier(estimator=DecisionTreeClassifier(
        criterion='entropy', max_depth=4, min_samples_leaf=10),
        n_estimators=7, random_state=SEED),
    "随机森林(100 棵)": RandomForestClassifier(n_estimators=100, criterion='entropy',
                                            max_depth=4, min_samples_leaf=10,
                                            random_state=SEED),
    "AdaBoost(50)": AdaBoostClassifier(n_estimators=50, random_state=SEED),
    "GradientBoosting(100)": GradientBoostingClassifier(n_estimators=100, max_depth=3,
                                                        random_state=SEED),
    "Stacking(LR 元分类器)": StackingClassifier(
        estimators=[('lr', LogisticRegression(max_iter=1000)),
                    ('knn', KNeighborsClassifier(n_neighbors=7)),
                    ('svc', SVC(probability=True, random_state=SEED))],
        final_estimator=LogisticRegression(max_iter=1000), cv=5),
}
print("\n── 各方法对比（4 分类，测试集 2000）──")
names, accs = [], []
for name, model in models.items():
    model.fit(training_features, training_labels)
    a = accuracy_score(model.predict(testing_features), testing_labels)
    names.append(name); accs.append(a)
    print(f"  {name:<24} Accuracy = {a:.4f}")

fig, ax = plt.subplots(figsize=(9, 4.4))
colors = ['#8C8C8C', '#4C72B0', '#55A868', '#DD8452', '#C44E52', '#8172B3']
bars = ax.barh(names[::-1], accs[::-1], color=colors[::-1])
ax.set_xlim(min(accs) - 0.03, 1.0)
ax.set_xlabel("测试集 Accuracy")
ax.set_title("图1 · 单模型 vs 集成模型（4 分类，make_classification 10000 样本）")
for b, a in zip(bars, accs[::-1]):
    ax.text(a + 0.001, b.get_y() + b.get_height() / 2, f"{a:.4f}", va='center', fontsize=9)
ax.grid(axis='x', alpha=.3)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch09_fig1_ensemble_compare.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 4. 基分类器数量 n_estimators 的影响
# ══════════════════════════════════════════════════════════════
print("\n── n_estimators 扫描 ──")
n_list = [1, 3, 5, 10, 20, 50, 100, 200]
curves = {"随机森林": [], "AdaBoost": [], "GradientBoosting": []}
for n in n_list:
    rf = RandomForestClassifier(n_estimators=n, criterion='entropy', max_depth=4,
                                min_samples_leaf=10, random_state=SEED).fit(training_features, training_labels)
    ab = AdaBoostClassifier(n_estimators=n, random_state=SEED).fit(training_features, training_labels)
    gb = GradientBoostingClassifier(n_estimators=n, max_depth=3, random_state=SEED).fit(training_features, training_labels)
    curves["随机森林"].append(accuracy_score(rf.predict(testing_features), testing_labels))
    curves["AdaBoost"].append(accuracy_score(ab.predict(testing_features), testing_labels))
    curves["GradientBoosting"].append(accuracy_score(gb.predict(testing_features), testing_labels))
    print(f"  n={n:<4} RF={curves['随机森林'][-1]:.4f}  "
          f"AB={curves['AdaBoost'][-1]:.4f}  GB={curves['GradientBoosting'][-1]:.4f}")

fig, ax = plt.subplots(figsize=(7.4, 4.2))
for (k, v), c in zip(curves.items(), ['#55A868', '#DD8452', '#C44E52']):
    ax.plot(n_list, v, 'o-', label=k, color=c, lw=1.8, ms=5)
ax.axhline(acc_single, color='gray', ls='--', lw=1, label=f"单棵树 {acc_single:.4f}")
ax.set_xscale('log')
ax.set_xlabel("基分类器数量 n_estimators（对数坐标）")
ax.set_ylabel("测试集 Accuracy")
ax.set_title("图2 · 集成规模的影响：随机森林很快饱和，Boosting 需要足够轮数")
ax.legend(fontsize=9); ax.grid(alpha=.3)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch09_fig2_n_estimators.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 5. 课堂练习（p100）：不平衡二分类 + F1 评价
# ══════════════════════════════════════════════════════════════
print("\n── [p100] 课堂练习：不平衡二分类 ──")
Xb, yb = make_classification(n_samples=6000, n_features=20, n_informative=6, n_redundant=4,
                             n_classes=2, weights=[0.92, 0.08], flip_y=0.02,
                             class_sep=1.0, random_state=SEED)
Xb_tr, Xb_te, yb_tr, yb_te = train_test_split(Xb, yb, test_size=0.3, random_state=SEED, stratify=yb)
print("少数类占比 =", round(yb.mean(), 3))

imb_models = {
    "决策树": DecisionTreeClassifier(criterion='entropy', max_depth=4, min_samples_leaf=10,
                                     class_weight='balanced', random_state=SEED),
    "Bagging": BaggingClassifier(estimator=DecisionTreeClassifier(max_depth=4,
                                                                  class_weight='balanced'),
                                 n_estimators=50, random_state=SEED),
    "随机森林": RandomForestClassifier(n_estimators=100, max_depth=4, min_samples_leaf=10,
                                    class_weight='balanced', random_state=SEED),
    "AdaBoost": AdaBoostClassifier(n_estimators=50, random_state=SEED),
}
f1s = []
for name, m in imb_models.items():
    m.fit(Xb_tr, yb_tr)
    f1 = f1_score(yb_te, m.predict(Xb_te))
    f1s.append(f1)
    print(f"  {name:<8} F1（少数类）= {f1:.4f}")

fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(list(imb_models.keys()), f1s, color=['#8C8C8C', '#4C72B0', '#55A868', '#DD8452'])
ax.set_ylabel("F1（少数类）"); ax.set_ylim(0, max(f1s) * 1.25)
ax.set_title("图3 · 不平衡二分类（少数类 8%）：用 F1 而不是 Accuracy 评价")
for i, v in enumerate(f1s):
    ax.text(i, v, f"{v:.3f}", ha='center', va='bottom', fontsize=10)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch09_fig3_imbalanced_ensemble.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 6. 随机森林的特征重要性（比单棵树稳定）
# ══════════════════════════════════════════════════════════════
rf_full = models["随机森林(100 棵)"]
imp_rf = rf_full.feature_importances_
imp_dt = decision_tree_program.feature_importances_
order = np.argsort(imp_rf)[::-1]
fig, ax = plt.subplots(figsize=(8, 4))
x = np.arange(len(imp_rf))
ax.bar(x - .2, imp_dt[order], width=.4, label='单棵决策树', color='#8C8C8C')
ax.bar(x + .2, imp_rf[order], width=.4, label='随机森林（100 棵平均）', color='#55A868')
ax.set_xticks(x); ax.set_xticklabels([f"x{i}" for i in order])
ax.set_xlabel("特征（按随机森林重要性排序）"); ax.set_ylabel("feature_importances_")
ax.set_title("图4 · 特征重要性：随机森林把 100 棵树的结果平均，抖动更小")
ax.legend()
fig.tight_layout()
fig.savefig(IMG_DIR / "ch09_fig4_feature_importance.png", dpi=120, bbox_inches="tight")
plt.close(fig)

print("\n图片已保存到:", IMG_DIR)
