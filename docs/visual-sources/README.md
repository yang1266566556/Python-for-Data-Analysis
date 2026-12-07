# 首页图件与核验

- `docs/assets/lab-cover.svg` 与 `docs/assets/lab-workflow.svg` 为可编辑源图，分别对应课程索引与[分类](../../notebooks/imbalanced_classification/README.md)、[铁路](../../notebooks/railway_analysis/README.md)两条实验路径。
- 在仓库根目录执行 `python docs/visual-sources/build_class_profile.py`，仅需 Python 标准库。脚本对[固定批次 CSV](../../notebooks/imbalanced_classification/runs/20261020_221259_7f297c/results/class_distribution.csv)选取 `split=all`；十类合计 4,800 条，两端计数为 1,516 和 104。`q1_initialization.py` 与该批次清单均记录 24 个特征。连续生成的 SVG 字节相同。
- 首页热图直接使用项目现存的 3,300 × 3,000 PNG；对照[原图清单](../../reports/homework2_railway/figures/final_problem1_20261114/figure_manifest.json)复核文件摘要。未重采车次、未重跑两组完整实验。点开原图可读完整的 34 节点标签。
- 已有 `pda312`（Python 3.12.13）实跑 SciPy 范例：欧氏距离 573.0183243143276，余弦距离 0.0；同一环境无浏览器启动本地 Jupyter，`/tree` 返回 HTTP 200，未运行 Notebook 单元，随后关闭服务。此次未从零安装 Conda 或重建环境。

**渲染检查。** 用 Pandoc 的 GitHub-Flavored Markdown 读取器及本机 Edge 在 1040 和 375 CSS 像素下分别渲染浅色与深色版本。四张页面均无横向页面溢出，四幅图片均加载；对三份新 SVG 检查文字边界及字体回退，随后复看截图。首页 32 个链接/图片引用（含 5 个页内跳转）按大小写核对。新版本未发布到 GitHub，属于本地等效预览，不是线上页面验收。

[查看四种模式的真实截图摘录](render-proof.webp) · [返回首页](../../README.md)
