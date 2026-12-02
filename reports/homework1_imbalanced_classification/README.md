# 第一次作业：有监督不平衡分类问题求解

## 1. 交付物

| 文件 | 说明 |
|---|---|
| `刘阳_有监督不平衡分类作业报告_审阅版.docx` | 报告成品，68 页；37 张原始截图、14 幅分析图、19 张原生表格、42 个公式、18 节 |
| `刘阳2024901637有监督不平衡分类作业报告.pdf` | 由上述 DOCX 导出的提交版 PDF |
| `作业要求_20261007_有监督不平衡分类问题求解.docx` | 题目原始要求 |
| `作业封面.docx` | 课程封面模板（报告封面即由此改写，A4 化后保留原图与原字号） |

报告结构为「封面 + 目录 + 问题 1—9 分节」，各题含原始代码/运行截图、实际结果表与图表、AI 辅助记录。

## 2. `build/` 构建流水线

按执行顺序：

| 文件 | 作用 |
|---|---|
| `build_report.py` | 主构建脚本。读 `notebooks/imbalanced_classification/` 下的固定实验批次，以 `封面原始副本.docx` 为基底生成报告，输出 `../刘阳_有监督不平衡分类作业报告_审阅版.docx`，并刷新 `build_manifest.json` |
| `render_word.ps1` | 调 Word COM 刷新目录与页码，导出 `报告排版检查.pdf`（内部 QA 用，非交付 PDF） |
| `qa_pages.py` | 将 QA PDF 逐页渲染为 `pages/` 的 PNG 与联系表，并抽取 `page_text.json` |
| `final_audit.py` | 结构核验：页数、空白页、题目标题与目录页码一致性、图片与表格计数 |
| `unify_pages.py` | 历史版式统一（宽图转横向页）的中间步骤 |
| `qa_reflow.py` / `qa_unified.py` / `reflow_report.py` | 历史版式修订的渲染与复核脚本，对应 `重排检查.pdf`、`统一页面排版检查.pdf` |
| `render_reflow.ps1` / `render_unified.ps1` / `audit_reflow.ps1` | 上述历史版式的 Word 导出与表格分页核验 |
| `封面原始副本.docx`、`封面原始预览.pdf`、`封面文本.txt`、`cover-1.png`、`cover-2.png` | 封面素材与原始页面图 |
| `build_manifest.json` | 构建清单：原模板 SHA256、37 张截图与 14 幅图的来源与哈希、19 张表的结构 |
| `page_text.json`、`reflow_page_text.json`、`unified_page_text.json` | 三个版式阶段的逐页文本抽取结果 |
| `最终核验记录.json`、`重排最终核验.json`、`统一页面核验记录.json`、`重排表格分页核验.json` | 各阶段的核验结论 |
| `artifact.md` | 版式与素材约定：纸张、字体、行距、截图与图表编号规则、AI 记录要求 |

### 复现步骤

```powershell
conda activate pda312
cd "D:\Python for Data Analysis\reports\homework1_imbalanced_classification\build"
python build_report.py      # 生成 DOCX（会覆盖上一版并重写 build_manifest.json）
.\render_word.ps1           # 需本机 Word；刷新目录页码并导出 QA PDF
python qa_pages.py          # 逐页渲染与文本抽取
python final_audit.py       # 结构核验
```

## 3. 迁移时做的改动

脚本原本写死了旧机器上的绝对路径，迁入后按仓库内相对位置推导：

- `build_report.py`：`W` 取脚本所在目录，`REPO` 由 `parents[2]` 推导，输出改为 `../刘阳_有监督不平衡分类作业报告_审阅版.docx`
- `qa_pages.py` / `qa_reflow.py` / `qa_unified.py`：输出目录与 QA PDF 均改为脚本所在目录
- `render_word.ps1` / `render_reflow.ps1` / `render_unified.ps1` / `audit_reflow.ps1`：改用 `$PSScriptRoot` 相对定位

## 4. 已知限制

1. **原模板缺失**。`build_report.py` 原本要读上一级的 `作业报告模板.doc`（与 `报告制作/` 同级），该文件未随迁移保留。脚本已改为：模板存在时算 SHA256，缺失时沿用 `build_manifest.json` 中记录的 `5250ef74…`，并把 `source_template_unchanged` 记为 `not_checked_template_absent`。封面由 `封面原始副本.docx` 提供，不影响成品复现。
2. **页面渲染图未迁入**。原 `报告制作/` 下 `pages/`(23M)、`reflow_pages/`(17M)、`unified_pages/`(18M)、`review_pairs/`(13M)、`renderer_probe/` 及 3 份排版检查 PDF 共约 92M 未迁入，需要时按上面的复现步骤重新生成。
3. **核验记录的 SHA256 对应更早一版**。`最终核验记录.json` 记录的 `f0693516…` 是 20:13 之前的一版；交付的 DOCX 于 20:13 在 Word 中另存过，字节变化但内容未改（当前 `bc3c687a…`）。迁移副本与源文件逐字节一致。
4. **历史版式脚本仅作留档**。`render_reflow.ps1`、`render_unified.ps1`、`audit_reflow.ps1` 依赖当时的中间稿 `排版调整工作稿.docx`、`unified_pages.tmp.docx`，这两个文件未迁移，脚本无法直接重跑。
5. `build_report.py` 末尾有 `assert len(screenshots)==37`、`assert len(figures)==14`，截图或图表增减时需同步改断言。

## 5. 数据来源

全部实验数据在 [`notebooks/imbalanced_classification/`](../../notebooks/imbalanced_classification/README.md)，报告引用的是固定批次（如 `runs/20261020_221259_7f297c`），重跑实验会生成新批次，不应替换。
