"""Create an unexecuted continuation; never change the user's executed notebook."""
import copy
import json
from pathlib import Path

SOURCE = Path(r"D:\Python for Data Analysis\notebooks\railway_stage1b.ipynb")
TARGET = SOURCE.with_name("railway_stage1b_resume.ipynb")


if __name__ == "__main__":
    nb = copy.deepcopy(json.loads(SOURCE.read_text(encoding="utf-8")))
    for i, cell in enumerate(nb["cells"]):
        cell["id"] = f"railway-stage1b-resume-{i:02d}"
        if cell["cell_type"] == "code":
            cell["outputs"] = []
            cell["execution_count"] = None
    nb["cells"][0]["source"] = ["""# 问题1：第一阶段B续跑——保留未知时刻，完成未执行查询

使用 Python for Data Analysis (pda312)，从头依次运行；不安装新依赖。
复用原运行 user_stage1b_20261105_231816_900405 的 X11—X14 原始响应，不重新请求这4组列车数据。
仍会获取当前查询页面、站点字典及字段脚本，随后只新增广州南→珠海、珠海→横琴、横琴→珠海3组列车查询。
运行结果另存时间戳目录，原Notebook、原始响应和22条有效记录均保留。

已定位的两条记录：11月14日 Z8981、Y839，网站返回“列车运行图调整，暂停发售”以及24:00/24:00/99:59。
修复将该明确组合标为时刻未知，保存到 unavailable_timetables.csv，不将其换成真实时间。
若未知时刻仍存在，完整性标记仍为False，最短值仍为空；这是正确的数据边界，不是又一次程序失败。
"""]
    auxiliary = "".join(nb["cells"][1]["source"])
    auxiliary = auxiliary.replace("import stage1b_transfer", "import stage1_collect\nstage1_collect = importlib.reload(stage1_collect)\nimport stage1b_transfer")
    auxiliary = auxiliary.replace("本批复用已保存数据，新增7组查询；不直接生成完整矩阵。", "本批复用X11—X14，新增3组列车查询；未知时刻单独保存。")
    nb["cells"][1]["source"] = [auxiliary]
    nb["cells"][2]["source"] = ["""## 问题1—核心代码4（续跑版）：重解析缓存，补做3组查询

输入：原A运行与原B运行的真实响应，以及原研究协议。输出：新时间戳目录下的CSV、原始新响应与复用来源清单。
应截图：代码、查询状态表、未公布时刻表与汇总；表格较多可分截图。
未知时刻记录保留车次、日期、原始占位值和来源；错误记录仍会触发停止。不要为取得完整标记而修改原始数据。
"""]
    nb["cells"][3]["source"] = ["""# 问题1—核心代码4（续跑版）：复用4组响应，仅补3组列车查询
summary_b = stage1b_transfer.collect_stage1b(
    actor="user", resume_run="user_stage1b_20261105_231816_900405")
OUT_B = Path(summary_b["output_dir"])
quality_b = pd.read_csv(OUT_B / "new_query_quality.csv", encoding="utf-8-sig")
display(quality_b[["query_id", "date", "status", "valid_count", "unavailable_count"]])
missing_b = pd.read_csv(OUT_B / "unavailable_timetables.csv", encoding="utf-8-sig")
display(missing_b[["query_date", "train_code", "source_message", "raw_departure", "raw_duration"]])
print("本批有效记录：", summary_b["new_train_records"])
print("缓存复用/新列车请求：", summary_b["reused_train_queries"], summary_b["network_train_queries"])
print("中转日期请求均成功返回：", summary_b["all_required_transfer_requests_returned"])
print("中转记录时刻均已知：", summary_b["all_required_transfer_timetables_available"])
print("程序错误：", summary_b["fatal_error"])
print("输出目录：", OUT_B)
"""]
    nb["cells"][4]["source"] = ["""## 问题1—核心代码5：保留已知候选，禁止冒称最短

下方使用原来的同站配对和门槛对比代码。未知时刻行不参与计算，也不以0、均值或惩罚值补齐。
缺失尚未解决时，candidate_count只是已知记录形成的候选数，total_min等字段保持空值。
请保留这一真实输出，不必反复查询直到字段有数值。
"""]
    nb["cells"][6]["source"] = ["""## 问题1—核心代码6：保持完整性门槛

保留原代码，仅当日期和时刻覆盖均满足当前检查时才输出代表结果。
当前2条时刻未知，因此预期显示“不报告最短值”的提示。3组接入查询可继续完成，与此门槛独立。
"""]
    nb["cells"][-1]["source"] = ["""## 回传材料

保存本Notebook，回传续跑版核心代码4的查询质量、未知时刻表和汇总截图；核心代码5—6的实际输出也请保留。
CSV在共享目录，可直接由助手核验。若新查询报错，请原样回传，不删除缺失记录或手工改日期。
修复说明位于作业目录 docs/stage1b_placeholder_fix.md。
"""]
    for i, cell in enumerate(nb["cells"]):
        if cell["cell_type"] == "code":
            compile("".join(cell["source"]), f"resume_cell_{i}", "exec")
    with TARGET.open("x", encoding="utf-8") as handle:
        json.dump(nb, handle, ensure_ascii=False, indent=2)
    print(TARGET)
