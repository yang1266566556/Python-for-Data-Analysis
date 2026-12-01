# -*- coding: utf-8 -*-
"""
第4章（上）有监督分类器 · 四种分类器在鸢尾花上的对比
对应课件：ch04a 第4章 有监督分类器
  p41–47 逻辑回归（二分类，取前 100 个样本）
  p52    逻辑回归解决多分类
  p81    决策树分类器
  p86–87 归一化 + kNN 分类器
  p111   支持向量分类（poly 核）
  p133–135 四种分类器一起运行 + 柱状图

与课件原始代码的差异（详见学习文档 §4.2）：
  1) 课件数据变量 Features_numpy / labels_numpy 未在截图里给出加载代码，
     这里用 sklearn 自带的 iris（150×4，3 类）显式加载，并保持同名变量。
  2) train_test_split 加 random_state=42（课件未设，结果不可复现）。
  3) LogisticRegression(penalty='none') 在 sklearn 1.9 中写作 penalty=None。
  4) plt.show() → savefig 到 docs/assets/figures/。
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn import datasets
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)

# ── 数据：课件在此前已把鸢尾花放进 Features_numpy / labels_numpy（ch07 p10 出现过加载代码）──
iris = datasets.load_iris()
Features_numpy = np.array(iris.data)      # (150, 4)
labels_numpy = np.array(iris.target)      # (150,)  0/1/2
print("Features_numpy.shape =", Features_numpy.shape, "| labels_numpy.shape =", labels_numpy.shape)
print("特征名:", iris.feature_names, "| 类别名:", iris.target_names)

# ══════════════════════════════════════════════════════════════
# [p41–47] 二分类：只取前 100 个样本（setosa vs versicolor）
# ══════════════════════════════════════════════════════════════
print("\n── [p41] 二分类逻辑回归 ──")
binary_classification_features = Features_numpy[:100]
binary_classification_labels = labels_numpy[:100]

training_features, testing_features, training_labels, testing_labels = train_test_split(
    binary_classification_features, binary_classification_labels, test_size=0.2, random_state=42)

LogisticRegression_program = LogisticRegression(penalty=None, max_iter=100)
LogisticRegression_program.fit(training_features, training_labels)
prediction_labels = LogisticRegression_program.predict(testing_features)

print(f'Prediction   {prediction_labels}')
print(f'Ground truth {testing_labels}')
print(f'Accuracy {accuracy_score(prediction_labels, testing_labels)}')

# ══════════════════════════════════════════════════════════════
# [p52] 多分类逻辑回归（150 个样本、3 类）
# ══════════════════════════════════════════════════════════════
print("\n── [p52] 多分类逻辑回归 ──")
training_features, testing_features, training_labels, testing_labels = train_test_split(
    Features_numpy, labels_numpy, test_size=0.3, random_state=42)

LogisticRegression_program = LogisticRegression(penalty=None, max_iter=1000)
LogisticRegression_program.fit(training_features, training_labels)
prediction_labels_0 = LogisticRegression_program.predict(testing_features)
print(f'Accuracy {accuracy_score(prediction_labels_0, testing_labels)}')

# ══════════════════════════════════════════════════════════════
# [p81] 决策树（criterion='entropy', max_depth=4, min_samples_leaf=10）
# ══════════════════════════════════════════════════════════════
print("\n── [p81] 决策树分类器 ──")
decision_tree_classifier = DecisionTreeClassifier(criterion='entropy',
                                                  max_depth=4,
                                                  min_samples_leaf=10,
                                                  random_state=42)
decision_tree_classifier.fit(training_features, training_labels)
prediction_labels_1 = decision_tree_classifier.predict(testing_features)
print(f'Accuracy {accuracy_score(prediction_labels_1, testing_labels)}')

# ══════════════════════════════════════════════════════════════
# [p86–87] 归一化 + kNN（必须 fit 在训练集上，transform 到测试集）
# ══════════════════════════════════════════════════════════════
print("\n── [p86–87] kNN 分类器 ──")
standard_program = StandardScaler()
training_features_normalized = standard_program.fit_transform(training_features)
testing_features_normalized = standard_program.transform(testing_features)

kNN_program = KNeighborsClassifier(n_neighbors=7,
                                   weights='distance',
                                   algorithm='ball_tree',
                                   metric='euclidean')
kNN_program.fit(training_features_normalized, training_labels)
prediction_labels_2 = kNN_program.predict(testing_features_normalized)
print(f'Accuracy {accuracy_score(prediction_labels_2, testing_labels)}')

# ══════════════════════════════════════════════════════════════
# [p111] 支持向量分类（poly 核）
# ══════════════════════════════════════════════════════════════
print("\n── [p111] 支持向量分类 ──")
support_vector_program = SVC(C=0.1, kernel='poly', degree=1, gamma='scale', tol=1e-7)
support_vector_program.fit(training_features, training_labels)
prediction_labels_3 = support_vector_program.predict(testing_features)
print(f'Accuracy {accuracy_score(prediction_labels_3, testing_labels)}')

# ══════════════════════════════════════════════════════════════
# [p133–135] 四种分类器一起比较 + 柱状图
# ══════════════════════════════════════════════════════════════
print("\n── [p133–135] 四种分类器对比 ──")
Accuracy = []
Accuracy.append(accuracy_score(prediction_labels_0, testing_labels))
Accuracy.append(accuracy_score(prediction_labels_1, testing_labels))
Accuracy.append(accuracy_score(prediction_labels_2, testing_labels))
Accuracy.append(accuracy_score(prediction_labels_3, testing_labels))

xticks_location = np.arange(0, 4, 1)
xticks_labels = ['Logistic', 'Decision Tree', 'kNN', 'SVM']
for name, acc in zip(xticks_labels, Accuracy):
    print(f"{name:<15}{acc:.4f}")

fig, ax = plt.subplots(figsize=(7, 4.2))
bars = ax.bar(x=np.arange(0, 4), height=Accuracy,
              color=['#4C72B0', '#DD8452', '#55A868', '#C44E52'])
ax.set_xticks(xticks_location)
ax.set_xticklabels(xticks_labels, fontsize=12)
ax.set_ylim(0, 1.12)
ax.set_ylabel("Accuracy（测试集）")
ax.set_title("图1 · 四种分类器在鸢尾花 3 分类上的精度（test_size=0.3, random_state=42）")
for index, accuracy in enumerate(Accuracy):
    ax.text(x=xticks_location[index], y=accuracy + 0.02, s=f"{accuracy:.3f}",
            ha='center', fontsize=11)
ax.axhline(1 / 3, color='gray', ls='--', lw=1)
ax.text(3.35, 1 / 3 + 0.01, "随机猜测 0.333", fontsize=9, color='gray', ha='right')
fig.tight_layout()
fig.savefig(IMG_DIR / "ch04_fig1_classifier_accuracy.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 扩展示例 E1：SVC 的 degree 扫描（课件 p112 只对比 degree=1 与 degree=6）
# ══════════════════════════════════════════════════════════════
print("\n── 扩展 E1：poly 核 degree 扫描 ──")
degrees = [1, 2, 3, 4, 5, 6]
acc_degree = []
for d in degrees:
    model = SVC(C=0.1, kernel='poly', degree=d, gamma='scale', tol=1e-7)
    model.fit(training_features, training_labels)
    acc_degree.append(accuracy_score(model.predict(testing_features), testing_labels))
    print(f"degree={d}  Accuracy={acc_degree[-1]:.4f}")

fig, ax = plt.subplots(figsize=(6.4, 4))
ax.plot(degrees, acc_degree, 'o-', color='#C44E52', lw=1.8, ms=6)
ax.set_xlabel("degree（多项式核的阶数）")
ax.set_ylabel("测试集 Accuracy")
ax.set_title("图2 · 多项式核阶数对分类精度的影响（C=0.1）")
ax.grid(alpha=.3)
for d, a in zip(degrees, acc_degree):
    ax.annotate(f"{a:.2f}", (d, a), textcoords="offset points", xytext=(0, 8),
                ha='center', fontsize=9)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch04_fig2_svc_degree.png", dpi=120, bbox_inches="tight")
plt.close(fig)

print("\n图片已保存到:", IMG_DIR)
