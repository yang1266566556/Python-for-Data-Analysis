# -*- coding: utf-8 -*-
"""
第2章 · 各节小练习参考代码（文档 §1–§6 的“练习”答案，已运行验证）
"""
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.spatial.distance as scipy_distance

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = PROJECT_ROOT / "notebooks" / "Unit2_Quiz.xlsx"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

print("── §1 练习：读 Sheet2，shape / 前 3 行 / Chinese 中位数 ──")
df2 = pd.read_excel(DATA_FILE, sheet_name="Sheet2")
print(df2.shape)
print(df2.head(3))
print("Chinese 中位数 =", df2["Chinese"].median())

print("\n── §2 练习：按 Brithplace 分组 → 人数 与 Math 最大值（Sheet1 才有城市列）──")
df1 = pd.read_excel(DATA_FILE, sheet_name="Sheet1")
print(df1.groupby("Brithplace").size())
print(df1.groupby("Brithplace")["Math"].max())

print("\n── §3 练习：linspace 0~1 取 11 点；full 2×4 填 3.14 ──")
print(np.linspace(0, 1, 11))
print(np.full((2, 4), 3.14))

print("\n── §4 练习：5×5 随机矩阵，最大值坐标；第 2 列置 -1 ──")
rng = np.random.default_rng(0)
m = rng.integers(0, 100, size=(5, 5))
print(m)
print("最大值 =", m.max(), "位置 =", np.argwhere(m == m.max()))
m[:, 2] = -1
print(m)

print("\n── §5 练习：DataFrame → CSV → 读回 ──")
csv_path = OUTPUT_DIR / "quiz_sheet1.csv"
pd.read_excel(DATA_FILE, sheet_name="Sheet1").to_csv(csv_path, index=False)
back = pd.read_csv(csv_path)
print(csv_path.name, "读回 shape =", back.shape, "| 与原表相等:", back.equals(pd.read_excel(DATA_FILE, sheet_name="Sheet1")))
back_excel = pd.read_excel(OUTPUT_DIR / "Unit2_result.xlsx", index_col=0)
print("读回 Unit2_result.xlsx:\n", back_excel)

print("\n── §6 练习：手写欧氏距离 vs scipy ──")
def my_euclid(a, b):
    return np.sqrt(np.sum((np.asarray(a) - np.asarray(b)) ** 2))

a = np.arange(0, 100, 1); b = np.arange(0, 200, 2)
print(f"手写 = {my_euclid(a, b):.10f} | scipy = {scipy_distance.euclidean(a, b):.10f}")
Liu = df2.loc[0, "Chinese":"Biology"].to_numpy(dtype=float)
Li = df2.loc[3, "Chinese":"Biology"].to_numpy(dtype=float)
print(f"Liu 与 Li 的欧氏距离 = {my_euclid(Liu, Li):.2f}")
