# -*- coding: utf-8 -*-
"""
第9章 4.2 Stacking 实战：从零实现（课件 p124–129）

课件原始代码分四步：
  p124  定义 7 个基学习器：2 棵决策树、2 个随机森林、1 个 AdaBoost、2 个 GradientBoosting
  p126  对每个基学习器：有放回抽样 6000 个样本训练
  p127  用基学习器的预测结果拼成元特征矩阵 (6000, 7)，训练 LogisticRegression 元学习器
  p129  同上，加中文批注（元学习器的训练）

与课件差异：
  1) AdaBoostClassifier(base_estimator=...) 在 sklearn 1.4 起改名 estimator=，直接抄会 TypeError；
  2) LogisticRegression(penalty='none') 在 sklearn 1.9 里 penalty=None 也已被弃用，
     等价写法是 C=np.inf（penalty 参数将在 1.10 移除）；
  3) 课件用同一份 bootstrap 子集既训练基学习器、又生成元特征，存在信息泄漏；
     本脚本保留课件写法（便于对照），同时给出 5 折交叉生成元特征的修正版做对比。
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import (RandomForestClassifier, AdaBoostClassifier,
                              GradientBoostingClassifier, HistGradientBoostingClassifier,
                              StackingClassifier)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)
SEED = 42
rng = np.random.default_rng(SEED)

# ══════════════════════════════════════════════════════════════
# 数据（与课件 p42 同设置：10 特征、4 类）
# ══════════════════════════════════════════════════════════════
features_numpy, labels_numpy = make_classification(
    n_samples=10000, n_features=10, n_classes=4, n_redundant=2,
    n_informative=7, n_clusters_per_class=1, weights=[0.25, 0.25, 0.25, 0.25],
    random_state=SEED)
training_features, testing_features, training_labels, testing_labels = train_test_split(
    features_numpy, labels_numpy, test_size=0.2, random_state=SEED)
print("训练集", training_features.shape, "| 测试集", testing_features.shape)

Training_Subset_size = 6000

# ══════════════════════════════════════════════════════════════
# [p124] 定义基学习器
# ══════════════════════════════════════════════════════════════
decision_tree_program_0 = DecisionTreeClassifier(criterion='entropy', max_depth=4,
                                                 min_samples_leaf=10, random_state=SEED)
decision_tree_program_1 = DecisionTreeClassifier(criterion='entropy', max_depth=4,
                                                 min_samples_leaf=10, random_state=SEED + 1)
forest_program_0 = RandomForestClassifier(n_estimators=7, criterion='entropy', max_depth=4,
                                          min_samples_leaf=10, random_state=SEED)
forest_program_1 = RandomForestClassifier(n_estimators=7, criterion='entropy', max_depth=4,
                                          min_samples_leaf=10, random_state=SEED + 1)
adaBoost_program = AdaBoostClassifier(
    estimator=DecisionTreeClassifier(criterion='entropy', max_depth=4, min_samples_leaf=10),
    n_estimators=7, random_state=SEED)                    # 课件原文：base_estimator=
gradientBoosting_program_0 = GradientBoostingClassifier(loss='log_loss', n_estimators=7,
                                                        max_depth=4, min_samples_leaf=10,
                                                        random_state=SEED)
gradientBoosting_program_1 = HistGradientBoostingClassifier(loss='log_loss', max_depth=4,
                                                            min_samples_leaf=10,
                                                            random_state=SEED)

Individual_Classifier = [decision_tree_program_0, decision_tree_program_1,
                         forest_program_0, forest_program_1,
                         adaBoost_program, gradientBoosting_program_0, gradientBoosting_program_1]
print("\n基学习器数量 =", len(Individual_Classifier))

# ══════════════════════════════════════════════════════════════
# [p126] 训练每个基学习器（bootstrap 子集）
# ══════════════════════════════════════════════════════════════
Individual_Classifier_trained = []
for classifier in Individual_Classifier:
    training_subset_indices = rng.choice(np.arange(0, training_labels.shape[0], 1),
                                         size=Training_Subset_size, replace=True)
    training_subset = np.copy(training_features[training_subset_indices])
    training_subset_labels = np.copy(training_labels[training_subset_indices])
    classifier.fit(training_subset, training_subset_labels)
    Individual_Classifier_trained.append(classifier)
print(f"训练子集形状 = {training_subset.shape}（课件输出 (6000, 10)）")

# ══════════════════════════════════════════════════════════════
# [p127] 用基学习器的预测结果拼元特征，训练元学习器
# ══════════════════════════════════════════════════════════════
def build_meta_features(classifiers, X, y):
    """把每个基学习器对 X 的预测拼成 (n_samples, n_classifiers) 的元特征矩阵。"""
    Meta_feature = [clf.predict(X) for clf in classifiers]
    Meta_feature = np.array(Meta_feature).reshape((len(classifiers), len(X)))
    return np.moveaxis(Meta_feature, 0, 1)


# 课件 p127 另抽了一份 6000 样本的 bootstrap 子集来生成元特征（保留原做法便于对照）
meta_idx = rng.choice(np.arange(0, training_labels.shape[0], 1),
                      size=Training_Subset_size, replace=True)
meta_X = np.copy(training_features[meta_idx])
meta_y = np.copy(training_labels[meta_idx])

Meta_feature_features = build_meta_features(Individual_Classifier_trained, meta_X, meta_y)
print("元特征矩阵形状 =", Meta_feature_features.shape, "（课件输出 (6000, 7)）")

Meta_classifier = LogisticRegression(C=np.inf, max_iter=1000)      # 等价于 penalty=None
Meta_classifier.fit(Meta_feature_features, meta_y)

test_meta = build_meta_features(Individual_Classifier_trained, testing_features, testing_labels)
stack_pred = Meta_classifier.predict(test_meta)
acc_scratch = accuracy_score(testing_labels, stack_pred)
print(f"从零实现 Stacking 的测试精度 = {acc_scratch:.4f}")

# ══════════════════════════════════════════════════════════════
# 对照：单个基学习器 / sklearn 官方 Stacking（5 折交叉生成元特征）
# ══════════════════════════════════════════════════════════════
single_accs = []
for clf, name in zip(Individual_Classifier, ['DT-0', 'DT-1', 'RF-0', 'RF-1',
                                             'AdaBoost', 'GB-0', 'HGB-1']):
    acc = accuracy_score(testing_labels, clf.predict(testing_features))
    single_accs.append(acc)
    print(f"  基学习器 {name:<9} 测试精度 = {acc:.4f}")

stacking_official = StackingClassifier(
    estimators=[('dt0', DecisionTreeClassifier(max_depth=4, min_samples_leaf=10, random_state=SEED)),
                ('rf0', RandomForestClassifier(n_estimators=7, max_depth=4,
                                               min_samples_leaf=10, random_state=SEED)),
                ('gb0', GradientBoostingClassifier(n_estimators=7, max_depth=4,
                                                   min_samples_leaf=10, random_state=SEED))],
    final_estimator=LogisticRegression(max_iter=1000), cv=5)
stacking_official.fit(training_features, training_labels)
acc_official = accuracy_score(testing_labels, stacking_official.predict(testing_features))
print(f"\nsklearn StackingClassifier（cv=5）测试精度 = {acc_official:.4f}")

# ══════════════════════════════════════════════════════════════
# 可视化
# ══════════════════════════════════════════════════════════════
fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
axes[0].hist(single_accs, bins=8, color='#4C72B0', alpha=.8, label='7 个基学习器')
axes[0].axvline(acc_scratch, color='#C44E52', lw=2, label=f'从零 Stacking {acc_scratch:.3f}')
axes[0].axvline(acc_official, color='#55A868', lw=2, ls='--', label=f'sklearn Stacking {acc_official:.3f}')
axes[0].set_xlabel("测试集精度"); axes[0].set_ylabel("基学习器个数")
axes[0].set_title("图1 · 集成后的精度落在基学习器的什么位置")
axes[0].legend(fontsize=8); axes[0].grid(alpha=.3)

names = ['DT-0', 'DT-1', 'RF-0', 'RF-1', 'AdaBoost', 'GB-0', 'HGB-1']
axes[1].bar(names, single_accs, color='#8C8C8C', alpha=.8)
axes[1].axhline(acc_scratch, color='#C44E52', lw=2, label='从零 Stacking')
axes[1].axhline(acc_official, color='#55A868', lw=2, ls='--', label='sklearn Stacking')
axes[1].set_ylabel("测试集精度"); axes[1].tick_params(axis='x', rotation=30)
axes[1].set_title("图2 · 各基学习器 vs 集成结果")
axes[1].legend(fontsize=8); axes[1].grid(alpha=.3, axis='y')
fig.suptitle("Stacking：元学习器学习「该怎么给基学习器投票」")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch09_fig5_stacking.png", dpi=120, bbox_inches="tight")
plt.close(fig)

print("\n图片已保存到:", IMG_DIR)
