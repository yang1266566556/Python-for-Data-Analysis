"""
第6章 智能计算 — 模拟退火（Simulated Annealing, SA）
对应课件：p40–55（2.1 单解元启发式 / 2.2 核心思想 / 2.3 基本流程），重点：
          p42 实数编码、p43 初始温度 T0、p44 能量 E、p45 邻域扰动、
          p49 接受概率 P_T = exp(-(f(i+1)-f(i))/T)、p53 比率法降温 T = T×τ、p54 六步流程
知识点：单解元启发式 / 邻域扰动 / Metropolis 接受准则 / 降温 / 收敛曲线 / 搜索轨迹

说明：本章课件没有 Python 代码，只有算法步骤伪代码（见文档 §2.2「老师原始伪代码（逐页转录）」）。
      本文件为 **补充示例（非课件代码）**，每个函数的注释标出对应的 p54 伪代码步骤编号。
      伪代码未给定的细节（邻域步长、T0、τ、终止温度）均为本文档的具体化假设，见文档 §7。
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
BOUNDS = np.array([[-5.12, 5.12], [-5.12, 5.12]])   # 每维 [下界, 上界]


# ───────────────────────── 目标函数 ─────────────────────────
def rastrigin(x):
    """Rastrigin 函数：f(x) = Σ[x_i² − 10cos(2πx_i)] + 10D，全局最小值 0 在原点，遍布大量局部极小。"""
    x = np.asarray(x, dtype=float)
    return float(np.sum(x ** 2 - 10.0 * np.cos(2 * np.pi * x) + 10.0))


# ───────────────────────── p54 六步的各步实现 ─────────────────────────
def create_initial_point(bounds, rng):
    """p54 步骤 1「创建初始点」：实数编码（p42），在取值范围内均匀随机生成。"""
    return rng.uniform(bounds[:, 0], bounds[:, 1])


def create_neighbor(x, bounds, sigma, rng):
    """p54 步骤 2「在邻域内创建一个新解」：对第 i 个解加高斯扰动（p45），
    超出范围的分量截断回边界（对应步骤 3 的"可行性"判断）。"""
    x_new = x + rng.normal(0.0, sigma, size=x.shape)
    return np.clip(x_new, bounds[:, 0], bounds[:, 1])


def energy(x):
    """p54 步骤 3「判断解的可行性与适应度」：能量 E = 目标函数值，E 越小解越好（p44）。"""
    return rastrigin(x)


def accept_probability(e_cur, e_new, T):
    """p54 步骤 4「选择一个解」：新解更优直接接受；否则以 P_T = exp(-(f(i+1)-f(i))/T) 接受（p49）。"""
    if e_new <= e_cur:
        return 1.0
    return float(np.exp(-(e_new - e_cur) / T))


def cool_temperature(T, tau):
    """p54 步骤 5「更改温度」：比率法 T = T×τ（p53）。"""
    return T * tau


def simulated_annealing(func, bounds, T0=100.0, tau=0.99, T_min=1e-3, sigma=0.5, seed=SEED):
    """按 p54 六步组织的模拟退火主循环。

    伪代码 → 代码对应：
      步骤 1  create_initial_point
      步骤 2  create_neighbor
      步骤 3  energy（越界解已在步骤 2 截断，保证可行）
      步骤 4  accept_probability + 与 U(0,1) 比较
      步骤 5  cool_temperature
      步骤 6  while T > T_min（比率法下 T 永远不会精确等于 0，故用 T_min 作为"温度为 0"的工程判据）
    """
    rng = np.random.default_rng(seed)
    bounds = np.asarray(bounds, dtype=float)

    # 步骤 1：创建初始点；初始温度 T0（p43）
    x = create_initial_point(bounds, rng)
    e = func(x)
    best_x, best_e = x.copy(), e
    T = T0

    hist_T, hist_e, hist_best, traj, traj_T = [T], [e], [best_e], [x.copy()], [T]
    n_accept_worse, n_eval = 0, 1

    while T > T_min:                                  # 步骤 6：循环，直至温度降为 0
        x_new = create_neighbor(x, bounds, sigma, rng)   # 步骤 2
        e_new = energy(x_new)                           # 步骤 3
        if rng.random() < accept_probability(e, e_new, T):   # 步骤 4
            if e_new > e:
                n_accept_worse += 1
            x, e = x_new, e_new
            traj.append(x.copy())
            traj_T.append(T)
        if e < best_e:
            best_x, best_e = x.copy(), e
        n_eval += 1
        T = cool_temperature(T, tau)                   # 步骤 5
        hist_T.append(T); hist_e.append(e); hist_best.append(best_e)

    return {
        "best_x": best_x, "best_f": best_e,
        "hist_T": np.array(hist_T), "hist_e": np.array(hist_e), "hist_best": np.array(hist_best),
        "traj": np.array(traj), "traj_T": np.array(traj_T),
        "n_accept_worse": n_accept_worse, "n_iter": len(hist_T) - 1, "n_eval": n_eval,
    }


def plot_contour(ax, bounds, n=120):
    """在 ax 上画 Rastrigin 等高线（供轨迹图使用）。"""
    xs = np.linspace(bounds[0, 0], bounds[0, 1], n)
    ys = np.linspace(bounds[1, 0], bounds[1, 1], n)
    X, Y = np.meshgrid(xs, ys)
    Z = np.array([[rastrigin(np.array([a, b])) for a in xs] for b in ys])
    cs = ax.contourf(X, Y, Z, levels=30, cmap="viridis")
    ax.contour(X, Y, Z, levels=30, colors="k", linewidths=0.3, alpha=0.4)
    return cs


def main():
    t0 = time.time()
    print("── [p49] 接受概率 P_T = exp(-ΔE / T)：温度越高，越容易接受较差的解 ──")
    print(f"{'ΔE':>6} | " + " | ".join(f"T={T:>6g}" for T in [100, 10, 1, 0.1]))
    for dE in [0.1, 1.0, 5.0, 20.0]:
        print(f"{dE:>6.1f} | " + " | ".join(f"{np.exp(-dE / T):>8.4f}" for T in [100, 10, 1, 0.1]))

    T0, tau, T_min, sigma = 100.0, 0.99, 1e-3, 0.5
    print(f"\n── [p54] 模拟退火六步（参数：T0={T0:g}, τ={tau}, T_min={T_min:g}, 邻域步长 σ={sigma}）──")
    res = simulated_annealing(rastrigin, BOUNDS, T0=T0, tau=tau, T_min=T_min, sigma=sigma, seed=SEED)
    print(f"迭代次数（步骤 2–5 执行轮数）: {res['n_iter']}，目标函数调用次数: {res['n_eval']}")
    print(f"接受较差解的次数: {res['n_accept_worse']}（p58：增加随机性，帮助逃出局部极小）")
    print(f"起点: x0 = [{res['traj'][0][0]:.4f}, {res['traj'][0][1]:.4f}], f(x0) = {res['hist_e'][0]:.4f}")
    print(f"最优解: x* = [{res['best_x'][0]:.4f}, {res['best_x'][1]:.4f}], f(x*) = {res['best_f']:.6f}（理论最小值 0 在原点）")
    print(f"终点（当前解）: x = [{res['traj'][-1][0]:.4f}, {res['traj'][-1][1]:.4f}], f = {res['hist_e'][-1]:.6f}")

    print("\n── [p50–51] 每 150 轮记录一次：温度 T / 当前能量 E / 历史最优 ──")
    print(f"{'轮次':>6} {'温度T':>12} {'当前E':>10} {'历史最优':>10}")
    for k in range(0, res["n_iter"] + 1, 150):
        print(f"{k:>6d} {res['hist_T'][k]:>12.4f} {res['hist_e'][k]:>10.4f} {res['hist_best'][k]:>10.4f}")
    print(f"{res['n_iter']:>6d} {res['hist_T'][-1]:>12.6f} {res['hist_e'][-1]:>10.4f} {res['hist_best'][-1]:>10.4f}")

    # ── 图 1：温度与目标值收敛曲线 ──
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    it = np.arange(res["n_iter"] + 1)
    axes[0].plot(it, res["hist_T"], color="tab:red")
    axes[0].set_yscale("log"); axes[0].set_xlabel("迭代轮次（步骤 2–5 循环次数）"); axes[0].set_ylabel("温度 T（对数轴）")
    axes[0].set_title("p53 比率法降温：T = T × τ (τ=0.99)"); axes[0].grid(alpha=0.3)
    axes[1].plot(it, res["hist_e"], color="tab:gray", lw=0.8, label="当前解的能量 E（会出现上升）")
    axes[1].plot(it, res["hist_best"], color="tab:blue", lw=2, label="历史最优 f_best")
    axes[1].set_xlabel("迭代轮次"); axes[1].set_ylabel("目标函数值 f(x)")
    axes[1].set_title("Rastrigin 函数值随迭代的变化"); axes[1].legend(); axes[1].grid(alpha=0.3)
    fig.suptitle("图 ch06-1 模拟退火：温度下降与目标值收敛", y=1.02)
    fig.savefig(IMG_DIR / "ch06_fig1_sa_convergence.png", dpi=120, bbox_inches="tight")
    plt.close(fig)

    # ── 图 2：搜索轨迹 ──
    fig, ax = plt.subplots(figsize=(7, 6))
    cs = plot_contour(ax, BOUNDS)
    traj = res["traj"]
    pts = traj.reshape(-1, 1, 2)
    from matplotlib.collections import LineCollection
    lc = LineCollection(np.concatenate([pts[:-1], pts[1:]], axis=1), cmap="coolwarm", linewidths=1.2)
    lc.set_array(np.arange(len(traj) - 1))
    ax.add_collection(lc)
    ax.scatter(traj[0, 0], traj[0, 1], marker="o", s=80, color="tab:blue", edgecolor="k", zorder=5, label="步骤 1 初始点")
    ax.scatter(res["best_x"][0], res["best_x"][1], marker="*", s=220, color="tab:red", edgecolor="k", zorder=6,
               label=f"历史最优 f={res['best_f']:.3f}")
    ax.plot(0, 0, "kx", ms=10, mew=2, label="理论全局最小 (0,0)")
    fig.colorbar(lc, ax=ax, label="接受序号（蓝→红 = 低温 → 高温）")
    fig.colorbar(cs, ax=ax, label="f(x)", location="left")
    ax.set_xlim(BOUNDS[0]); ax.set_ylim(BOUNDS[1]); ax.set_xlabel("x1"); ax.set_ylabel("x2")
    ax.set_title("图 ch06-2 模拟退火搜索轨迹（只画被接受的解）")
    ax.legend(loc="lower left", fontsize=8)
    fig.savefig(IMG_DIR / "ch06_fig2_sa_trajectory.png", dpi=120, bbox_inches="tight")
    plt.close(fig)

    OUTPUT_DIR.mkdir(exist_ok=True)
    with open(OUTPUT_DIR / "ch06_sa_history.csv", "w", encoding="utf-8") as fp:
        fp.write("iter,T,current_f,best_f\n")
        for k in range(res["n_iter"] + 1):
            fp.write(f"{k},{res['hist_T'][k]:.6f},{res['hist_e'][k]:.6f},{res['hist_best'][k]:.6f}\n")
    print("\n图片已保存:", IMG_DIR / "ch06_fig1_sa_convergence.png", "|", IMG_DIR / "ch06_fig2_sa_trajectory.png")
    print(f"每代记录已保存: {OUTPUT_DIR / 'ch06_sa_history.csv'}（{res['n_iter'] + 1} 行）")
    print(f"耗时 {time.time() - t0:.2f}s")


if __name__ == "__main__":
    main()
