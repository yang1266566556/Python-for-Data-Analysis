"""
第6章 智能计算 — 三种算法对比、参数实验与特征子集选择应用
对应课件：p53（降温系数 τ）、p62–64（多次启动 SA / 信息共享）、p71（变异概率 0.0001~0.1）、
          p79–82（惯性权重 w 的作用）、p42（0-1/实数编码）、p24（老师论文中的"从 166 张图像中选训练图像"即子集选择问题）
知识点：公平比较（相同目标函数调用次数）/ 参数敏感性 / 把元启发式用于机器学习的特征选择

说明：本文件为 **补充示例（非课件代码）**，复用 ch06_01/02/03 中已按伪代码实现的
      simulated_annealing / genetic_algorithm / pso。参数实验部分为了让结论不依赖单一随机序列，
      用 seed = 42–46 共 5 个随机种子取平均（主结果仍以 seed=42 为准）。
"""
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.datasets import load_wine
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch06_simulated_annealing import simulated_annealing   # noqa: E402
from ch06_genetic_algorithm import genetic_algorithm, rastrigin   # noqa: E402
from ch06_particle_swarm_optimization import pso           # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"
BOUNDS = np.array([[-5.12, 5.12], [-5.12, 5.12]])
SEEDS = [42, 43, 44, 45, 46]          # 参数实验用的 5 个种子，42 为其余脚本统一使用的种子


def best_so_far_curve(res, key, per_iter):
    """把某算法的"每轮最优"序列换算成 (目标函数调用次数, 历史最优) 曲线，便于公平比较。"""
    y = np.asarray(res[key])
    n = np.arange(len(y)) * per_iter + per_iter
    return n, y


# ═══════════════════ 1. 三种算法在同一函数上的收敛对比 ═══════════════════
def part1_compare():
    print("── [p54 / p72 / p84] 三种算法在 Rastrigin 上的收敛对比（seed=42，目标函数调用次数都约为 5000）──")
    sa = simulated_annealing(rastrigin, BOUNDS, T0=100, tau=0.998, T_min=1e-3, sigma=0.5, seed=42)
    ga = genetic_algorithm(rastrigin, BOUNDS, pop_size=50, n_gen=100, seed=42)
    ps = pso(rastrigin, BOUNDS, n_particles=50, n_iter=100, w=0.8, c1=2.0, c2=2.0, vmax=2.0, seed=42)
    runs = [
        ("模拟退火 SA（单解）", sa, "hist_best", 1),
        ("遗传算法 GA（群解）", ga, "hist_best", 50),
        ("粒子群 PSO（群解）", ps, "hist_gbest", 50),
    ]
    print(f"{'算法':<16}{'目标函数调用':>10}{'历史最优 f':>14}{'最优解 x':>22}")
    for name, res, key, per in runs:
        print(f"{name:<16}{res['n_eval']:>10d}{res['best_f']:>14.6f}   [{res['best_x'][0]:>7.4f},{res['best_x'][1]:>7.4f}]")

    fig, ax = plt.subplots(figsize=(8.5, 5))
    for (name, res, key, per), color in zip(runs, ["tab:red", "tab:green", "tab:blue"]):
        n, y = best_so_far_curve(res, key, per)
        ax.plot(n, np.maximum(y, 1e-4), color=color, lw=2, label=f"{name}，最终 {res['best_f']:.4f}")
    ax.set_yscale("log"); ax.set_xlabel("目标函数调用次数（计算预算）"); ax.set_ylabel("历史最优 f(x)（对数纵轴）")
    ax.set_title("图 ch06-7 三种元启发式算法收敛对比（Rastrigin 2D，seed=42）")
    ax.legend(); ax.grid(alpha=0.3)
    fig.savefig(IMG_DIR / "ch06_fig7_compare_convergence.png", dpi=120, bbox_inches="tight")
    plt.close(fig)
    return sa, ga, ps


# ═══════════════════ 2. 参数实验 ═══════════════════
def part2_tau():
    print("\n── [p53] 降温系数 τ 的影响（T0=100，T_min=1e-3，σ=0.5；5 个种子取平均）──")
    taus = [0.999, 0.995, 0.99, 0.95]
    print(f"{'τ':>7}{'迭代次数':>10}{'最终历史最优(均值±std)':>26}")
    fig, ax = plt.subplots(figsize=(8.5, 5))
    for tau, color in zip(taus, ["tab:red", "tab:orange", "tab:green", "tab:gray"]):
        finals, curves, xs = [], [], []
        for s in SEEDS:
            r = simulated_annealing(rastrigin, BOUNDS, T0=100, tau=tau, T_min=1e-3, sigma=0.5, seed=s)
            finals.append(r["best_f"]); curves.append(r["hist_best"]); xs.append(np.arange(len(r["hist_best"])))
        n_max = max(len(c) for c in curves)
        grid = np.arange(n_max)
        mean_curve = np.mean([np.interp(grid, x, np.maximum(c, 1e-4)) for x, c in zip(xs, curves)], axis=0)
        ax.plot(grid, mean_curve, color=color, lw=2, label=f"τ={tau}（{len(curves[0]) - 1} 次迭代）")
        print(f"{tau:>7.3f}{len(curves[0]) - 1:>10d}{np.mean(finals):>18.4f} ± {np.std(finals):.4f}   各种子: "
              + ", ".join(f"{v:.3f}" for v in finals))
    ax.set_yscale("log"); ax.set_xlabel("迭代轮次"); ax.set_ylabel("历史最优 f(x)（5 种子平均，对数纵轴）")
    ax.set_title("图 ch06-8 降温系数 τ 对模拟退火的影响（p53：复杂问题需较慢退火）")
    ax.legend(); ax.grid(alpha=0.3)
    fig.savefig(IMG_DIR / "ch06_fig8_param_tau.png", dpi=120, bbox_inches="tight")
    plt.close(fig)


def part2_pm():
    print("\n── [p71] 变异概率 pm 的影响（种群 40，100 代，pc=0.9，σ=0.5；5 个种子取平均）──")
    pms = [0.001, 0.01, 0.1, 0.3]
    print(f"{'pm':>7}{'最终历史最优(均值±std)':>26}")
    fig, ax = plt.subplots(figsize=(8.5, 5))
    for pm, color in zip(pms, ["tab:gray", "tab:blue", "tab:green", "tab:red"]):
        finals, curves = [], []
        for s in SEEDS:
            r = genetic_algorithm(rastrigin, BOUNDS, pop_size=40, n_gen=100, pm=pm, seed=s)
            finals.append(r["best_f"]); curves.append(np.maximum(r["hist_best"], 1e-3))
        ax.plot(np.arange(101), np.mean(curves, axis=0), color=color, lw=2, label=f"pm={pm}")
        print(f"{pm:>7.3f}{np.mean(finals):>18.4f} ± {np.std(finals):.4f}   各种子: " + ", ".join(f"{v:.3f}" for v in finals))
    ax.set_yscale("log"); ax.set_xlabel("代数"); ax.set_ylabel("历史最优 f(x)（5 种子平均，对数纵轴）")
    ax.set_title("图 ch06-9 变异概率 pm 对遗传算法的影响（p71：变异概率通常 0.0001~0.1）")
    ax.legend(); ax.grid(alpha=0.3)
    fig.savefig(IMG_DIR / "ch06_fig9_param_mutation.png", dpi=120, bbox_inches="tight")
    plt.close(fig)


def part2_w():
    print("\n── [p79–82] 惯性权重 w 的影响（粒子 30，100 次迭代，c1=c2=2.0，vmax=2.0；5 个种子取平均）──")
    ws = [0.0, 0.4, 0.8, 1.2]
    print(f"{'w':>7}{'最终 gbest(均值±std)':>26}{'最终粒子平均 f':>16}")
    fig, ax = plt.subplots(figsize=(8.5, 5))
    for w, color in zip(ws, ["tab:gray", "tab:blue", "tab:green", "tab:red"]):
        finals, curves, means = [], [], []
        for s in SEEDS:
            r = pso(rastrigin, BOUNDS, n_particles=30, n_iter=100, w=w, c1=2.0, c2=2.0, vmax=2.0, seed=s)
            finals.append(r["best_f"]); curves.append(np.maximum(r["hist_gbest"], 1e-4)); means.append(r["hist_mean"][-1])
        ax.plot(np.arange(101), np.mean(curves, axis=0), color=color, lw=2, label=f"w={w}")
        print(f"{w:>7.1f}{np.mean(finals):>18.4f} ± {np.std(finals):.4f}   各种子: "
              + ", ".join(f"{v:.3f}" for v in finals) + f"   {np.mean(means):>10.3f}")
    ax.set_yscale("log"); ax.set_xlabel("迭代次数"); ax.set_ylabel("gbest（5 种子平均，对数纵轴）")
    ax.set_title("图 ch06-10 惯性权重 w 对粒子群的影响（p82：惯性项有助于逃离局部极小）")
    ax.legend(); ax.grid(alpha=0.3)
    fig.savefig(IMG_DIR / "ch06_fig10_param_w.png", dpi=120, bbox_inches="tight")
    plt.close(fig)


def part2_elite_and_restarts(sa_seed42_f):
    print("\n── [p62–64] 单解方法依赖初始状态：多次启动 SA vs 群解方法的信息共享（seed=42）──")
    print("p63 的做法：启动 10 次模拟退火，取最优。下面用 seed=42–51 启动 10 次 ch06_01 的默认参数：")
    finals = [simulated_annealing(rastrigin, BOUNDS, seed=s)["best_f"] for s in range(42, 52)]
    print("  10 次的最终历史最优: " + ", ".join(f"{v:.3f}" for v in finals))
    print(f"  其中 10 次的最优 = {min(finals):.4f}，最差 = {max(finals):.4f}，达全局最优附近(<0.1)的次数 = {sum(v < 0.1 for v in finals)}/10")
    ga_e0 = genetic_algorithm(rastrigin, BOUNDS, pop_size=40, n_gen=100, seed=42, n_elite=0)
    ga_e2 = genetic_algorithm(rastrigin, BOUNDS, pop_size=40, n_gen=100, seed=42, n_elite=2)
    print(f"  GA（p72 经典流程，无精英保留）历史最优 = {ga_e0['best_f']:.4f}；加 2 个精英保留后 = {ga_e2['best_f']:.4f}（精英保留非课件内容）")


# ═══════════════════ 3. 贴近机器学习的应用：5 特征子集搜索 ═══════════════════
def part3_feature_selection():
    print("\n── [p42] 应用：用 SA / GA / PSO 做 wine 数据集的 5 特征子集选择（适应度 = KNN 5 折交叉验证准确率）──")
    X, y = load_wine(return_X_y=True)
    n_features = X.shape[1]
    k = 5
    print(f"数据集 load_wine: X.shape={X.shape}, 类别数={len(np.unique(y))}；要求恰好选 {k} 个特征")
    print("编码方式（p42 实数编码）：每个解是 13 维实数向量，取数值最大的 5 维对应的特征组成子集。")

    cache = {}

    def decode(x):
        """把一个 13 维实数解解码为特征子集（下标升序的元组，可作缓存键）；支持整群批量解码。"""
        x = np.asarray(x, dtype=float)
        if x.ndim == 1:
            return tuple(sorted(np.argsort(-x)[:k].tolist()))
        return [tuple(sorted(np.argsort(-row)[:k].tolist())) for row in x]

    def fitness_of_subset(subset):
        if subset not in cache:
            clf = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5))
            cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
            cache[subset] = cross_val_score(clf, X[:, list(subset)], y, cv=cv).mean()
        return cache[subset]

    def objective(x):
        """三种算法都是最小化问题，所以目标 = 1 − CV 准确率（越小越好）。GA 会整群调用。"""
        subs = decode(x)
        if isinstance(subs, tuple):
            return 1.0 - fitness_of_subset(subs)
        return np.array([1.0 - fitness_of_subset(s) for s in subs])

    full_acc = fitness_of_subset(tuple(range(n_features)))
    print(f"基线：全部 13 个特征，KNN 5 折 CV 准确率 = {full_acc:.4f}")

    bounds_fs = np.array([[-2.0, 2.0]] * n_features)
    sa = simulated_annealing(objective, bounds_fs, T0=0.05, tau=0.995, T_min=1e-4, sigma=0.4, seed=42)
    ga = genetic_algorithm(objective, bounds_fs, pop_size=30, n_gen=60, pc=0.9, pm=0.1, sigma=0.4, seed=42)
    ps = pso(objective, bounds_fs, n_particles=30, n_iter=60, w=0.8, c1=2.0, c2=2.0, vmax=1.0, v_init=1.0, seed=42)
    runs = [("SA", sa, "hist_best", 1), ("GA", ga, "hist_best", 30), ("PSO", ps, "hist_gbest", 30)]
    print(f"{'算法':<6}{'目标函数调用':>10}{'去重后实际CV次数':>16}{'最佳 CV 准确率':>14}  选中的特征")
    fig, ax = plt.subplots(figsize=(8.5, 5))
    for (name, res, key, per), color in zip(runs, ["tab:red", "tab:green", "tab:blue"]):
        n_evals, curve = best_so_far_curve(res, key, per)
        print(f"{name:<6}{res['n_eval']:>10d}{len(cache):>16d}{1 - res['best_f']:>14.4f}  {decode(res['best_x'])}")
        ax.plot(n_evals, 1 - curve, color=color, lw=2, label=f"{name}（最佳 {1 - res['best_f']:.4f}）")
    print("说明：三种算法用同一个缓存，'去重后实际 CV 次数'为三者合计。")
    print("特征编号对应 load_wine 的 feature_names 下标（0 alcohol, 1 malic_acid, 2 ash, 3 alcalinity_of_ash, "
          "4 magnesium, 5 total_phenols, 6 flavanoids, 7 nonflavanoid_phenols, 8 proanthocyanins, 9 color_intensity, "
          "10 hue, 11 od280/od315_of_diluted_wines, 12 proline）")
    ax.axhline(full_acc, color="k", ls="--", lw=1, label=f"全部 13 特征基线 {full_acc:.4f}")
    ax.set_xlabel("目标函数调用次数"); ax.set_ylabel("最佳 5 折 CV 准确率")
    ax.set_title("图 ch06-11 用元启发式搜索 5 特征子集（wine + KNN）")
    ax.legend(loc="lower right"); ax.grid(alpha=0.3)
    fig.savefig(IMG_DIR / "ch06_fig11_feature_selection.png", dpi=120, bbox_inches="tight")
    plt.close(fig)

    # 多种子汇总（看结果是否稳定）
    rows = []
    for name, fn in [("SA", lambda s: simulated_annealing(objective, bounds_fs, T0=0.05, tau=0.995, T_min=1e-4, sigma=0.4, seed=s)),
                     ("GA", lambda s: genetic_algorithm(objective, bounds_fs, pop_size=30, n_gen=60, pm=0.1, sigma=0.4, seed=s)),
                     ("PSO", lambda s: pso(objective, bounds_fs, n_particles=30, n_iter=60, w=0.8, c1=2.0, c2=2.0, vmax=1.0, seed=s))]:
        accs = [1 - fn(s)["best_f"] for s in SEEDS]
        rows.append((name, accs))
        print(f"  {name:<4} seed 42–46 最佳 CV 准确率: " + ", ".join(f"{a:.4f}" for a in accs) + f"  (均值 {np.mean(accs):.4f})")
    print("注意：这是教学演示——子集选择与评估用了同一套 CV，最佳准确率偏乐观；严格做法需嵌套 CV。")
    return rows


def main():
    t0 = time.time()
    part1_compare()
    part2_tau()
    part2_pm()
    part2_w()
    part2_elite_and_restarts(None)
    part3_feature_selection()
    OUTPUT_DIR.mkdir(exist_ok=True)
    print("\n图片已保存:",
          IMG_DIR / "ch06_fig7_compare_convergence.png",
          IMG_DIR / "ch06_fig8_param_tau.png",
          IMG_DIR / "ch06_fig9_param_mutation.png",
          IMG_DIR / "ch06_fig10_param_w.png",
          IMG_DIR / "ch06_fig11_feature_selection.png")
    print(f"耗时 {time.time() - t0:.2f}s")


if __name__ == "__main__":
    main()
