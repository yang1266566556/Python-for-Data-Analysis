"""
第6章 智能计算 — 遗传算法（Genetic Algorithm, GA）
对应课件：p62–72（3.1 群解元启发式 / 3.2 基本思想 / 3.3 基本步骤），重点：
          p67 控制参数与染色体编码、p68–69 轮盘赌选择 p = f(x_i)/Σf(x_i)、
          p70 单点交叉、p71 变异（概率 0.0001~0.1）、p72 经典遗传算法五步
知识点：种群 / 实数编码 / 适应度变换 / 轮盘赌 / 单点交叉 / 变异 / 每代最优与平均适应度曲线

说明：本章课件没有 Python 代码，只有算法步骤伪代码（见文档 §3.2「老师原始伪代码（逐页转录）」）。
      本文件为 **补充示例（非课件代码）**，每个函数的注释标出对应的 p72 伪代码步骤编号。
      课件未给定的细节（种群规模、交叉概率、适应度变换方式、实数变异方式）为本文档的具体化假设，见文档 §7。
"""
from pathlib import Path
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

IMG_DIR = Path(__file__).resolve().parents[1] / "assets" / "figures"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"

SEED = 42
BOUNDS = np.array([[-5.12, 5.12], [-5.12, 5.12]])


def rastrigin(x):
    """Rastrigin 函数（与 ch06_01 相同），全局最小值 0 在原点。支持单个解或整列种群 (N,D)。"""
    x = np.asarray(x, dtype=float)
    return np.sum(x ** 2 - 10.0 * np.cos(2 * np.pi * x) + 10.0, axis=-1)


# ───────────────────────── p72 五步的各步实现 ─────────────────────────
def init_population(pop_size, bounds, rng):
    """p72 步骤一「定义一个种群」：pop_size 个个体，实数编码（p67），每维在取值范围内均匀随机。"""
    return rng.uniform(bounds[:, 0], bounds[:, 1], size=(pop_size, bounds.shape[0]))


def to_fitness(fvals):
    """p72 步骤二中的"计算每个个体的适应度"。
    课件把目标函数当作适应度函数（p67），但 p66 说"目标函数值较小 = 适应能力较强"，
    而轮盘赌公式（p69）要求适应度越大越容易被选中，所以最小化问题需要先做变换：
        fitness_i = f_max - f(x_i)      （f_max 为当代最差个体的目标值；最差个体适应度为 0，被淘汰）
    """
    fvals = np.asarray(fvals, dtype=float)
    return fvals.max() - fvals


def roulette_selection(pop, fitness, rng):
    """p68–69「轮盘赌」：p_i = f(x_i) / Σf(x_i)。按概率有放回地抽 pop_size 个个体组成交配池。"""
    total = fitness.sum()
    if total == 0:                 # 种群内所有个体目标值相同（早熟收敛）→ 适应度全 0，退化为等概率选择
        p = np.full(len(pop), 1.0 / len(pop))
    else:
        p = fitness / total
    idx = rng.choice(len(pop), size=len(pop), replace=True, p=p)
    return pop[idx]


def crossover_one_point(parent_a, parent_b, rng=None, cut=None):
    """p70「单点交叉」：先寻找交叉点，再进行基因重组，得到两个子代（与课件二进制示例的"子代1/子代2"一致）。
    课件实数示例 A: [7][11][3] × B: [11][2][8] → 子代 [7][2][8]：交叉点在第 1 个基因之后。
    cut 未指定时在 {1, …, D-1} 中随机选取；cut=k 表示前 k 个基因取自 A，其余取自 B。"""
    cut = int(rng.integers(1, len(parent_a))) if cut is None else cut
    child1 = np.concatenate([parent_a[:cut], parent_b[cut:]])
    child2 = np.concatenate([parent_b[:cut], parent_a[cut:]])
    return child1, child2


def mutate(individual, bounds, pm, sigma, rng):
    """p71「变异」：以极小的概率对编码串上的某个数值进行改变。
    实数编码的做法：每个基因以概率 pm 加上高斯扰动 N(0, σ²)，再截断回取值范围。"""
    child = individual.copy()
    mask = rng.random(len(child)) < pm
    child[mask] += rng.normal(0.0, sigma, size=mask.sum())
    return np.clip(child, bounds[:, 0], bounds[:, 1])


def genetic_algorithm(func, bounds, pop_size=40, n_gen=100, pc=0.9, pm=0.1, sigma=0.5, seed=SEED,
                      keep_snapshots=False, n_elite=0):
    """按 p72 五步组织的遗传算法主循环。

    伪代码 → 代码对应：
      步骤一  init_population
      步骤二  func 计算目标值 → to_fitness → roulette_selection（选择，淘汰其余个体）
      步骤三  交配池两两配对 → crossover_one_point，产生 pop_size 个新个体（保持种群规模不变）
      步骤四  mutate
      步骤五  for gen in range(n_gen)（循环计数器达到阈值 n_gen）
    n_elite：精英保留个数。p72 的经典流程没有这一步，默认 0（忠于课件）；>0 时把当代最好的
    n_elite 个个体原样复制到子代，用于 ch06_04 的对比实验。
    """
    rng = np.random.default_rng(seed)
    bounds = np.asarray(bounds, dtype=float)

    pop = init_population(pop_size, bounds, rng)          # 步骤一
    fvals = func(pop)
    n_eval = pop_size

    hist_best, hist_gen_best, hist_mean = [fvals.min()], [fvals.min()], [fvals.mean()]
    best_x, best_f = pop[fvals.argmin()].copy(), fvals.min()
    snapshots = [pop.copy()] if keep_snapshots else None

    for gen in range(n_gen):                             # 步骤五
        fitness = to_fitness(fvals)                       # 步骤二
        pool = roulette_selection(pop, fitness, rng)

        children = []                                     # 步骤三
        for i in range(0, pop_size - 1, 2):
            a, b = pool[i], pool[i + 1]
            if rng.random() < pc:
                a, b = crossover_one_point(a, b, rng)
            children.extend([a, b])
        if pop_size % 2 == 1:                             # 种群规模为奇数时，最后一个个体直接进入子代
            children.append(pool[-1])
        new_pop = np.array(children)

        for i in range(pop_size):                         # 步骤四
            new_pop[i] = mutate(new_pop[i], bounds, pm, sigma, rng)
        if n_elite > 0:                                   # 精英保留（非 p72 内容，默认关闭）
            elite_idx = np.argsort(fvals)[:n_elite]
            new_pop[:n_elite] = pop[elite_idx]

        pop = new_pop
        fvals = func(pop)
        n_eval += pop_size
        if keep_snapshots:
            snapshots.append(pop.copy())

        k = fvals.argmin()
        if fvals[k] < best_f:
            best_x, best_f = pop[k].copy(), fvals[k]
        hist_best.append(best_f); hist_gen_best.append(fvals.min()); hist_mean.append(fvals.mean())

    return {"best_x": best_x, "best_f": best_f,
            "hist_best": np.array(hist_best), "hist_gen_best": np.array(hist_gen_best),
            "hist_mean": np.array(hist_mean), "pop": pop, "snapshots": snapshots,
            "n_gen": n_gen, "n_eval": n_eval}


def plot_contour(ax, bounds, n=120):
    xs = np.linspace(bounds[0, 0], bounds[0, 1], n)
    ys = np.linspace(bounds[1, 0], bounds[1, 1], n)
    X, Y = np.meshgrid(xs, ys)
    Z = rastrigin(np.stack([X, Y], axis=-1))
    cs = ax.contourf(X, Y, Z, levels=30, cmap="viridis")
    return cs


def main():
    t0 = time.time()
    rng = np.random.default_rng(SEED)

    print("── [p69] 轮盘赌：个体被选择的概率 p_i = f(x_i) / Σf(x_i)（演示 5 个个体）──")
    demo_f = np.array([30.0, 10.0, 2.0, 60.0, 45.0])
    demo_fit = to_fitness(demo_f)
    demo_p = demo_fit / demo_fit.sum()
    for i, (f, fit, p) in enumerate(zip(demo_f, demo_fit, demo_p)):
        print(f"个体{i}: 目标值 {f:>5.1f}  适应度 {fit:>5.1f}  被选择概率 {p:.3f}")
    print("→ 目标值最小（适应度最大）的个体 2 被选中的概率最高；目标值最大的个体 3 适应度为 0，被淘汰")

    print("\n── [p70] 单点交叉示例：A=[7,11,3], B=[11,2,8]（交叉点在第 1 个基因之后）──")
    c1, c2 = crossover_one_point(np.array([7.0, 11.0, 3.0]), np.array([11.0, 2.0, 8.0]), cut=1)
    print(f"交叉点 cut=1，子代1 = {c1.tolist()}（即课件示例），子代2 = {c2.tolist()}")

    print("\n── [p71] 变异示例：对 [7,2,8] 以 pm=0.5、σ=0.5 做实数变异（两次）──")
    for _ in range(2):
        print("  ", np.round(mutate(np.array([7.0, 2.0, 8.0]), np.array([[0, 10]] * 3), 0.5, 0.5, rng), 3).tolist())

    pop_size, n_gen, pc, pm, sigma = 40, 100, 0.9, 0.1, 0.5
    print(f"\n── [p72] 经典遗传算法五步（种群 {pop_size}，代数 {n_gen}，交叉概率 {pc}，变异概率 {pm}，σ={sigma}）──")
    res = genetic_algorithm(rastrigin, BOUNDS, pop_size=pop_size, n_gen=n_gen, pc=pc, pm=pm, sigma=sigma,
                            seed=SEED, keep_snapshots=True)
    print(f"目标函数调用次数: {res['n_eval']}（= 种群规模 × (代数+1)）")
    print(f"初始代: 最优 {res['hist_gen_best'][0]:.4f}, 平均 {res['hist_mean'][0]:.4f}")
    print(f"最终代: 最优 {res['hist_gen_best'][-1]:.4f}, 平均 {res['hist_mean'][-1]:.4f}")
    print(f"历史最优: x* = [{res['best_x'][0]:.4f}, {res['best_x'][1]:.4f}], f(x*) = {res['best_f']:.6f}（理论最小值 0）")

    print("\n── [p72] 每 10 代记录一次：当代最优 / 平均目标值 / 历史最优 ──")
    print(f"{'代数':>4} {'当代最优':>10} {'当代平均':>10} {'历史最优':>10}")
    for g in range(0, n_gen + 1, 10):
        print(f"{g:>4d} {res['hist_gen_best'][g]:>10.4f} {res['hist_mean'][g]:>10.4f} {res['hist_best'][g]:>10.4f}")

    # ── 图 3：每代最优 / 平均目标值曲线 ──
    fig, ax = plt.subplots(figsize=(8, 4.5))
    g = np.arange(n_gen + 1)
    ax.plot(g, res["hist_gen_best"], color="tab:blue", lw=1.2, label="当代最优（越小越好）")
    ax.plot(g, res["hist_mean"], color="tab:orange", lw=1.2, label="当代平均")
    ax.plot(g, res["hist_best"], color="tab:red", lw=2, ls="--", label="历史最优（跨代记录，不参与进化）")
    ax.set_xlabel("代数（步骤二到步骤四循环次数）"); ax.set_ylabel("Rastrigin 目标函数值 f(x)")
    ax.set_yscale("log")
    ax.set_title("图 ch06-3 遗传算法：每代最优 / 平均目标值（对数纵轴）")
    ax.legend(); ax.grid(alpha=0.3)
    fig.savefig(IMG_DIR / "ch06_fig3_ga_fitness.png", dpi=120, bbox_inches="tight")
    plt.close(fig)

    # ── 图 4：种群在等高线图上的分布快照 ──
    fig, axes = plt.subplots(1, 4, figsize=(16, 4.2))
    for ax, gi in zip(axes, [0, 10, 40, 100]):
        cs = plot_contour(ax, BOUNDS)
        snap = res["snapshots"][gi]
        ax.scatter(snap[:, 0], snap[:, 1], s=18, color="tab:orange", edgecolor="k", linewidth=0.4, zorder=4)
        k = rastrigin(snap).argmin()
        ax.scatter(snap[k, 0], snap[k, 1], marker="*", s=220, color="tab:red", edgecolor="k", zorder=5)
        ax.plot(0, 0, "kx", ms=9, mew=2, zorder=5)
        ax.set_title(f"第 {gi} 代：当代最优 {res['hist_gen_best'][gi]:.3f}")
        ax.set_xlim(BOUNDS[0]); ax.set_ylim(BOUNDS[1]); ax.set_xlabel("x1")
        if gi == 0:
            ax.set_ylabel("x2")
    fig.colorbar(cs, ax=axes, label="f(x)", shrink=0.9)
    fig.suptitle("图 ch06-4 遗传算法种群分布（橙点=个体，红星=当代最优，×=理论全局最小）", y=1.03)
    fig.savefig(IMG_DIR / "ch06_fig4_ga_population.png", dpi=120, bbox_inches="tight")
    plt.close(fig)

    OUTPUT_DIR.mkdir(exist_ok=True)
    with open(OUTPUT_DIR / "ch06_ga_history.csv", "w", encoding="utf-8") as fp:
        fp.write("gen,best_of_gen,mean,best_so_far\n")
        for k in range(n_gen + 1):
            fp.write(f"{k},{res['hist_gen_best'][k]:.6f},{res['hist_mean'][k]:.6f},{res['hist_best'][k]:.6f}\n")
    print("\n图片已保存:", IMG_DIR / "ch06_fig3_ga_fitness.png", "|", IMG_DIR / "ch06_fig4_ga_population.png")
    print(f"每代记录已保存: {OUTPUT_DIR / 'ch06_ga_history.csv'}（{n_gen + 1} 行）")
    print(f"耗时 {time.time() - t0:.2f}s")


if __name__ == "__main__":
    main()
