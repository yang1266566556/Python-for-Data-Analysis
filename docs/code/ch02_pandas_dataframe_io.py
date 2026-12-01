# -*- coding: utf-8 -*-
"""
第2章 · 机器学习工具包 · Pandas 部分（修正后的可运行代码）

来源课件：第2章 机器学习工具包.pdf  p21–p37（2.2 文件读取 / 2.3 变量类型 / 2.4 数据操作）
对应笔记：notebooks/Unit2-pandas.ipynb（Cell 0–18）

与老师原始代码的差异（详见文档“代码修改记录”）：
  1. 文件路径改用 pathlib 构造，兼容 Windows，且脚本可从任意目录运行；
  2. pd.value_counts(...) → excel_data[...].value_counts()（pandas 2.x 起弃用，3.0 已移除）；
  3. groupby(...).mean() → groupby(...).mean(numeric_only=True)（含字符串列时 pandas ≥2.0 报错）；
  4. 随机性：本节无随机操作。
"""
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# 路径：docs/code/x.py → parents[2] = 项目根目录
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = PROJECT_ROOT / "notebooks" / "Unit2_Quiz.xlsx"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

print("=" * 70)
print(f"数据文件: {DATA_FILE}  存在={DATA_FILE.exists()}")

# ── [p21] 引入 pandas，并重命名为 pd ───────────────────────────────────────
import pandas as pd  # noqa: E402  (与课件保持一致：在 Notebook 第一格导入)

# ── [p22–23] 函数 read_excel 进行文件读取 ─────────────────────────────────
# 课件写法：pd.read_excel('Unit2_Quiz.xlsx', sheet_name='Sheet1')
# 修正：用 pathlib 路径对象代替相对路径字符串
excel_data = pd.read_excel(DATA_FILE, sheet_name="Sheet1")

# ── [p24] head 不加括号 vs 加括号（课件故意演示的常见错误）──────────────────
print("\n── [p24] excel_data.head（不加括号）──")
print(excel_data.head)        # 输出 <bound method ...>：只是“引用”了方法，没有执行

print("\n── [p24] excel_data.head()（加括号）──")
print(excel_data.head())      # 执行方法，显示前 5 行（本例只有 4 行，所以全部显示）

# ── [p25–27] describe() 获得统计信息：均值、标准差、分位数 ───────────────────
print("\n── [p25] excel_data.describe() ──")
print(excel_data.describe())

# ── [p28] columns 得到属性的名称 ────────────────────────────────────────────
print("\n── [p28] excel_data.columns ──")
print(excel_data.columns)

# ── [p29–30] 通过名称访问具体的属性值；访问第 1 个属性 ──────────────────────
print("\n── [p30] excel_data['Chinese'] ──")
print(excel_data["Chinese"])

feature_names = excel_data.columns
print("\n── [p30] excel_data[feature_names[1]] ──")
print(excel_data[feature_names[1]])

# ── [p31] Pandas 变量类型：DataFrame 与 Series ─────────────────────────────
print("\n── [p31] 变量类型 ──")
print(type(excel_data))          # <class 'pandas.DataFrame'>
print(type(excel_data["Math"]))  # <class 'pandas.Series'>

# ── [p32–33] 删除部分列 ───────────────────────────────────────────────────
excel_data_1 = excel_data.drop(["Height"], axis=1)
print("\n── [p32] drop(['Height'], axis=1) ──")
print(excel_data_1.head())

# ── [p34] 绘制发生频率图 ───────────────────────────────────────────────────
# 课件写法：pd.value_counts(excel_data['Graduate']).plot.bar()
# 修正：Series.value_counts()。绘图结果见 ch02_visualization_pandas_numpy.py（脚本模式下需 savefig 才能落盘）
print("\n── [p34] value_counts ──")
print(excel_data["Graduate"].value_counts())
print(excel_data["English"].value_counts())

# ── [p35] 统计信息 ─────────────────────────────────────────────────────────
print("\n── [p35] Math 的 min / max / mean ──")
print(excel_data["Math"].min())
print(excel_data["Math"].max())
print(excel_data["Math"].mean())

# ── [p36–37] 使用 groupby 函数进行分组统计 ──────────────────────────────────
print("\n── [p37] 按照 Graduate 状态分为 2 组，组内样本的均值 ──")
print(excel_data.groupby("Graduate").mean(numeric_only=True))

print("\n── [p37] 按照 Graduate 状态和 Birthplace 分为 4 组，组内样本的均值 ──")
print(excel_data.groupby(["Graduate", "Brithplace"]).mean(numeric_only=True))

print("\n── [p37] 语文成绩高于 100 分的样本，按 Graduate、Birthplace 分 4 组的均值 ──")
print(
    excel_data[excel_data["Chinese"] > 100]
    .groupby(["Graduate", "Brithplace"])
    .mean(numeric_only=True)
)
print("=" * 70)
