---
name: pdf-to-notes
description: Converts any PDF into structured Markdown notes — extracts text from text-based PDFs, reads image/scan-only PDFs page by page, and transcribes code from screenshots into runnable scripts with figures. Use when asked to 提取 PDF 文字、把 PDF/讲义/论文/教材转成 Markdown 笔记、整理课件代码、逐页核对 PDF 内容、或从 PDF 生成学习文档与索引. Works in any agent that can run shell commands (Codex, Claude Code, Cursor, WorkBuddy).
agent_created: true
---

# PDF → 笔记

把任意 PDF 转成结构化、可核对、可维护的 Markdown 笔记。三类内容各有路线：**文字、图、代码截图**。

## 第一步：先判断类型，别急着渲染

```bash
python scripts/pdf_tools.py probe "文件.pdf"
```

输出示例：

```
页数 135｜有文字页 135｜空页 0｜平均 145 字/页｜后端 workbuddy-pdf
判定：混合 —— 先 text 抽文字，空页/关键页再 render 看图
```

| 判定 | 含义 | 走哪条路 |
|---|---|---|
| 文字型（≥200 字/页） | 论文、报告、电子书 | A：`text` 抽取，不渲染 |
| 混合（50–200 字/页） | 幻灯片、图文混排 | C：text 打底 + 关键页看图 |
| 图片/扫描型（<50 字/页） | 扫描书、影印件 | B：渲染 + 逐页看图（或 OCR） |

**先 probe 再动手**，能省掉一半的渲染开销。扫描件（如 51 MB/235 页且无文字层）不要指望 `text`，直接走 B。

## 路线 A：文字型

```bash
python scripts/pdf_tools.py text "文件.pdf" ./text
```

产出 `page-0001.txt…` 与 `all.md`（每页 `## pN` + 代码块包裹，保留页码便于引用）。

**不要整本读进上下文。** 按这个顺序做：

```bash
grep -n "^## p" text/all.md | head -40          # 先看页数与结构
grep -n "关键词" text/all.md                     # 定位主题
sed -n '120,180p' text/all.md                    # 只读需要的页
```

整理要点时保留页码（`p37`），后面写笔记要标出处。

**文字层常见问题**（详见 `references/pitfalls.md`）：

| 现象 | 原因 | 处理 |
|---|---|---|
| 双栏论文文字串行 | 阅读顺序按坐标还原 | 关键段落看图核对，或用 `pdftotext -layout` |
| 页眉页脚/页码混进正文 | 每页重复 | 按出现频次过滤掉 |
| 公式、表格缺失或错位 | 文字层不含结构 | 这几页渲染看图 |
| 扫描页空文本 | 无文字层 | 转路线 B |

## 路线 B：图片/扫描型

```bash
python scripts/pdf_tools.py render "文件.pdf" ./pages          # 后端自动降级
python scripts/pdf_tools.py sheet  ./pages s1.png --from 1 --to 48
python scripts/pdf_tools.py zoom   ./pages z1.png --pages 12,13,40,41
```

- `sheet`：48 页/张联系表，**先整体扫一遍**，标出有内容的页
- `zoom`：4 页/张放大，用于逐字转录

扫描件可先 OCR 再走路线 A；无 OCR 工具时直接看图，但要在交付时说明"由图片转录，可能有识别误差"。

## 路线 C：混合（最常见）

1. `text` 抽全量文字 → 拿到骨架（标题、正文、公式说明）
2. `sheet` 扫一遍 → 找出**文字层缺失的页**和**含图/代码的页**
3. 只对这几页 `zoom` 看图补充

幻灯片、图文混排的报告都走这条。

## 代码截图：专门的规则

代码几乎总是截图，文字层拿不到。三条铁律：

1. **文字层 grep 命中 0 ≠ 没有代码**，必须看图才能判定。
2. **先拼版后放大**，逐页看图是最贵的做法。
3. **转录落文件，不进上下文**，上下文只留"页码 → 内容"索引。

看图只问一句：**这页有没有等宽英文代码（`import`/`def`/`In [n]:`）**。数字矩阵、公式、伪代码都不算。

**不要写像素检测器**判断代码页——实测行距、墨迹密度在已知含代码的章节上同样返回 0，不可靠。

转录规则：

- 逐字，**不修正**：拼写错误、注释与代码不符、变量大小写不一致，全部保留
- 每块标注 `（p196–197）`；看不清写 `<?>`，不猜
- 记录截图里的输出（含 `In [n]:`），它是校验适配版的基准

适配成可运行脚本：

- 命名 `ch<章>_<内容>.py`，文件头写页码、对应小节、与原文的差异
- 路径 `Path(__file__).resolve().parents[n]`，禁止硬编码盘符
- 中文图：`font.sans-serif=["Microsoft YaHei","SimHei"]` + `axes.unicode_minus=False`
- 固定随机种子；刻意不固定的要说明
- **逐个运行，记录真实输出**；跑不通改脚本，不改文档里的期望值

版本坑见 `references/pitfalls.md`（sklearn 1.4–1.9 破坏性变更、高频错误模式、方法论陷阱）。

## 写文档

```
docs/
├── README.md                 ← 入口：目录职责、阅读顺序、索引表、维护约定
├── <主题>笔记.md
├── code/                     ← 可运行脚本
├── assets/figures/           ← 图（脚本生成）
└── tools/check_docs.py       ← 链接与锚点检查
```

**按内容定结构**，不要套模板：

- 教材/课件 → 按章节，每章固定七段：目标 → 原文（带页码）→ 讲解 → 可运行版 → 扩展 → 结果解读（看什么/怎么理解/结论）→ 常见问题
- 论文 → 按论证链：问题 → 方法 → 实验 → 结论 → 局限
- 报告 → 按结论优先：核心发现 → 支撑证据 → 数据来源

必备索引：**内容清单**（页码 → 主题）、**勘误表**（原文有误时）、**图表索引**。

## Token 预算

| 环节 | 做法 | 省在哪 |
|---|---|---|
| 判断类型 | 先 `probe` | 避免对文字型 PDF 做全量渲染 |
| 定位 | 48 页/张联系表 | 一张图替代 48 次读页 |
| 确认 | 4 页/张放大 | 只对候选页花额度 |
| 读文字 | `grep -n` 定位后按行号读 | 不整本读入 |
| 转录 | 写文件不贴对话 | 上下文只留索引 |
| 跑脚本 | `... 2>&1 \| tail -20` | 不打印全量输出 |

单章（约 150 页）常规开销：4–6 张联系表 + 8–12 张放大图。超过说明在用联系表当转录工具，应改用 `zoom`。

## 移植到其他 Agent

脚本只用 Pillow + 可降级的后端，**不依赖平台专有工具**：

| 环境 | 准备 | 调用 |
|---|---|---|
| Codex / 通用 | `pip install pillow pymupdf` | `AGENTS.md` 写：处理 PDF 先读 `skills/pdf-to-notes/SKILL.md` |
| Claude Code | 放到 `.claude/skills/pdf-to-notes/` | 按 description 自动触发 |
| Cursor | 同上，或把 SKILL.md 当规则文件 | 手动 `@SKILL.md` |
| WorkBuddy | 放到 `~/.workbuddy-ai/skills/` | 按 description 自动触发 |

后端降级顺序：PyMuPDF（首选，纯 Python）→ poppler（`pdftotext`/`pdftoppm`）→ `workbuddy-pdf`。
没有 PyMuPDF 时：`pip install pymupdf -i https://pypi.org/simple`（部分镜像缺包）。

## 交付时必须说清

- 哪些页**逐页核对**、哪些只是**抽样**
- 文字是**抽取**的还是**看图转录**的（后者可能有识别误差）
- 哪些结论与原文相反，为什么
- 没跑通的部分：给替代方案，不编造结果

## 参考

- `references/pitfalls.md`：PDF 处理坑、文字层问题、版本变更、高频错误模式
- `scripts/pdf_tools.py`：probe / text / render / sheet / zoom
- `scripts/check_docs.py`：Markdown 链接与锚点检查
