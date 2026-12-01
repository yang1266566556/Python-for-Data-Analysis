"""
第6章 智能计算 — 粒子群优化（Particle Swarm Optimization, PSO）
对应课件：p74–84（4.1 群智能 / 4.2 基本思想与基本步骤），重点：
          p77 控制参数（位置、速度）、p78 pbest / gbest、
          p79 速度更新公式 V = wV + c1 r1 (pbest − P) + c2 r2 (gbest − P)、p81 速度上限、
          p83 位置更新公式 P = P + V、p84 四步流程；动画参数 w=0.8, c1=c2=2.0
知识点：群智能 / 个体最优与全局最优记忆 / 惯性-认知-社会三项 / 速度上限 / 收敛曲线 / 粒子轨迹

说明：本章课件没有 Python 代码，只有算法步骤伪代码（见文档 §4.2「老师原始伪代码（逐页转录）」）。
      本文件为 **补充示例（非课件代码）**，每个函数的注释标出对应的 p84 伪代码步骤编号。
      参数 w=0.8, c1=c2=2.0 与 p84 动画画面一致；课件未给定的细节（种群规模、迭代次数、速度上限、
      位置越界处理）为本文档的具体化假设，见文档 §7。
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
    """Rastrigin 函数（与 ch06_01/ch06_02 相同）。支持单个粒子或整群粒子 (N,D)。"""
    x = np.asarray(x, dtype=float)
    return np.sum(x ** 2 - 10.0 * np.cos(2 * np.pi * x) + 10.0, axis=-1)


# ───────────────────────── p84 四步的各步实现 ─────────────────────────
def init_swarm(n_particles, bounds, v_init, rng):
    """p84 步骤一「控制参数设定与种群初始化」：位置 = 决策变量取值（p77），在范围内均匀随机；
    速度 = 与决策变量维度相同的随机数（p77），在 [-v_init, v_init] 内均匀随机。"""
    dim = bounds.shape[0]
    pos = rng.uniform(bounds[:, 0], bounds[:, 1], size=(n_particles, dim))
    vel = rng.uniform(-v_init, v_init, size=(n_particles, dim))
    return pos, vel


def update_velocity(vel, pos, pbest, gbest, w, c1, c2, vmax, rng):
    """p84 步骤三（速度部分），p79 公式：
        V_i ← w·V_i  +  c1·r1·(pbest_i − P_i)  +  c2·r2·(gbest − P_i)
              惯性         认知（个体最优）          社会（全局最优）
    r1、r2 为 [0,1) 内均匀随机数，每个粒子每一维各取一次；
    再按 p81「设定速度的上限，防止粒子移动过快」截断到 [-vmax, vmax]。"""
    r1 = rng.random(vel.shape)
    r2 = rng.random(vel.shape)
    inertia = w * vel
    cognitive = c1 * r1 * (pbest - pos)
    social = c2 * r2 * (gbest - pos)
    new_vel = inertia + cognitive + social
    return np.clip(new_vel, -vmax, vmax)


def update_position(pos, vel, bounds):
    """p84 步骤三（位置部分），p83 公式：P_i ← P_i + V_i（移动到新的位置）；
    超出取值范围的位置截断回边界（课件未说明越界处理，此为实现假设）。"""
    return np.clip(pos + vel, bounds[:, 0], bounds[:, 1])


def pso(func, bounds, n_particles=30, n_iter=100, w=0.8, c1=2.0, c2=2.0, vmax=2.0, v_init=2.0,
        seed=SEED, keep_snapshots=False):
    """按 p84 四步组织的粒子群主循环。

    伪代码 → 代码对应：
      步骤一  init_swarm（w、c1、c2、vmax 即"控制参数设定"）
      步骤二  func 计算目标值 → 更新 pbest_i（个体历史最优位置）与 gbest（全局最优位置）
      步骤三  update_velocity → update_position
      步骤四  for t in range(n_iter)（循环次数达到最大值）
    """
    rng = np.random.default_rng(seed)
    bounds = np.asarray(bounds, dtype=float)

    pos, vel = init_swarm(n_particles, bounds, v_init, rng)     # 步骤一
    fvals = func(pos)
    pbest, pbest_f = pos.copy(), fvals.copy()                   # p78：初始时每个粒子自己的位置就是 pbest
    k = fvals.argmin()
    gbest, gbest_f = pos[k].copy(), fvals[k]                    # p78：gbest
    n_eval = n_particles

    hist_gbest, hist_mean = [gbest_f], [fvals.mean()]
    snapshots = [pos.copy()] if keep_snapshots else None

    for t in range(n_iter):                                    # 步骤四
        vel = update_velocity(vel, pos, pbest, gbest, w, c1, c2, vmax, rng)   # 步骤三
        pos = update_position(pos, vel, bounds)
        fvals = func(pos)                                      # 步骤二
        n_eval += n_particles
        improved = fvals < pbest_f
        pbest[improved], pbest_f[improved] = pos[improved], fvals[improved]
        k = pbest_f.argmin()
        if pbest_f[k] < gbest_f:
            gbest, gbest_f = pbest[k].copy(), pbest_f[k]
        if keep_snapshots:
            snapshots.append(pos.copy())
        hist_gbest.append(gbest_f); hist_mean.append(fvals.mean())

    return {"best_x": gbest, "best_f": gbest_f, "hist_gbest": np.array(hist_gbest),
            "hist_mean": np.array(hist_mean), "snapshots": snapshots,
            "n_iter": n_iter, "n_eval": n_eval}


def plot_contour(ax, bounds, n=120):
    xs = np.linspace(bounds[0, 0], bounds[0, 1], n)
    ys = np.linspace(bounds[1, 0], bounds[1, 1], n)
    X, Y = np.meshgrid(xs, ys)
    Z = rastrigin(np.stack([X, Y], axis=-1))
    cs = ax.contourf(X, Y, Z, levels=30, cmap="viridis")
    return cs


def main():
    t0 = time.time()
    n_particles, n_iter, w, c1, c2, vmax = 30, 100, 0.8, 2.0, 2.0, 2.0
    print(f"── [p84] 粒子群四步（参数与 p84 动画一致：w={w}, c1={c1}, c2={c2}；粒子 {n_particles}，迭代 {n_iter}，vmax={vmax}）──")
    res = pso(rastrigin, BOUNDS, n_particles=n_particles, n_iter=n_iter, w=w, c1=c1, c2=c2, vmax=vmax,
              seed=SEED, keep_snapshots=True)
    print(f"目标函数调用次数: {res['n_eval']}（= 粒子数 × (迭代数+1)）")
    print(f"初始 gbest f = {res['hist_gbest'][0]:.4f}，初始平均 f = {res['hist_mean'][0]:.4f}")
    print(f"最终 gbest: x = [{res['best_x'][0]:.4f}, {res['best_x'][1]:.4f}], f = {res['best_f']:.6f}（理论最小值 0 在原点）")
    print(f"最终平均 f = {res['hist_mean'][-1]:.4f}")

    print("\n── [p78–83] 每 10 次迭代记录一次：gbest / 平均目标值 ──")
    print(f"{'迭代':>4} {'gbest':>10} {'平均f':>10}")
    for t in range(0, n_iter + 1, 10):
        print(f"{t:>4d} {res['hist_gbest'][t]:>10.4f} {res['hist_mean'][t]:>10.4f}")

    # ── 图 5：收敛曲线 ──
    fig, ax = plt.subplots(figsize=(8, 4.5))
    t = np.arange(n_iter + 1)
    ax.plot(t, res["hist_mean"], color="tab:orange", lw=1.2, label="粒子平均目标值")
    ax.plot(t, res["hist_gbest"], color="tab:blue", lw=2, label="gbest（全局最优，单调不增）")
    ax.set_yscale("log"); ax.set_xlabel("迭代次数（步骤二与步骤三循环次数）"); ax.set_ylabel("Rastrigin 目标函数值")
    ax.set_title(f"图 ch06-5 粒子群收敛曲线（w={w}, c1={c1}, c2={c2}）")
    ax.legend(); ax.grid(alpha=0.3)
    fig.savefig(IMG_DIR / "ch06_fig5_pso_convergence.png", dpi=120, bbox_inches="tight")
    plt.close(fig)

    # ── 图 6：粒子位置快照 + 轨迹 ──
    fig, axes = plt.subplots(1, 4, figsize=(17, 4.2))
    for ax, ti in zip(axes, [0, 5, 20, 100]):
        cs = plot_contour(ax, BOUNDS)
        snap = res["snapshots"][ti]
        ax.scatter(snap[:, 0], snap[:, 1], s=18, color="tab:orange", edgecolor="k", linewidth=0.4, zorder=4)
        ax.plot(0, 0, "kx", ms=9, mew=2, zorder=5)
        if ti == 100:
            # 最后一张加上 0→100 的粒子轨迹
            for i in range(n_particles):
                path = np.array([s[i] for s in res["snapshots"]])
                ax.plot(path[:, 0], path[:, 1], color="w", lw=0.5, alpha=0.7)
        ax.set_title(f"第 {ti} 次迭代：gbest {res['hist_gbest'][ti]:.3f}")
        ax.set_xlim(BOUNDS[0]); ax.set_ylim(BOUNDS[1]); ax.set_xlabel("x1")
        if ti == 0:
            ax.set_ylabel("x2")
    fig.colorbar(cs, ax=axes, label="f(x)", shrink=0.9)
    fig.suptitle("图 ch06-6 粒子群位置快照（橙点=粒子，×=理论全局最小，白线=各粒子轨迹）", y=1.03)
    fig.savefig(IMG_DIR / "ch06_fig6_pso_trajectory.png", dpi=120, bbox_inches="tight")
    plt.close(fig)

    OUTPUT_DIR.mkdir(exist_ok=True)
    with open(OUTPUT_DIR / "ch06_pso_history.csv", "w", encoding="utf-8") as fp:
        fp.write("iter,gbest,mean_f\n")
        for k in range(n_iter + 1):
            fp.write(f"{k},{res['hist_gbest'][k]:.6f},{res['hist_mean'][k]:.6f}\n")
    print("\n图片已保存:", IMG_DIR / "ch06_fig5_pso_convergence.png", "|", IMG_DIR / "ch06_fig6_pso_trajectory.png")
    print(f"每次迭代记录已保存: {OUTPUT_DIR / 'ch06_pso_history.csv'}（{n_iter + 1} 行）")
    print(f"耗时 {time.time() - t0:.2f}s")


if __name__ == "__main__":
    main()
