# -*- coding: utf-8 -*-
"""
第2章 · 机器学习工具包 · NumPy 部分（修正后的可运行代码）

来源课件：第2章 机器学习工具包.pdf  p40–p70（3.2 矩阵创建 / 3.3 基本操作 / 3.4 转 Pandas）
对应笔记：notebooks/Unit2-Numpy.ipynb（Cell 0–15）

与老师原始代码的差异：
  1. 文件路径改用 pathlib；输出 Excel 写到 docs/output/，不覆盖 notebooks/Unit2_result.xlsx；
  2. 所有 np.random.shuffle / randint 之前加 np.random.seed(...)，保证每次运行结果一致（课件未设种子）；
  3. 课件 p51 / p56 / p63 / p65 的 print(numpy_data.shape) 等本身无误，原样保留。
"""
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = PROJECT_ROOT / "notebooks" / "Unit2_Quiz.xlsx"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# ── [p41] 引入 Numpy，使用 Pandas 读取文件（这次读 Sheet2：含物理/化学/生物成绩）──
excel_data = pd.read_excel(DATA_FILE, sheet_name="Sheet2")
print("── [p41] Sheet2 ──")
print(excel_data.head())

# ── [p42][p51] 将 Pandas DataFrame 中的数据转换为 Numpy Array ───────────────
numpy_data = excel_data.drop(["Name"], axis=1).to_numpy()
print("\n── [p42] DataFrame → ndarray ──")
print(type(excel_data))   # <class 'pandas.DataFrame'>
print(type(numpy_data))   # <class 'numpy.ndarray'>
print(numpy_data)
print("\n── [p51] shape ──")
print(numpy_data.shape)   # (4, 7)：4 个样本、7 个属性

# ── [p43] 不依赖 Pandas，依靠 Numpy 自行创建矩阵 ────────────────────────────
numpy_data_1 = np.zeros((7, 7))
numpy_data_2 = np.ones((3, 3))
numpy_data_3 = np.full((2, 3), fill_value=-1)
np.random.seed(0)                                   # ← 修正：固定随机种子
numpy_data_4 = np.random.randint(low=0, high=10, size=(3, 2))
print("\n── [p43] zeros / ones / full / randint ──")
print(numpy_data_1)
print(numpy_data_2)
print(numpy_data_3)
print(numpy_data_4)

# ── [p44–46] arange：从 0 到 10，不包括 10，步长 1；linspace：0 到 14 包括 14，等间隔 8 个值 ──
numpy_data_8 = np.arange(0, 10, 1)
numpy_data_9 = np.linspace(0, 14, 8)
print("\n── [p44] arange / linspace ──")
print(numpy_data_8)
print(numpy_data_9)

# ── [p47] 将列表转换为 Numpy Array ────────────────────────────────────────
list0 = [0, 1, 1, 2, 3]
numpy_data_7 = np.array(list0)
print("\n── [p47] list → array ──")
print(numpy_data_7)

# ── [p48–50] 访问、修改某个元素值，与 list 操作相同 ─────────────────────────
list0 = [10, 17, 9, 22, 30]
numpy_data_7 = np.array(list0)
print("\n── [p48] 访问 / 修改元素 ──")
print(numpy_data_7)
a = numpy_data_7[0]
print(a)
numpy_data_7[0] = 100
print(numpy_data_7)

# ── [p53–54] 改变矩阵的尺寸 reshape ───────────────────────────────────────
numpy_data_5 = np.arange(0, 10, 1)
print("\n── [p54] 1 维 (10,) → 2 维 (2, 5) ──")
print(numpy_data_5)
print(numpy_data_5.shape)          # 一维数组返回 (10,)，不会返回 (1, 10)
numpy_data_6 = numpy_data_5.reshape((2, 5))
print(numpy_data_6)
print(numpy_data_6.shape)

# ── [p55–57] 获得矩阵的统计信息；将矩阵随机打乱 ─────────────────────────────
numpy_data_7 = np.arange(0, 100, 1)
np.random.seed(1)                                   # ← 修正：固定随机种子
np.random.shuffle(numpy_data_7)
print("\n── [p56] 打乱 + 统计量 ──")
print(numpy_data_7)
print(numpy_data_7.min())
print(numpy_data_7.max())
print(numpy_data_7.mean())
print(np.quantile(numpy_data_7, 0.3))
print(numpy_data_7.std())
print(numpy_data_7.var())          # 打乱顺序不影响统计量

# ── [p58–63] 获得满足条件的元素的位置 ──────────────────────────────────────
numpy_data_7 = np.arange(0, 9, 1)
np.random.seed(2)                                   # ← 修正：固定随机种子
np.random.shuffle(numpy_data_7)
numpy_data_7 = np.reshape(numpy_data_7, (3, 3))
print("\n── [p63] argmin / argmax / argwhere / 条件赋值 / argsort ──")
print(numpy_data_7)
print(np.argmin(numpy_data_7))            # 最小值所在位置（按一维展开后的索引）
print(np.argmax(numpy_data_7))            # 最大值所在位置
print(np.argwhere(numpy_data_7 > 7))      # 大于 7 的值所在的位置（返回 [行, 列] 坐标）
numpy_data_7[numpy_data_7 > 6] = 10       # 将所有大于 6 的元素值修改为 10
print(numpy_data_7)
numpy_rank = np.argsort(numpy_data_7)     # 每一行按从小到大排序，并输出位置
print(numpy_rank)

# ── [p64–66] 获得矩阵中的部分元素（切片）────────────────────────────────────
numpy_data_7 = np.arange(0, 49, 1)
np.random.seed(3)                                   # ← 修正：固定随机种子
np.random.shuffle(numpy_data_7)
numpy_data_7 = np.reshape(numpy_data_7, (7, 7))
numpy_data_9 = numpy_data_7[:, 0:2]      # ：全部行；0:2 第 0 列到第 2 列（不包括第 2 列）
print("\n── [p65] 切片 [:, 0:2] ──")
print(numpy_data_7)
print(numpy_data_9)

# ── [p67–70] Numpy 转换为 Pandas，并保存为本地文件 ───────────────────────────
numpy_data_7 = np.arange(0, 21, 1)
np.random.seed(4)                                   # ← 修正：固定随机种子
np.random.shuffle(numpy_data_7)
numpy_data_7 = np.reshape(numpy_data_7, (7, 3))
pandas_data_1 = pd.DataFrame(numpy_data_7, columns=["Column_A", "Column_B", "Column_C"])
out_file = OUTPUT_DIR / "Unit2_result.xlsx"        # ← 修正：写到独立输出目录
pandas_data_1.to_excel(out_file, sheet_name="Sheet_name_1")
print("\n── [p70] 已保存 ──")
print(pandas_data_1)
print(f"保存到: {out_file}")
