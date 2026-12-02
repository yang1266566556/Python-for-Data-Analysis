# 常见坑与版本差异

处理 PDF 与整理笔记时反复遇到的问题，按"会不会浪费一小时"排序。

---

## 1. PDF 与工具链

| 现象 | 原因 | 处理 |
|---|---|---|
| `workbuddy-pdf: cannot read the input PDF` | 输入路径含中文/空格 | 先 `cp` 到纯 ASCII 临时路径再处理 |
| 渲染只出前 N 页（如 40/190） | PDF 对象流损坏 | `qpdf --decode-level=all --object-streams=disable in.pdf out.pdf` 后重渲染 |
| 文字层 `grep import` 命中 0 | 代码是截图 | 必须渲染成图后目视，不能据此判定"无代码" |
| 渲染页数与 `qpdf --show-npages` 不符 | 同上 | 以 `--show-npages` 为准，不足即重写重试 |
| 拼版缩略图看不清 | 190px 太窄 | 可疑页用 2×2、660px 放大复核 |

**不要写像素启发式检测器**去找代码页。实测"行距 / 墨迹密度 / 连续文本行"在已知含代码的章节上同样返回 0 命中——中文正文、数字矩阵、公式都会触发同样特征。

---

## 1.5 文字层问题（路线 A 专属）

| 现象 | 原因 | 处理 |
|---|---|---|
| 双栏论文左右栏串行 | 按坐标还原阅读顺序失败 | `pdftotext -layout` 保留版式；关键段落看图核对 |
| 每页都有页眉/页码 | 页眉页脚被当正文 | 统计高频短行后过滤（如出现率 >80% 的行） |
| 公式变成乱码或缺失 | 公式多为矢量图或特殊字体 | 该页渲染看图 |
| 表格错位、列合并 | 文字层不含表格结构 | 用 `--table-format csv`（workbuddy-pdf）或看图 |
| 整本 0 字 | 扫描件无文字层 | 转路线 B；51 MB/235 页这类体积基本可判定为扫描 |
| 中文缺字、方框 | 字体未嵌入 | 换后端重试；仍失败则看图转录 |
| 竖排/古籍 | 阅读顺序按列 | 逐页看图，不要用 `text` |

**判断扫描件的快速方法**：`probe` 输出"未取到文字"，且文件体积 / 页数 > 150 KB/页。

**引用要带页码**：`all.md` 里每页有 `## pN`，整理笔记时写 `（p37）`，便于回查。

---

## 2. scikit-learn 破坏性变更（1.4 → 1.9）

照抄老课件必然踩到，按报错类型排列：

| 参数/函数 | 旧写法 | 现状 | 改为 |
|---|---|---|---|
| `load_boston` | `datasets.load_boston()` | 1.2 移除 | `fetch_california_housing()` |
| `LogisticRegression(penalty=)` | `'none'` | 报 `InvalidParameterError`（仅 fit 时抛） | `None` |
| `LogisticRegression(penalty=)` | `None` | 1.8 起弃用、1.10 移除 | `C=np.inf` |
| `OneHotEncoder(sparse=)` | `sparse=False` | 1.4 移除 | `sparse_output=False` |
| `BaggingClassifier(base_estimator=)` | 旧名 | 1.4 移除 | `estimator=` |
| `AdaBoostClassifier(base_estimator=)` | 旧名 | 1.4 移除 | `estimator=` |
| `TSNE(n_iter=)` | `n_iter=10000` | 1.5 改名 | `max_iter=` |
| `MDS(dissimilarity=)` | `'precomputed'` | 1.9 弃用、1.10 移除 | `metric='precomputed'` |
| `AgglomerativeClustering(affinity=)` | `'euclidean'` | 1.4 改名 | `metric=` |
| `DecisionTree(criterion='friedman_mse')` | 旧值 | 1.9 弃用 | `'squared_error'`（两者等价） |
| `IterativeImputer` | 直接 import | 仍是 experimental | 先 `from sklearn.experimental import enable_iterative_imputer` |

其他版本敏感点：

- **pandas 3.0**：`df.append()` 移除；`groupby().mean()` 遇到字符串列需 `numeric_only=True`
- **numpy 2.x**：`np.float_` / `np.int0` 等别名删除；`np.random.uniform(low>high)` 直接报错
- **matplotlib**：`hist(..., width=)` 应为 `rwidth=`；中文字体缺下标字形（`x₁` 会变方框）

---

## 3. 课件里高频出现的"真错误"

转录时**保留原文**，在勘误表里指出。常见模式：

| 模式 | 例子 | 后果 |
|---|---|---|
| 对循环里的标量求均值 | `np.mean(accuracy)`（accuracy 是最后一次的标量） | 1000 次循环白跑 |
| 函数参数位置错 | `plt.hist(y_test, y_pred, bins=10)` | 第二参数是 `bins`，图全错 |
| 格式化字符串先 `str()` | `s=str("{:.2f}").format(v)` | 标注变成字面量 `{:.2f}` |
| 变量大小写不一致 | `Features_numpy` vs `features_numpy` | `NameError` |
| 注释与代码不符 | `# prediction on train data` 实际预测测试集 | 误导理解 |
| 复制粘贴残留 | 打印 "MSE of decision tree" 实际是 kNN | 结果对不上 |
| 最小化问题直接用适应度 | 轮盘赌 `p=f/Σf` 未做变换 | 选中差个体 |

---

## 4. 数据替代方案

| 课件数据 | 问题 | 替代 |
|---|---|---|
| 波士顿房价 506×13 | sklearn 1.2 移除 | California Housing 20640×8（**维度变了，`max_features=13` 要改 8**） |
| 新冠检测 / 医学案例 | 未提供 | `load_breast_cancer`（569×30） |
| 鸢尾花 / 手写数字 | 无 | `load_iris` / `load_digits` 直接可用 |
| `make_classification` 参数被截图截断 | weights 不完整 | 用等权 `[0.25]*4` 并注明 |

**替代后必须说明**：样本量、维度、目标单位都变了，指标不能与课件截图直接比。

---

## 5. 方法论陷阱（比代码错误更值得写进文档）

| 陷阱 | 表现 | 正确做法 |
|---|---|---|
| PCA 未标准化 | 第一主成分解释 99.9%，其实是被大量纲特征主导 | 先 `StandardScaler` |
| 元特征泄漏 | Stacking 用训练集自身预测训练元学习器，指标虚高 | 用 K 折产生袋外预测 |
| `fit_transform` 用在测试集 | 指标虚高 | 训练集 `fit_transform`、测试集只 `transform` |
| 只用 accuracy 评价不平衡数据 | 少数类全判错也显示 95% | 看混淆矩阵 / P-R / F1 |
| 结论照搬课件 | 同一参数在别的数据上结论相反 | 在自己数据上复现并如实写差异 |

---

## 6. 输出规范

- 图表中文：`plt.rcParams["font.sans-serif"]=["Microsoft YaHei","SimHei"]`，`axes.unicode_minus=False`
- 路径：`Path(__file__).resolve().parents[n]` 反推，禁止硬编码盘符
- 随机：固定 `random_state`/`seed`；刻意不固定的地方要在文中说明
- 图注：写清"看什么 / 怎么理解 / 结论"三段，不要只写"如图所示"
