---
name: courseware-code-notes
description: Extracts code from slide-based course PDFs (Jupyter screenshots, lecture decks) and produces a verified Markdown study note with runnable adapted scripts, figures, a code-page index and an errata table. Use when asked to 提取课件代码、整理课件学习笔记、把 PDF 讲义转成 Markdown、逐页核对课件是否含代码、或为课件代码补可运行示例与可视化. Works in any agent that can run shell commands (Codex, Claude Code, Cursor, WorkBuddy).
agent_created: true
---

# 课件代码 → 学习文档

把"以截图形式嵌着代码"的课程 PDF，转成可运行、可核对、可维护的 Markdown 笔记。

## 三条铁律

1. **代码不在文字层。** 文字层 grep 命中 0，不代表没有代码，只代表代码是图片。判定"无代码"必须逐页看图。
2. **先拼版，再放大。** 48 页/张联系表定位，可疑页才 2×2 放大。逐页看图是最贵的做法，不要一上来就用。
3. **转录落文件，不进上下文。** 代码块写进临时 Markdown，上下文只保留"页码 → 内容"的索引。

## 流程

### 1. 盘点

```bash
ls <课件目录>                                   # 文件名、页数
python -c "import sys,sklearn,pandas,numpy;print(sys.version,sklearn.__version__,pandas.__version__,numpy.__version__)"
```

同时看代码项目：目录结构、`environment.yml`/`requirements.txt`、已有 Notebook 与数据。

### 2. 定位代码页

```bash
S=scripts/pdf_slides.py
python $S render "第7章.pdf" ./pages                    # 后端自动选择
python $S sheet  ./pages s1.png --from 191 --to 238     # 48 页/张
python $S zoom   ./pages z1.png --pages 196,226,243,229 # 4 页/张，可转录
```

看图时只问一个问题：**这页有没有等宽英文代码（`import`/`def`/`In [n]:`）**。数字矩阵、公式、伪代码都不算。

**不要写像素检测器**判断代码页——实测行距、墨迹密度在已知含代码的章节上同样返回 0，不可靠。

产出：`index.md`，格式 `页码 | 有代码? | 主题`。

### 3. 转录

写进 `transcript.md`，规则：

- 逐字，**不修正**：拼写错误、注释与代码不符、变量大小写不一致，全部保留。
- 每块标注 `（p196–197）`；看不清写 `<?>`，不猜。
- 记录截图里的输出（含 `In [n]:`），它是校验适配版的基准。

### 4. 适配与验证

新建 `docs/code/ch<章>_<内容>.py`，文件头写：页码、对应笔记小节、与原文的差异清单。

- 路径：`Path(__file__).resolve().parents[n]`，禁止硬编码盘符
- 产物：`docs/assets/figures/`、`docs/output/`
- 中文图：`plt.rcParams["font.sans-serif"]=["Microsoft YaHei","SimHei"]` + `axes.unicode_minus=False`
- 随机过程固定种子；刻意不固定的要在文中说明
- **逐个运行，记录真实输出**；跑不通改脚本，不改文档里的期望值

版本坑见 `references/pitfalls.md`（sklearn 1.4–1.9 破坏性变更 11 条、高频错误模式、方法论陷阱）。

### 5. 写文档

```
docs/
├── README.md                 ← 入口：目录职责、阅读顺序、章节对照表、维护约定
├── <主题>学习笔记.md
├── code/                     ← ch<章>_<内容>.py
├── assets/figures/           ← ch<章>_fig<序>_<内容>.png
├── output/
└── tools/check_docs.py
```

每章固定七段：学习目标 → 原始代码（带页码）→ 代码讲解 → 项目适配版（含实测输出）→ 扩展示例 → 结果解读（看什么/怎么理解/结论）→ 常见问题。

三张索引表必须有：**课件清单**（含"是否含代码"的判定依据）、**代码页定位表**、**勘误表**（会报错/结果错/命名问题三级）。

### 6. 校验

```bash
python docs/tools/check_docs.py --verbose
python docs/tools/check_docs.py --path README.md
```

退出码 0 才算通过。再核对：新脚本能跑、图都在、正文里的计数（脚本数/图数）与实际一致。

## Token 预算

| 环节 | 做法 | 省在哪 |
|---|---|---|
| 定位 | 48 页/张联系表 | 一张图替代 48 次读页 |
| 确认 | 4 页/张放大 | 只对候选页花额度 |
| 转录 | 写文件，不贴进对话 | 上下文只留索引 |
| 读代码 | 先 `grep -n` 定位，再按行号读片段 | 不整文件读入 |
| 跑脚本 | `... 2>&1 \| tail -20` | 不打印全量输出 |
| 复用 | 渲染/拼版/查链接交给脚本 | 不重复生成代码 |

单章（约 150 页）的常规开销：4–6 张联系表 + 8–12 张放大图。超过这个量，说明在用联系表当转录工具，应改用 zoom。

## 移植到其他 Agent

脚本只用 Pillow + 三选一渲染后端，**不依赖平台专有工具**：

| 环境 | 准备 | 调用方式 |
|---|---|---|
| Codex / 通用 | `pip install pillow pymupdf` | 在 `AGENTS.md` 写：`处理课件 PDF 时先读 skills/courseware-code-notes/SKILL.md` |
| Claude Code | 放到 `.claude/skills/courseware-code-notes/` | 按 description 自动触发 |
| Cursor / 其他 | 同上，或把 SKILL.md 作为规则文件引用 | 手动 `@SKILL.md` |
| WorkBuddy | 放到 `~/.workbuddy-ai/skills/` | 按 description 自动触发 |

渲染后端降级顺序：PyMuPDF（首选，纯 Python）→ poppler `pdftoppm` → `workbuddy-pdf`。
没有 PyMuPDF 时：`pip install pymupdf -i https://pypi.org/simple`（部分镜像缺包）。

## 交付时必须说清

- 哪些页**逐页核对**、哪些只是**抽样**
- 哪些结论与课件原文相反，为什么（数据不同 / 版本不同 / 原文有误）
- 因环境限制没跑通的部分：给替代方案，不编造结果

## 参考

- `references/pitfalls.md`：版本变更、PDF 处理坑、高频错误模式、数据替代
- `scripts/pdf_slides.py`：render / sheet / zoom
- `scripts/check_docs.py`：Markdown 链接与锚点检查
