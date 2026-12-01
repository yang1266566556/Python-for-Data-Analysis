# -*- coding: utf-8 -*-
"""
第5章 神经网络
对应课件：ch05 第5章 神经网络（190 页，**全章无 Python 代码**，均为公式与示意图）
  p8–41  线性模型、损失函数、梯度下降
  p58–85 逻辑回归、S 型函数、交叉熵
  p101–160 神经网络结构、反向传播（链式法则）
  p132–138 激活函数

因此本脚本是**补充实现（非课件代码）**，用最小代码把课件里的公式跑出来：
  1) 从零实现逻辑回归 + 梯度下降（对应 p41 / p68 / p75）
  2) 从零实现 1 隐层 MLP + 反向传播（对应 p101–160）
  3) 用 sklearn MLPClassifier 对照，并比较三种激活函数（对应 p132–138）
数据用 make_moons（两类月牙，线性不可分），专门用来展示"线性模型 vs 神经网络"的差距。
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import make_moons
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)
SEED = 42
rng = np.random.default_rng(SEED)

# ══════════════════════════════════════════════════════════════
# 数据：两个交错的月牙（线性不可分）
# ══════════════════════════════════════════════════════════════
X, y = make_moons(n_samples=600, noise=0.22, random_state=SEED)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=SEED, stratify=y)
print("X.shape =", X.shape, "| 训练/测试 =", X_tr.shape, X_te.shape)


def plot_boundary(ax, predict_fn, X, y, title, step=0.02):
    """在 2D 特征平面上画出决策边界与样本点。"""
    x_min, x_max = X[:, 0].min() - .5, X[:, 0].max() + .5
    y_min, y_max = X[:, 1].min() - .5, X[:, 1].max() + .5
    xx, yy = np.meshgrid(np.arange(x_min, x_max, step), np.arange(y_min, y_max, step))
    grid = np.c_[xx.ravel(), yy.ravel()]
    zz = predict_fn(grid).reshape(xx.shape)
    ax.contourf(xx, yy, zz, levels=[-0.5, 0.5, 1.5], colors=['#cfe3f5', '#f8d5d3'], alpha=.9)
    ax.contour(xx, yy, zz, levels=[0.5], colors='k', linewidths=1.2)
    ax.scatter(X[:, 0], X[:, 1], c=y, cmap='bwr', s=12, edgecolors='k', linewidths=.3)
    ax.set_title(title, fontsize=10)
    ax.set_xticks([]); ax.set_yticks([])


# ══════════════════════════════════════════════════════════════
# 1. 从零实现逻辑回归 + 梯度下降（p41 梯度下降 / p75 交叉熵）
# ══════════════════════════════════════════════════════════════
def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -500, 500)))


def train_logistic(X, y, lr=0.5, epochs=400):
    """w ← w − lr · ∂L/∂w，L 为二元交叉熵。"""
    n, d = X.shape
    w = np.zeros(d)
    b = 0.0
    history = []
    for _ in range(epochs):
        p = sigmoid(X @ w + b)
        loss = -np.mean(y * np.log(p + 1e-12) + (1 - y) * np.log(1 - p + 1e-12))
        grad_w = X.T @ (p - y) / n          # ∂L/∂w = Xᵀ(p−y)/n
        grad_b = np.mean(p - y)             # ∂L/∂b = mean(p−y)
        w -= lr * grad_w
        b -= lr * grad_b
        history.append(loss)
    return w, b, history


w, b, loss_hist = train_logistic(X_tr, y_tr)
acc_lin = accuracy_score(y_tr, (sigmoid(X_tr @ w + b) > .5).astype(int))
print(f"\n── 逻辑回归（从零）──  训练精度 = {acc_lin:.4f}  末次损失 = {loss_hist[-1]:.4f}")

# ══════════════════════════════════════════════════════════════
# 2. 从零实现 1 隐层 MLP + 反向传播（p101–160）
# ══════════════════════════════════════════════════════════════
def train_mlp(X, y, hidden=16, lr=0.5, epochs=3000):
    """
    结构：2 → hidden(ReLU) → 1(Sigmoid)
    forward:  z1 = XW1 + b1 ; a1 = ReLU(z1) ; z2 = a1W2 + b2 ; p = σ(z2)
    backward: 链式法则逐层回传（对应课件 p160 的链式法则示例）
    """
    n, d = X.shape
    W1 = rng.normal(0, np.sqrt(2.0 / d), size=(d, hidden))    # He 初始化
    b1 = np.zeros(hidden)
    W2 = rng.normal(0, np.sqrt(2.0 / hidden), size=(hidden, 1))
    b2 = np.zeros(1)
    hist = []
    for ep in range(epochs):
        z1 = X @ W1 + b1
        a1 = np.maximum(z1, 0)                 # ReLU
        z2 = a1 @ W2 + b2
        p = sigmoid(z2).ravel()
        loss = -np.mean(y * np.log(p + 1e-12) + (1 - y) * np.log(1 - p + 1e-12))
        dz2 = (p - y).reshape(-1, 1) / n       # ∂L/∂z2
        dW2 = a1.T @ dz2
        db2 = dz2.sum(0)
        da1 = dz2 @ W2.T                       # ∂L/∂a1
        dz1 = da1 * (z1 > 0)                   # ReLU 的导数
        dW1 = X.T @ dz1
        db1 = dz1.sum(0)
        W1 -= lr * dW1; b1 -= lr * db1
        W2 -= lr * dW2; b2 -= lr * db2
        if ep % 10 == 0:
            hist.append(loss)
    return W1, b1, W2, b2, hist


def mlp_predict(Xq, W1, b1, W2, b2):
    return sigmoid(np.maximum(Xq @ W1 + b1, 0) @ W2 + b2).ravel()


W1, b1, W2, b2, mlp_hist = train_mlp(X_tr, y_tr)
acc_mlp_tr = accuracy_score(y_tr, (mlp_predict(X_tr, W1, b1, W2, b2) > .5).astype(int))
acc_mlp_te = accuracy_score(y_te, (mlp_predict(X_te, W1, b1, W2, b2) > .5).astype(int))
print(f"── MLP（从零，16 隐单元）── 训练 {acc_mlp_tr:.4f} / 测试 {acc_mlp_te:.4f} "
      f"末次损失 {mlp_hist[-1]:.4f}")

# ══════════════════════════════════════════════════════════════
# 3. 三张图：数据 → 线性边界 → 神经网络边界 + 损失曲线
# ══════════════════════════════════════════════════════════════
fig = plt.figure(figsize=(14, 4.2))
ax1 = fig.add_subplot(1, 3, 1)
ax1.scatter(X[:, 0], X[:, 1], c=y, cmap='bwr', s=14, edgecolors='k', linewidths=.3)
ax1.set_title("图1 · 原始数据（两类月牙，线性不可分）", fontsize=10)
ax1.set_xlabel("特征 1"); ax1.set_ylabel("特征 2")

ax2 = fig.add_subplot(1, 3, 2)
plot_boundary(ax2, lambda G: (sigmoid(G @ w + b) > .5).astype(int), X, y,
              f"逻辑回归：一条直线，训练精度 {acc_lin:.2f}")

ax3 = fig.add_subplot(1, 3, 3)
plot_boundary(ax3, lambda G: (mlp_predict(G, W1, b1, W2, b2) > .5).astype(int), X, y,
              f"1 隐层 MLP：弯曲边界，测试精度 {acc_mlp_te:.2f}")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch05_fig1_linear_vs_mlp.png", dpi=120, bbox_inches="tight")
plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 4.2))
ax.plot(loss_hist, label='逻辑回归（400 轮）', lw=1.6)
ax.plot(np.arange(len(mlp_hist)) * 10, mlp_hist, label='MLP（每 10 轮记一次）', lw=1.6)
ax.set_xlabel("迭代轮数 epoch"); ax.set_ylabel("二元交叉熵损失")
ax.set_title("图2 · 训练损失下降曲线（梯度下降）")
ax.legend(); ax.grid(alpha=.3)
fig.tight_layout()
fig.savefig(IMG_DIR / "ch05_fig2_loss_curve.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 4. 对照：sklearn 的 MLPClassifier + 三种激活函数（p132–138）
# ══════════════════════════════════════════════════════════════
print("\n── 对照：sklearn MLPClassifier ──")
sk_results = {}
for act in ['logistic', 'tanh', 'relu']:
    clf = MLPClassifier(hidden_layer_sizes=(16,), activation=act, solver='adam',
                        max_iter=2000, random_state=SEED)
    clf.fit(X_tr, y_tr)
    sk_results[act] = (clf, accuracy_score(clf.predict(X_te), y_te))
    print(f"activation={act:<9} 测试精度 = {sk_results[act][1]:.4f}  "
          f"最终损失 = {clf.loss_:.4f}")

fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
for ax, (act, (clf, acc)) in zip(axes, sk_results.items()):
    plot_boundary(ax, clf.predict, X, y, f"MLPClassifier · activation={act}（测试 {acc:.2f}）")
fig.suptitle("图3 · 三种激活函数的决策边界（16 个隐单元，adam 优化）")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch05_fig3_activation.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# 扩展 E1：隐单元数量对边界的影响（容量 / 过拟合）
# ══════════════════════════════════════════════════════════════
print("\n── 扩展 E1：隐单元数 = 1 / 4 / 64 ──")
fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
for ax, h in zip(axes, [1, 4, 64]):
    clf = MLPClassifier(hidden_layer_sizes=(h,), activation='relu', solver='adam',
                        max_iter=3000, random_state=SEED).fit(X_tr, y_tr)
    a_tr = accuracy_score(clf.predict(X_tr), y_tr)
    a_te = accuracy_score(clf.predict(X_te), y_te)
    print(f"hidden={h:<3} 训练 {a_tr:.4f} / 测试 {a_te:.4f}")
    plot_boundary(ax, clf.predict, X, y, f"{h} 个隐单元（训练 {a_tr:.2f} / 测试 {a_te:.2f}）")
fig.suptitle("图4 · 网络容量：隐单元太少 → 欠拟合；太多 → 边界变碎、测试精度未必更好")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch05_fig4_capacity.png", dpi=120, bbox_inches="tight")
plt.close(fig)

print("\n图片已保存到:", IMG_DIR)
