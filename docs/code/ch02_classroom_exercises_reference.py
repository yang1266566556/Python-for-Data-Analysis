# -*- coding: utf-8 -*-
"""
第2章 · 三道课堂练习的参考代码（先自己尝试，再看这里）

  练习A [p38] Pandas：第 3/7 个属性的标准差；Math>100 且 English<147 的均值；按城市和本科状态分组的 max/min
  练习B [p71] NumPy：DataFrame→ndarray；第 3 大值位置；>75% 分位数改为最大值；保存 Excel
  练习C [p90] SciPy：生成 2 个随机矢量；欧氏/余弦/汉明距离；再探索 1 个 SciPy 函数
"""
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.spatial.distance as scipy_distance
from scipy import stats

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = PROJECT_ROOT / "notebooks" / "Unit2_Quiz.xlsx"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# ══════════════════ 练习A [p38] ══════════════════
excel_data = pd.read_excel(DATA_FILE, sheet_name="Sheet1")
names = excel_data.columns
print("══ 练习A ══")
print("属性顺序:", list(names))
print("第3个属性(index 2):", names[2], "标准差 =", excel_data[names[2]].std())
# 第 7 个属性 Height 是字符串列（High/Low/...），不能求标准差 —— 这是课件练习里的一个“坑”
try:
    excel_data[names[6]].std()
except TypeError as e:
    print(f"第7个属性 {names[6]} 是字符串列，.std() 报错 → TypeError: {e}")
print("改用数值列 Graduate 的标准差 =", excel_data["Graduate"].std())

mask = (excel_data["Math"] > 100) & (excel_data["English"] < 147)
print("\nMath>100 且 English<147 的样本:\n", excel_data[mask])
print("各属性均值:\n", excel_data[mask].mean(numeric_only=True))

print("\n按城市(Brithplace)和本科状态(Graduate)分组的 max / min:\n",
      excel_data.groupby(["Brithplace", "Graduate"]).agg(["max", "min"]))

# ══════════════════ 练习B [p71] ══════════════════
print("\n══ 练习B ══")
df = pd.read_excel(DATA_FILE, sheet_name="Sheet2")
numpy_matrix = df.drop(columns=["Name"]).to_numpy()
print("ndarray shape:", numpy_matrix.shape, "\n", numpy_matrix)

# 第 3 大的值所在位置：先排序取值，再用 argwhere 找坐标
third = np.sort(numpy_matrix.ravel())[-3]
print(f"\n第3大的值 = {third}，位置(行,列) = {np.argwhere(numpy_matrix == third).tolist()}")

# 大于 75% 分位数的值改成最大值
q75 = np.quantile(numpy_matrix, 0.75)
mx = numpy_matrix.max()
numpy_matrix[numpy_matrix > q75] = mx
print(f"\n75%分位数={q75}，最大值={mx}，修改后:\n", numpy_matrix)

out = OUTPUT_DIR / "exB_result.xlsx"
pd.DataFrame(numpy_matrix, columns=df.columns[1:]).to_excel(out, index=False)
print("已保存:", out)

# ══════════════════ 练习C [p90] ══════════════════
print("\n══ 练习C ══")
rng = np.random.default_rng(42)                 # 用新式 Generator 固定随机
v1 = rng.integers(0, 10, size=8)
v2 = rng.integers(0, 10, size=8)
print("v1 =", v1); print("v2 =", v2)
print(f"欧氏距离 = {scipy_distance.euclidean(v1, v2):.4f}")
print(f"余弦距离 = {scipy_distance.cosine(v1, v2):.4f}")
print(f"汉明距离(scipy，比例) = {scipy_distance.hamming(v1, v2):.4f}")
print(f"汉明距离(不同位置个数) = {np.sum(v1 != v2)}")

# 探索 1 个 SciPy 函数：stats.mode 求众数
res = stats.mode(v1, keepdims=True)
print(f"\nstats.mode(v1) → 众数={res.mode[0]}，出现次数={res.count[0]}")
