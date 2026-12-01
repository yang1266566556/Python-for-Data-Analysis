# -*- coding: utf-8 -*-
"""
第10–13章 最小可运行示例（课件这些章节**没有 Python 代码截图**，全是公式与示意图）
对应课件：
  ch10 半监督学习   p89–98 标记传播（Label Propagation） / p116–130 约束种子 k 均值
  ch11 计算机视觉   p50–54 空间滤波与卷积 / p86–87 卷积层 / p103–104 池化层
  ch12 自然语言处理 p28–43 n-gram 与困惑度（perplexity）
  ch13 强化学习     p101–104 Q 学习（时间差分）

这四个小例子只做一件事：把课件上的公式变成能打印出数字的代码，
每个都控制在 20 行左右，方便对照讲义逐行读。
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.datasets import load_digits
from sklearn.semi_supervised import LabelSpreading
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(parents=True, exist_ok=True)
SEED = 42
rng = np.random.default_rng(SEED)

# ══════════════════════════════════════════════════════════════
# ch10 · 半监督学习：只有 5% 的样本有标签，标记传播能救回多少？
# ══════════════════════════════════════════════════════════════
print("=" * 62)
print("ch10 半监督：LabelSpreading（对应课件 p89–98 标记传播）")
digits = load_digits()
X, y = digits.data, digits.target
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=SEED, stratify=y)

for ratio in [0.05, 0.10, 0.30, 1.00]:
    y_semi = np.copy(y_tr)
    n_keep = int(len(y_semi) * ratio)
    drop = rng.choice(len(y_semi), len(y_semi) - n_keep, replace=False)
    y_semi[drop] = -1                      # -1 表示"未标注"
    model = LabelSpreading(kernel='knn', n_neighbors=7, max_iter=100)
    model.fit(X_tr, y_semi)
    acc = accuracy_score(model.predict(X_te), y_te)
    print(f"  有标签比例 {ratio:>5.0%}（{n_keep:>4} 个标签）→ 测试精度 {acc:.4f}")

# ══════════════════════════════════════════════════════════════
# ch11 · 计算机视觉：手写 3×3 卷积 + 2×2 最大池化
# ══════════════════════════════════════════════════════════════
print("=" * 62)
print("ch11 卷积与池化（对应课件 p86–87 卷积层、p103–104 池化层）")
image = X[0].reshape(8, 8).astype(float)          # 取一张 8×8 手写数字
kernel_edge = np.array([[-1, -1, -1],
                        [0, 0, 0],
                        [1, 1, 1]], dtype=float)  # 水平边缘检测核（Sobel 简化版）


def conv2d(img, k):
    """valid 卷积：输出尺寸 = (H−k+1, W−k+1)，对应课件"卷积核扫描整幅图像"。"""
    h, w = img.shape
    kh, kw = k.shape
    out = np.zeros((h - kh + 1, w - kw + 1))
    for i in range(out.shape[0]):
        for j in range(out.shape[1]):
            out[i, j] = np.sum(img[i:i + kh, j:j + kw] * k)
    return out


def max_pool(img, size=2):
    h, w = img.shape
    h2, w2 = h // size, w // size
    return img[:h2 * size, :w2 * size].reshape(h2, size, w2, size).max(axis=(1, 3))


feature_map = conv2d(image, kernel_edge)
pooled = max_pool(feature_map)
print(f"  原图 {image.shape} → 卷积后 {feature_map.shape} → 池化后 {pooled.shape}")
print(f"  卷积核 = \n{kernel_edge}")

fig, axes = plt.subplots(1, 4, figsize=(13, 3.4))
for ax, (img, title, cmap) in zip(axes, [(image, "原图 8×8", 'gray_r'),
                                         (kernel_edge, "卷积核 3×3", 'coolwarm'),
                                         (feature_map, "特征图 6×6（卷积）", 'viridis'),
                                         (pooled, "池化后 3×3", 'viridis')]):
    ax.imshow(img, cmap=cmap)
    ax.set_title(title, fontsize=10)
    ax.set_xticks([]); ax.set_yticks([])
    if img.shape[0] <= 3:
        for i in range(img.shape[0]):
            for j in range(img.shape[1]):
                ax.text(j, i, f"{img[i, j]:.0f}", ha='center', va='center', fontsize=11)
fig.suptitle("图1 · 卷积 + 池化：空间尺寸逐层缩小，特征逐层抽象")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch11_fig1_conv_pool.png", dpi=120, bbox_inches="tight")
plt.close(fig)

# ══════════════════════════════════════════════════════════════
# ch12 · NLP：bigram 条件概率与困惑度
# ══════════════════════════════════════════════════════════════
print("=" * 62)
print("ch12 n-gram 与困惑度（对应课件 p28–43）")
corpus = "长安大学 位于 西安 长安大学 是 一 所 大学 西安 是 一 座 城市"
tokens = corpus.split()
bigram = {}
unigram = {}
for i, w in enumerate(tokens):
    unigram[w] = unigram.get(w, 0) + 1
    if i + 1 < len(tokens):
        bigram[(w, tokens[i + 1])] = bigram.get((w, tokens[i + 1]), 0) + 1

print("  unigram 计数:", dict(sorted(unigram.items(), key=lambda t: -t[1])))
for (a, b), c in bigram.items():
    p = c / unigram[a]
    print(f"  P({b}|{a}) = {c}/{unigram[a]} = {p:.3f}")


def perplexity(tokens, bigram, unigram, vocab_size):
    """PP = exp(−(1/N)·Σ log P(w_i | w_{i−1}))，课件 p41–43。"""
    logp = 0.0
    n = 0
    for i in range(1, len(tokens)):
        num = bigram.get((tokens[i - 1], tokens[i]), 0)
        # 加一平滑：避免未见过的 bigram 概率为 0 导致 log(0)
        p = (num + 1) / (unigram.get(tokens[i - 1], 0) + vocab_size)
        logp += np.log(p)
        n += 1
    return float(np.exp(-logp / n))


V = len(unigram)
print(f"  词表大小 V = {V}")
print(f"  训练语料自身困惑度   = {perplexity(tokens, bigram, unigram, V):.3f}")
print(f"  含未见 bigram 的句子 = {perplexity('城市 位于 长安大学'.split(), bigram, unigram, V):.3f}"
      "   ← (城市,位于) 在训练语料中没出现过，靠加一平滑兜底")

# ══════════════════════════════════════════════════════════════
# ch13 · 强化学习：Q 学习在 4×4 网格世界
# ══════════════════════════════════════════════════════════════
print("=" * 62)
print("ch13 Q 学习（对应课件 p101–104 时间差分与 Q 学习）")
N = 4
START, GOAL, TRAP = (0, 0), (3, 3), (1, 1)
ACTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]        # 上 下 左 右


def step(state, action):
    r, c = state
    dr, dc = ACTIONS[action]
    r2, c2 = min(max(r + dr, 0), N - 1), min(max(c + dc, 0), N - 1)
    nxt = (r2, c2)
    if nxt == GOAL:
        return nxt, 1.0, True
    if nxt == TRAP:
        return nxt, -1.0, True
    return nxt, -0.01, False


Q = np.zeros((N, N, 4))
alpha, gamma, eps = 0.1, 0.9, 0.2
episode_returns = []
for ep in range(500):
    s = START
    total = 0.0
    for _ in range(100):
        if rng.random() < eps:                     # ε-贪心探索
            a = int(rng.integers(4))
        else:
            a = int(np.argmax(Q[s[0], s[1]]))
        s2, r, done = step(s, a)
        # Q(s,a) ← Q(s,a) + α[r + γ·max Q(s',a') − Q(s,a)]
        target = r if done else r + gamma * Q[s2[0], s2[1]].max()
        Q[s[0], s[1], a] += alpha * (target - Q[s[0], s[1], a])
        s = s2
        total += r
        if done:
            break
    episode_returns.append(total)

print(f"  前 50 轮平均回报 = {np.mean(episode_returns[:50]):.3f}")
print(f"后 50 轮平均回报 = {np.mean(episode_returns[-50:]):.3f}")

# 贪心策略：每个格子箭头指向 Q 值最大的动作
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
axes[0].plot(episode_returns, lw=.8, alpha=.6, color='#4C72B0')
axes[0].plot(np.convolve(episode_returns, np.ones(25) / 25, mode='valid'),
             color='#C44E52', lw=2, label='25 轮滑动平均')
axes[0].set_xlabel("回合 episode"); axes[0].set_ylabel("累计回报")
axes[0].set_title("图2 · Q 学习：回报随训练上升"); axes[0].legend(fontsize=9); axes[0].grid(alpha=.3)

arrows = ['↑', '↓', '←', '→']
axes[1].set_xlim(-.5, N - .5); axes[1].set_ylim(N - .5, -.5)
for r in range(N):
    for c in range(N):
        axes[1].add_patch(plt.Rectangle((c - .5, r - .5), 1, 1, fill=False, ec='gray'))
        if (r, c) == GOAL:
            axes[1].text(c, r, "终点", ha='center', va='center', fontsize=12, color='green')
        elif (r, c) == TRAP:
            axes[1].text(c, r, "陷阱", ha='center', va='center', fontsize=12, color='red')
        else:
            axes[1].text(c, r, arrows[int(np.argmax(Q[r, c]))], ha='center', va='center', fontsize=18)
axes[1].set_title("图3 · 学到的贪心策略（每格指向 Q 值最大的动作）")
axes[1].set_xticks([]); axes[1].set_yticks([])
fig.tight_layout()
fig.savefig(IMG_DIR / "ch13_fig1_qlearning.png", dpi=120, bbox_inches="tight")
plt.close(fig)

print("\n图片已保存到:", IMG_DIR)
