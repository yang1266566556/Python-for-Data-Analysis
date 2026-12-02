"""Build in workspace first; installation to the user's Jupyter folder is separate."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "notebooks/railway_stage1c.ipynb"


def md(text):
    return dict(cell_type="markdown", metadata={}, source=text.splitlines(keepends=True))


def code(text):
    compile(text, "stage1c_cell", "exec")
    return dict(cell_type="code", metadata={}, source=text.splitlines(keepends=True), execution_count=None, outputs=[])


cells = [
    md("""# 问题1：第一阶段C——旧批次收尾与完整城市对采集

使用 **Python for Data Analysis (pda312)**，依赖标准库、requests、pandas；不安装新依赖。
本Notebook从头顺序运行。核心代码7只处理已保存的11月10日批次；核心代码8开始独立的11月18日批次，两者不混合。

**前面完成了什么：** A批次249条；B续跑357条（22条复用＋335条新查询记录），2条未知时刻单列。没有完成34城市最短时间矩阵、降维或聚类。

**今天推进什么：** 复核旧批次并给未知时刻建立下界；随后对32个可在12306查询的代表城市执行992个有向查询，加3个辅助接入查询。澳门和台湾仍保留在34节点清单中。

完整采集995组至少约50分钟，网络慢时更久。每个请求间隔至少3秒，遇到访问限制或未识别异常即停。请只开一个采集任务。
可使用Jupyter停止按钮中断；完成请求会即时保存。正常中断后再次运行核心代码8即可续采。若停止原因是错误，回传错误，不要反复重试。

这一步输出直达查询覆盖和真实记录，不能将其直接当作最短行程矩阵。中转日期、站点覆盖、特殊地区和坐标仍需后续核验。
"""),
    code('''# 问题1—辅助代码2：确认内核与工作目录
import sys, json, importlib
from pathlib import Path
import pandas as pd
ROOT = Path(r"D:\\yangz\\大三上\\机器学习\\第二次作业\\railway_analysis")
assert Path(sys.executable).resolve() == Path(r"D:\\anaconda\\envs\\pda312\\python.exe").resolve()
sys.path.insert(0, str(ROOT / "scripts"))
import stage1_collect, stage1b_transfer, stage1c_review, stage1c_collect
for module in (stage1_collect, stage1b_transfer, stage1c_review, stage1c_collect):
    importlib.reload(module)
print("内核：", sys.executable)
print("旧批次日期：2026-11-10；本次全城市对日期：2026-11-18")
'''),
    md("""## 问题1—核心代码7：离线复核与未知时间下界

输入：保存的原始响应、父运行249条记录及B续跑357条记录；不联网。
功能：重建并对照CSV，校验哈希与196个配对，再检查未知记录能否改善已知最小候选。
依据：未知班次在11月14日上车，最早取当天00:00；已保存第一程最晚在11月10日19:48出发。即使第二程零耗时，总历时也至少4572分钟。
应截图：代码、换乘门槛结果、下界表和实际端点表。门槛为研究假设；结果只适用于已采集经西宁的两班不同列车，不能宣称全国铁路最短。
输出：`data/processed/user_offline_review_*/`下CSV及 `review_summary.json`。
"""),
    code('''# 问题1—核心代码7：保留缺失，并检查其是否影响已知候选值
review = stage1c_review.review(actor="user")
REVIEW_OUT = Path(review["output_dir"])
bounded = pd.read_csv(REVIEW_OUT / "bounded_transfer_scenarios.csv", encoding="utf-8-sig")
display(bounded[["threshold_min", "known_candidate_count", "known_subset_min_min",
                 "minimum_missing_lower_bound_min", "named_missing_rows_cannot_improve"]])
display(pd.read_csv(REVIEW_OUT / "missing_time_lower_bounds.csv", encoding="utf-8-sig")
        [["train_code", "query_date", "latest_first_departure", "lower_bound_min"]])
display(pd.read_csv(REVIEW_OUT / "access_endpoint_quality.csv", encoding="utf-8-sig"))
print("旧批次有效记录：", review["validated_records"], "；未知记录：", review["missing_records"])
print("边界：下界只排除了这2条晚发车记录改善候选值的可能，不证明全部线路或实际换乘可行。")
'''),
    md("""## 问题1—核心代码8：覆盖全部核心城市对，支持断点续采

输入：`config/stage1c_collection_v20261118.json`、34节点草案和版本化车站候选表。
计划：31个内地省级代表城市＋香港，共32×31=992个有向查询；另3组珠海、横琴接入查询。全部采用11月18日。
每次使用配置的入口站查询，保留官方返回的实际站点。一个入口站的查询不保证同城所有车站组合均已覆盖，后续会审核遗漏站点及中转。
完整采集至少约50分钟；每25组打印进度，每组保存原始响应、字段核验和独立检查点。
无需手动重复分批运行；若时间不足，可将MAX_QUERIES改为100，正常结束后再次执行该格续采。
应截图：代码、末尾进度及汇总；中间进度不用逐条截图。
输出：`data/raw/user_stage1c_*/`和`data/processed/user_stage1c_*/`。
"""),
    code('''# 问题1—核心代码8：新日期独立采集；自动跳过本任务已完成请求
MAX_QUERIES = 995  # 本次最多查询数；可改为100先跑一批
jobs = sorted((ROOT / "data/raw").glob("user_stage1c_*"))
resume_job = str(jobs[-1]) if jobs else None
collection = stage1c_collect.collect(actor="user", job_dir=resume_job, max_queries=MAX_QUERIES)
COLLECTION_OUT = Path(collection["output_dir"])
for key in ["query_date", "completed_queries", "remaining_queries", "train_records",
            "unavailable_timetable_records", "outside_candidate_record_count", "blocking_error"]:
    print(f"{key}: {collection[key]}")
print("输出目录：", COLLECTION_OUT)
print("matrix_ready:", collection["matrix_ready"], "（完整直达采集仍不等于最短行程矩阵）")
'''),
    md("""## 问题1—核心代码9：覆盖、缺失与实际站点检查

功能：显示查询状态分布、34×34直接服务诊断表状态和需审定的站点。
应截图：代码和三项输出。`no_direct_record_returned_not_unreachable`不是铁路不可达；`not_collected`不是零时间。
所有34节点保留，对角线为0，未取得值留空。该表不可直接交给MDS/t-SNE/UMAP。
输出文件已由核心代码8保存，不要手工修改原始结果。
"""),
    code('''# 问题1—核心代码9：检查采集覆盖，不把空返回填成不可达
quality = pd.read_csv(COLLECTION_OUT / "query_quality.csv", encoding="utf-8-sig")
direct = pd.read_csv(COLLECTION_OUT / "direct_screen_34x34_long.csv", encoding="utf-8-sig")
station_review = pd.read_csv(COLLECTION_OUT / "stations_to_review.csv", encoding="utf-8-sig")
assert len(direct) == 34 * 34
assert direct.loc[direct["from_node"] == direct["to_node"], "observed_direct_min_minutes"].eq(0).all()
display(quality["status"].value_counts(dropna=False).rename_axis("query_status").to_frame("count"))
display(direct["status"].value_counts(dropna=False).rename_axis("pair_status").to_frame("count"))
display(station_review[["query_id", "from_name", "to_name", "reason"]].drop_duplicates().head(15))
print("本表只描述直达查询；空值、未知时刻及特殊地区均保留明确状态。")
'''),
    md("""## 回传和下一阶段

保存Notebook，回传核心代码7—9及对应输出截图。共享目录中的原始响应和CSV可由助手直接核验，无需重复上传所有文件。
中途发生错误时只需回传实际错误及最后进度；不要删除blocked.json或改日期硬续跑。

后续根据完整覆盖表补齐城市站点、缺少的中转日期及辅助枢纽，获取城市坐标与特殊地区来源，完成时间矩阵与质量图表。矩阵审核通过后才进行降维。
原日期数据是先导实验，不能与11月18日的主采集混作同一时间矩阵。图表与最终报告继续遵守最初约定：你实际运行截图；材料齐全并明确确认后才制作DOCX。
"""),
]


if __name__ == "__main__":
    DEST.parent.mkdir(exist_ok=True)
    for i, c in enumerate(cells):
        c["id"] = f"railway-stage1c-{i:02d}"
    nb = dict(cells=cells, nbformat=4, nbformat_minor=5, metadata={
        "kernelspec": {"display_name": "Python for Data Analysis (pda312)", "name": "pda312", "language": "python"},
        "language_info": {"name": "python", "version": "3.12.13"}})
    with DEST.open("x", encoding="utf-8") as handle:
        json.dump(nb, handle, ensure_ascii=False, indent=2)
    print(DEST)
