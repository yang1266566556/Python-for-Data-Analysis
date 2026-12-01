# -*- coding: utf-8 -*-
"""
第2章 · 配套可视化（修正后的可运行代码）

把课件里适合“看图理解”的 4 个知识点画出来，图片保存到 docs/assets/figures/：
  fig1  [p34] value_counts 频率图（课件原图复现 + 修正写法）
  fig2  [p37] groupby 分组均值
  fig3  [p65] 7×7 矩阵热力图 + 切片 [:, 0:2] 高亮
  fig4  [p89] 欧氏距离 vs 余弦距离：向量放大 2 倍后发生什么
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                      # 无窗口后端，纯脚本也能保存图片
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy.spatial.distance as scipy_distance

# 中文字体（Windows 自带），避免中文显示为方块
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = PROJECT_ROOT / "notebooks" / "Unit2_Quiz.xlsx"
IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
IMG_DIR.mkdir(exist_ok=True)

excel_data = pd.read_excel(DATA_FILE, sheet_name="Sheet1")

# ── fig1 [p34] 发生频率图 ───────────────────────────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(9, 3.5))
excel_data["Graduate"].value_counts().sort_index().plot.bar(ax=axes[0], color="#4C72B0")
axes[0].set_title("Graduate 取值频率（0/1 各 2 人）")
axes[0].set_xlabel("Graduate"); axes[0].set_ylabel("人数")
excel_data["English"].value_counts().sort_index().plot.bar(ax=axes[1], color="#DD8452")
axes[1].set_title("English 成绩取值频率（每个值都只出现 1 次）")
axes[1].set_xlabel("English"); axes[1].set_ylabel("人数")
fig.suptitle("图1 · Series.value_counts().plot.bar()  —— 柱高 = 该取值出现的次数")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch02_fig1_value_counts.png", dpi=130)
plt.close(fig)

# ── fig2 [p37] groupby 分组均值 ─────────────────────────────────────────────
g = excel_data.groupby("Graduate").mean(numeric_only=True)[["Chinese", "Math", "English"]]
fig, ax = plt.subplots(figsize=(7, 3.8))
x = np.arange(len(g.columns)); w = 0.35
ax.bar(x - w / 2, g.loc[0], w, label="Graduate=0（未毕业）", color="#55A868")
ax.bar(x + w / 2, g.loc[1], w, label="Graduate=1（已毕业）", color="#C44E52")
ax.set_xticks(x); ax.set_xticklabels(g.columns)
ax.set_ylabel("组内均值"); ax.legend()
ax.set_title("图2 · groupby('Graduate').mean()  —— 每根柱 = 该组该科成绩的平均值")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch02_fig2_groupby_mean.png", dpi=130)
plt.close(fig)

# ── fig3 [p65] 7×7 矩阵热力图 + 切片高亮 ────────────────────────────────────
np.random.seed(3)
m7 = np.arange(0, 49); np.random.shuffle(m7); m7 = m7.reshape((7, 7))
fig, ax = plt.subplots(figsize=(6, 5.2))
im = ax.imshow(m7, cmap="viridis")
for i in range(7):
    for j in range(7):
        ax.text(j, i, m7[i, j], ha="center", va="center",
                color="white" if m7[i, j] < 30 else "black")
ax.add_patch(plt.Rectangle((-0.5, -0.5), 2, 7, fill=False, edgecolor="red", lw=3))
ax.set_title("图3 · m7[:, 0:2] 切片（红框 = 取全部行、第 0~1 列）\n行号 ↓ 列号 →，颜色越亮数值越大")
ax.set_xlabel("列索引"); ax.set_ylabel("行索引")
fig.colorbar(im, ax=ax, label="元素值")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch02_fig3_slice_heatmap.png", dpi=130)
plt.close(fig)

# ── fig4 [p89] 欧氏距离 vs 余弦距离 ─────────────────────────────────────────
a = np.array([1.0, 2.0]); b = np.array([2.0, 4.0]); c = np.array([2.0, -1.0])
fig, axes = plt.subplots(1, 2, figsize=(9, 4))
for ax in axes:
    ax.axhline(0, color="grey", lw=0.6); ax.axvline(0, color="grey", lw=0.6)
    ax.set_xlim(-0.5, 4.5); ax.set_ylim(-2, 5); ax.grid(alpha=0.25)
    ax.set_xlabel("x1（第 1 维）"); ax.set_ylabel("x2（第 2 维）")
axes[0].quiver(0, 0, *a, angles="xy", scale_units="xy", scale=1, color="#4C72B0", label="a=(1,2)")
axes[0].quiver(0, 0, *b, angles="xy", scale_units="xy", scale=1, color="#DD8452", label="b=2a=(2,4)")
axes[0].plot([a[0], b[0]], [a[1], b[1]], "k--", lw=1)
axes[0].set_title(f"同方向、不同长度\n欧氏={scipy_distance.euclidean(a,b):.2f}（变大） 余弦={scipy_distance.cosine(a,b):.2f}（不变）")
axes[0].legend(loc="upper left")
axes[1].quiver(0, 0, *a, angles="xy", scale_units="xy", scale=1, color="#4C72B0", label="a=(1,2)")
axes[1].quiver(0, 0, *c, angles="xy", scale_units="xy", scale=1, color="#55A868", label="c=(2,-1)")
axes[1].plot([a[0], c[0]], [a[1], c[1]], "k--", lw=1)
axes[1].set_title(f"长度相近、方向不同\n欧氏={scipy_distance.euclidean(a,c):.2f} 余弦={scipy_distance.cosine(a,c):.2f}（变大）")
axes[1].legend(loc="upper left")
fig.suptitle("图4 · 欧氏距离看“线段长短”，余弦距离看“夹角大小”")
fig.tight_layout()
fig.savefig(IMG_DIR / "ch02_fig4_distance.png", dpi=130)
plt.close(fig)

print("已生成：")
for p in sorted(IMG_DIR.glob("ch02_fig*.png")):
    print("  ", p)
