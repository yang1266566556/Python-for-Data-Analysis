# -*- coding: utf-8 -*-
"""
第2章 · 机器学习工具包 · SciPy 部分（修正后的可运行代码）

来源课件：第2章 机器学习工具包.pdf  p84–p89（4.3 Scipy 进行距离计算）
对应笔记：notebooks/Unit2-Scipy.ipynb（Cell 0–2）

与老师原始代码的差异：
  1. 无路径/依赖问题，仅补充了 head 注释与末尾的 cdist 对照（用于说明“两个矩阵之间的距离”）。
"""
import numpy as np
import scipy.spatial.distance as scipy_distance

# ── [p86] 构造两个等长向量 ──────────────────────────────────────────────────
numpy_data_7 = np.arange(0, 100, 1)     # 0, 1, 2, ..., 99
numpy_data_9 = np.arange(0, 200, 2)     # 0, 2, 4, ..., 198  （= 2 × numpy_data_7）

# ── [p86–88] 计算两个向量之间的欧氏距离 ─────────────────────────────────────
distance = scipy_distance.euclidean(numpy_data_7, numpy_data_9)
print("── [p88] 欧氏距离 euclidean ──")
print(distance)
# 手算验证：Σ(2i - i)² = Σ i² = 99·100·199/6 = 328350，√328350 ≈ 573.018
print("手算验证 sqrt(sum((a-b)**2)) =", np.sqrt(np.sum((numpy_data_7 - numpy_data_9) ** 2)))

# ── [p89] 使用更多的距离度量准则 ───────────────────────────────────────────
print("\n── [p89] 余弦距离 cosine ──")
distance = scipy_distance.cosine(numpy_data_7, numpy_data_9)
print(distance)            # 0.0：两向量方向完全相同（只是长度不同）

print("\n── [p89] 相关距离 correlation ──")
distance = scipy_distance.correlation(numpy_data_7, numpy_data_9)
print(distance)            # 0.0：完全正相关

print("\n── [p89] 汉明距离 hamming ──")
distance = scipy_distance.hamming(numpy_data_7, numpy_data_9)
print(distance)            # 0.99：100 个位置中 99 个不同（只有第 0 个位置 0 == 0）

# ── 扩展：用 cdist 计算“两组向量之间”的两两距离矩阵（机器学习中更常用）──────
print("\n── 扩展 cdist：两个 3×2 矩阵的两两欧氏距离 ──")
X = np.array([[0, 0], [1, 0], [0, 2]])
Y = np.array([[0, 1], [3, 3]])
print(scipy_distance.cdist(X, Y, metric="euclidean"))
