"""Author the report from verified files. Does not fit any course models."""
from pathlib import Path
from copy import deepcopy
import csv, json, hashlib, re, zipfile
import statistics
from datetime import datetime
from docx import Document
from docx.shared import Cm, Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION_START, WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image

BUILD = Path(__file__).resolve().parent          # reports/homework2_railway/build
REPORT = BUILD.parent                            # reports/homework2_railway
REPO = REPORT.parents[1]                         # 仓库根
P = REPO / 'notebooks/railway_analysis'
OUT = REPORT
OUT.mkdir(exist_ok=True)
REF = REPO / 'reports/homework1_imbalanced_classification/作业封面.docx'
FINAL = OUT / '第二次作业_铁路网络降维与聚类分析_刘阳_20261114.docx'
DATA = P/'data/processed/user_stage1n_special_20261114_140146_715895'
BASE = P/'data/analysis/user_stage2_baseline_20261114_145338_648190'
EXP = P/'data/analysis/user_stage2_experiments_20261114_151354_734440'
GEO = P/'data/analysis/user_stage2_geographic_analysis_20261114_165132_458783'
GREF = P/'data/analysis/user_stage2_geographic_reference_20261114_165102_851358'
CLU = P/'data/analysis/user_stage3_clustering_20261114_171710_794272'

def rows(f):
    with f.open(encoding='utf-8-sig',newline='') as stream: return list(csv.DictReader(stream))
def digest(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def fmt(x,places=4):
    try: return f'{float(x):.{places}f}'
    except (ValueError,TypeError): return '—'

doc=Document(REF)
for name in ['Title','Heading 1','Heading 2','Heading 3','Normal','Caption']:
    if name not in doc.styles:doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
assert digest(REF)=='9cbc9850a16f804c08dce1e3f616aa5e0cfd68a70c82a886236fd2247c197853'
source_media={}
with zipfile.ZipFile(REF) as z:
    source_media={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.startswith('word/media/') and not n.endswith('/')}

def font(run,size=11,bold=False,east='宋体'):
    run.font.name='Times New Roman';run.font.size=Pt(size);run.font.bold=bold;run.font.color.rgb=RGBColor(0,0,0)
    rf=run._element.get_or_add_rPr().find(qn('w:rFonts'))
    if rf is None:rf=OxmlElement('w:rFonts');run._element.get_or_add_rPr().append(rf)
    rf.set(qn('w:eastAsia'),east)
def text_replace(par,text):
    if par.runs:
        par.runs[0].text=text
        for r in par.runs[1:]:r.text=''
    else:par.add_run(text)

# Preserve source cover elements and school image; repair its overflowing rhythm.
for par in doc.paragraphs:
    t=par.text.strip()
    if t=='第一次作业':text_replace(par,'第二次作业');par.paragraph_format.first_line_indent=Pt(0)
    if t=='有监督不平衡分类问题求解':
        text_replace(par,'中国省级行政区核心城市铁路网络\n降维可视化与聚类分析')
        par.style=doc.styles['Title'];par.paragraph_format.first_line_indent=Pt(0)
        par.paragraph_format.line_spacing=Pt(27)
        for r in par.runs:font(r,18,True,'宋体')
    elif '2026年10月21日' in t:
        text_replace(par,'2026年11月14日');par.paragraph_format.first_line_indent=Pt(0)
        for r in par.runs:font(r,14,True)
    elif t in ['《人工智能','与机器学习》']:
        par.paragraph_format.line_spacing=Pt(47)
    elif any(s in t for s in ['实验课名','专业名','班','学号','学生姓','教师姓']) and len(t)>4:
        par.paragraph_format.line_spacing=Pt(29)
    elif par._p.xpath('.//w:drawing'):par.paragraph_format.line_spacing=Pt(45)
    elif not t and par._p.find(qn('w:pPr')) is not None:
        # Keep the source blank slots, but not their old oversized line rhythm.
        par.paragraph_format.line_spacing=Pt(6)
        par.paragraph_format.space_before=Pt(0);par.paragraph_format.space_after=Pt(0)
for style in ['Title','Heading 1','Heading 2','Heading 3','Normal','Caption']:
    st=doc.styles[style];st.font.color.rgb=RGBColor(0,0,0)
    st.font.name='Times New Roman'
    st.element.get_or_add_rPr().append(OxmlElement('w:rFonts')) if st.element.get_or_add_rPr().find(qn('w:rFonts')) is None else None
    st.element.get_or_add_rPr().find(qn('w:rFonts')).set(qn('w:eastAsia'),'黑体' if 'Heading' in style else '宋体')
    for color in st.element.xpath('./w:rPr/w:color'):
        for k in ['themeColor','themeTint','themeShade']:color.attrib.pop(qn('w:'+k),None)
doc.styles['Normal'].font.size=Pt(11)
doc.styles['Normal'].paragraph_format.line_spacing=1.3
doc.styles['Normal'].paragraph_format.space_after=Pt(5)
doc.styles['Normal'].paragraph_format.first_line_indent=Pt(22)
for st,sz in [('Heading 1',16),('Heading 2',13),('Heading 3',11.5)]:
    doc.styles[st].font.size=Pt(sz);doc.styles[st].font.bold=True
    pf=doc.styles[st].paragraph_format;pf.first_line_indent=Pt(0);pf.space_before=Pt(10);pf.space_after=Pt(7);pf.keep_with_next=True

# Source's second section starts the new report body; remove only its trailing blank slot.
for par in list(doc.paragraphs)[::-1]:
    if par.text.strip() or par._p.xpath('.//w:sectPr'):break
    if not par._p.xpath('.//w:drawing'):par._p.getparent().remove(par._p)
sec=doc.sections[-1]
sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.top_margin=Cm(2.1);sec.bottom_margin=Cm(2.1);sec.left_margin=Cm(2.3);sec.right_margin=Cm(2.3)
sec.header_distance=Cm(0.8);sec.footer_distance=Cm(0.8)
sec.header.is_linked_to_previous=False;sec.footer.is_linked_to_previous=False
sec.different_first_page_header_footer=False
for par in sec.header.paragraphs:
    par.text='人工智能与机器学习  第二次作业';par.alignment=WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.first_line_indent=Pt(0)
    for r in par.runs:font(r,9)
foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.CENTER;foot.paragraph_format.first_line_indent=Pt(0)
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');foot._p.append(field)
pg=sec._sectPr.find(qn('w:pgNumType'))
if pg is None:pg=OxmlElement('w:pgNumType');sec._sectPr.append(pg)
pg.set(qn('w:start'),'1')
doc.settings.element.append(OxmlElement('w:updateFields'));doc.settings.element[-1].set(qn('w:val'),'true')

fig_n=0;table_n=0;evidence_n=0;asset_records=[];page_titles=[]
def page(title,level=2):
    if page_titles:doc.add_page_break()
    page_titles.append(title);doc.add_heading(title,level=level)
def para(text,small=False):
    par=doc.add_paragraph(text)
    if small:
        par.paragraph_format.first_line_indent=Pt(0)
        for r in par.runs:font(r,9)
    return par
def h(text):doc.add_heading(text,level=3)
def equation(text):
    par=doc.add_paragraph();par.alignment=WD_ALIGN_PARAGRAPH.CENTER;par.paragraph_format.first_line_indent=Pt(0)
    m=OxmlElement('m:oMath')
    def mr(txt):
        run=OxmlElement('m:r');t=OxmlElement('m:t');t.text=txt;run.append(t);return run
    def frac(num,den):
        f=OxmlElement('m:f');n=OxmlElement('m:num');n.append(mr(num));d=OxmlElement('m:den');d.append(mr(den));f.extend([n,d]);return f
    if text.startswith('c ='):
        m.append(mr('c = '));m.append(frac('Σdδ','Σδ²'));m.append(mr('； S = '))
        rad=OxmlElement('m:rad');pr=OxmlElement('m:radPr');hide=OxmlElement('m:degHide');hide.set(qn('m:val'),'1');pr.append(hide);rad.append(pr);rad.append(OxmlElement('m:deg'));ee=OxmlElement('m:e');ee.append(frac('Σ(d − cδ)²','Σd²'));rad.append(ee);m.append(rad)
    else:
        for src,dst in [('ᵢⱼ','(i,j)'),('ⱼᵢ','(j,i)'),('ᵢᵢ','(i,i)')]:text=text.replace(src,dst)
        m.append(mr(text))
    par._p.append(m)
    return par
def table(headers,values,widths=None,caption=None,size=9):
    global table_n
    if caption:
        table_n+=1;c=para(f'表{table_n}  {caption}',True);c.paragraph_format.keep_with_next=True
    tb=doc.add_table(rows=1, cols=len(headers));tb.alignment=WD_TABLE_ALIGNMENT.CENTER;tb.autofit=False
    if widths:
        for col,w in zip(tb.columns,widths):col.width=Cm(w)
    for cell,txt in zip(tb.rows[0].cells,headers):cell.text=str(txt)
    trPr=tb.rows[0]._tr.get_or_add_trPr();rep=OxmlElement('w:tblHeader');rep.set(qn('w:val'),'true');trPr.append(rep)
    for row in values:
        cells=tb.add_row().cells
        for cell,txt in zip(cells,row):cell.text=str(txt)
    for i,row in enumerate(tb.rows):
        pr=row._tr.get_or_add_trPr();cant=OxmlElement('w:cantSplit');pr.append(cant)
        for j,cell in enumerate(row.cells):
            if widths:cell.width=Cm(widths[j])
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcp=cell._tc.get_or_add_tcPr();borders=OxmlElement('w:tcBorders')
            for edge in ['top','left','bottom','right']:
                b=OxmlElement('w:'+edge);b.set(qn('w:val'),'single');b.set(qn('w:sz'),'4');b.set(qn('w:color'),'D9D9D9');borders.append(b)
            tcp.append(borders);marg=OxmlElement('w:tcMar')
            for side in ['top','bottom','left','right']:
                e=OxmlElement('w:'+side);e.set(qn('w:w'),'75');e.set(qn('w:type'),'dxa');marg.append(e)
            tcp.append(marg)
            if i==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E7EEF5');tcp.append(shade)
            for pp in cell.paragraphs:
                pp.paragraph_format.first_line_indent=Pt(0);pp.paragraph_format.space_after=Pt(2);pp.paragraph_format.space_before=Pt(2);pp.paragraph_format.line_spacing=1.12
                pp.alignment=WD_ALIGN_PARAGRAPH.CENTER if len(str(pp.text))<17 else WD_ALIGN_PARAGRAPH.LEFT
                for rr in pp.runs:font(rr,size,i==0)
    doc.add_paragraph().paragraph_format.space_after=Pt(0)
    return tb
def picture(path,caption,maxheight=5.7,evidence=False):
    global fig_n,evidence_n
    f=P/path
    with Image.open(f) as im:w,h=im.size
    section=doc.sections[-1];available=(section.page_width-section.left_margin-section.right_margin)/914400
    width=min(available,maxheight*w/h);height=width*h/w
    pp=doc.add_paragraph();pp.paragraph_format.first_line_indent=Pt(0);pp.paragraph_format.space_after=Pt(3);pp.paragraph_format.keep_with_next=True;pp.alignment=WD_ALIGN_PARAGRAPH.CENTER
    pp.add_run().add_picture(str(f),width=Inches(width),height=Inches(height))
    if evidence:evidence_n+=1;label=f'证据图{evidence_n}'
    else:fig_n+=1;label=f'图{fig_n}'
    cc=para(f'{label}  {caption}',True);cc.alignment=WD_ALIGN_PARAGRAPH.CENTER
    asset_records.append({'label':label,'path':str(f.relative_to(P)).replace('\\','/'),'sha256':digest(f),'display_width_inches':width})

metrics=rows(EXP/'experiment_metrics.csv');basem=rows(BASE/'baseline_metrics.csv')
clum=rows(CLU/'cluster_metrics.csv');nodes=rows(GREF/'nodes_34_geographic_reference.csv')
for node in nodes:
    if node['node_id']=='N33':node['candidate_stations']='珠海站为内地网关；关闸澳门侧为运营端点'
    elif node['node_id']=='N34':node['candidate_stations']='无通大陆铁路接入；台湾本地铁路不纳入大陆网络'

page('研究概述',1)
para('本研究以全国34个省级行政区的代表城市为节点，用带日期的旅客列车时刻构建候选最短通达时间，再比较MDS、t-SNE、UMAP的二维表示及三种聚类机制。研究重点是交通时间结构及其分析边界，而非按二维图直接划定城市群。')
para('结果表明，除按任务设定为铁路结构不可达的台北外，33节点的1056个有向关系均得到模型内有限旅时；完整34节点方案通过显式惩罚进入算法。MDS较好保持全局旅时关系，但台北惩罚会显著改善全图的表面拟合分数。t-SNE与UMAP存在局部邻域和全局距离的取舍，二维上分离的簇不一定保留原铁路结构。三种聚类均完成参数对照，单一轮廓分数不足以确定最终赢家。')
table(['项目','最终范围'],[
 ['节点与时刻','34个代表城市；首程发车日2026年11月18日；时区UTC+08:00'],
 ['数据与矩阵','28323条来源或明确推导的区间记录；9组34节点算法矩阵'],
 ['降维实验','6次基线；82份去重运行配置；3个种子；12项地理对齐'],
 ['聚类实验','34种表示；198次运行；102个代表划分'],
 ['质量核对','来源、节点顺序、坐标与标签哈希及外部评分复现均通过']],[3.5,12.9],caption='研究范围和已完成的实验')
h('阅读与复现')
para('正文按问题1的数据口径、问题2的降维及地理对照、问题3的聚类与空间解释组织，并保留必要核心代码和真实运行输出；附录提供完整节点、代表划分与AI使用的原始提示。全部表格取自保存的CSV或JSON，图形使用已核验结果由R绘制。')
para('Python实验环境为pda312，Python 3.12.13、NumPy 2.5.0、pandas 3.0.3、SciPy 1.18.0、scikit-learn 1.9.0、umap-learn 0.6.0；R图形环境为R 4.6.0。此处记录本次实际环境，不将小样本运行时间推广为普遍效率结论。')

page('问题1  数据与通达时间的研究口径',1)
para('节点包括内地31个省会、自治区首府或直辖市，以及香港、澳门、台北。N01至N34为内部研究标识，不是行政区划编码。香港使用香港西九龙铁路接入；澳门以关闸澳门侧为运营端点，经珠海站进行铁路加步行通关接驳；台北保留为完整矩阵节点。完整清单及候选车站见附录A。')
para('城市地理参考点采用固定版本Natural Earth城市点，仅用于空间参照；实际乘车与换乘仍按车站标识和时刻记录计算，不能把同城多站视为零时间互通。经纬度为CRS84的经度、纬度顺序，非测量车站坐标[3]。')
table(['口径','具体规则'],[
 ['采集版本','原48小时来源版本加独立的2026年11月14日补充版本；不混称同一时间快照'],
 ['原版截止','2026年11月13日21:28:30.987887；独立补充范围为11月14日当天'],
 ['服务窗口','首程2026年11月18日发车；全程不超过96小时，末程到达早于11月23日00:00'],
 ['列车范围','官方返回且经站名、日期、历时核验的旅客列车；包含高速与普通列车'],
 ['旅时边界','从首程离站至末程到站，含中途必要等待；不含首程发车前任意等候和一般城市端接驳'],
 ['换乘约束','同一实际车站换乘至少60分钟；同一列车连续区间停站不当作重新换乘'],
 ['跨站与票务','未核验跨站接驳不允许零时间通行；时刻表行程不保证余票或实际运营']],[3.2,13.2],caption='主方案统一口径')
para('对每个起点，在已采集的带日期区间中按出发时刻进行可行衔接搜索，取到达时间与首程发车时间之差的最小值。这里的“最短”限定在已采集服务、候选站集合及窗口内；有限矩阵不等于覆盖全国所有可能中转站和车次。来源为12306官方查询及经日期累计历时核验的停站表，原始响应与记录保留文件、行号和SHA256[1]。')
para('下式仅对上述可行行程求最小值，a为末程到达时刻，d为首程发车时刻。',True)
equation('T(i,j) = min(a − d)')

page('问题1  最终有向矩阵与质量检查')
para('最终来源及明确推导的区间记录共28323条，不等于28323趟独立列车。其中保留由三份官方带日期停站表推导的64个区间；原始时钟、累计历时、服务始发日期和来源均可追溯。普通缺失不以均值、惩罚或次日复制填充。')
picture('figures/final_problem1_20261114/fig1_raw_directed34_final.png','最终34节点有向分钟矩阵  台北结构不可达单独标示',5.65)
para('主方案33节点的1056个有向非对角关系均为有限值，普通缺失为0。台北与其余33节点的双向66格结构不可达保留在原始矩阵及掩码中。33节点528对无向城市对中489对存在方向差，绝对差中位数12分钟、最大2457分钟，故不能把原有向矩阵直接宣称为对称距离。',True)

page('问题1  对称化及特殊地区的算法处理')
equation('Dᵢⱼ = (Tᵢⱼ + Tⱼᵢ) / 2； Dᵢᵢ = 0； P = α × 4555 分钟')
para('双向均值表达平均方向成本，会丢失方向信息，因此原有向矩阵、行程和状态另存。对称化后有限、非负且零对角，但主方案33节点仍有5292个有序三元组违反三角不等式，中心化Gram矩阵含16个超过容差的负特征值。因此它是相异度矩阵，不能预先假定为欧氏距离，也没有进行度量闭包来改写数据。')
picture('figures/final_problem1_20261114/fig2_algorithm34_main.png','主方案算法矩阵  澳门接驳60分钟 台北惩罚α等于5',5.25)
para('澳门30、60、90分钟均为步行、通关及进出站的情景假设，非实测均值或官方最低保证；关闸开放时段采用06:00至次日01:00，并保守要求整个接驳区间可行[2]。台北惩罚仅写入结构掩码对应的算法副本，α取2、5、10，分别为9110、22775、45550分钟；参考4555分钟固定来自有限核心32节点旅时最大值。',True)

page('问题1  时间分布与惩罚的影响')
picture('figures/final_problem1_20261114/fig3_finite_time_distribution.png','有限旅时分布  不将台北算法惩罚混入实际有限旅时',3.2)
picture('figures/final_problem1_20261114/fig4_penalty_weight_sensitivity.png','三种惩罚量级在总成对成本中的权重',3.15)
para('主方案α=5时，仅66个结构方向单元已占算法成对总和约64.74%；α=2和10时约42.34%和78.59%。因此，较大的惩罚可使台北显著远离其余城市，并主导全图损失的分母；后续必须同时报告完整34节点与剔除台北33节点的结果。该比例是算法输入的权重，不是任何实际交通耗时占比。',True)
h('AI辅助使用说明')
para('使用Codex辅助确定数据协议、生成采集和矩阵脚本、复核日期与来源并绘图；精确模型版本未提供。本人在pda312中逐批运行并回传实际结果，确认澳门假设、独立数据版本和报告取舍。原始提示见附录D；来源、矩阵和实际输出的验证依据保存在项目中，不编造手工修改或未记录的执行过程。',True)

page('问题2  方法原理与实验设计',1)
para('MDS通过最小化成对相异度与二维欧氏距离的偏差保持全局关系；度量MDS拟合距离大小，非度量MDS通过单调变换侧重相异度排序[12]。t-SNE将邻近关系转换为概率并最小化高低维分布的KL差异，更侧重局部邻域[4]。UMAP先构建局部近邻图，再优化低维模糊关系的匹配，n_neighbors调节局部与较大尺度关系，min_dist影响低维点的紧密程度[5]。')
para('三种方法均使用预计算相异度和随机初始化，不把距离矩阵的每行当作普通特征。问题2所有矩阵统一除以主方案33节点正上三角中位数537.5分钟，保持情景间共同尺度；缩放不使数据自动满足三角不等式。每次拟合独立接收输入副本，固定节点顺序。')
table(['方法','基线及固定项','实验取值'],[
 ['MDS','2维；随机初始化；eps=10⁻⁶；max_iter=1000','metric_mds=True/False；n_init=1/4/8'],
 ['t-SNE','2维；exact；learning_rate=auto；early_exaggeration=12','perplexity=5/10/20；max_iter=500/1000/2000'],
 ['UMAP','2维；n_epochs=500；随机初始化','n_neighbors=5/10/20；min_dist=0/0.1/0.5'],
 ['随机性与情景','代表参数使用seed=0/42/2026','澳门30/60/90；台北α=2/5/10；独立33节点对照']],[2,7.1,7.3],caption='降维配置与参数范围')
para('先冻结6次基线，再进行单因素、少量组合、三种子及特殊地区敏感性对照，去重后共82份配置，复用6份基线并新增76次拟合。perplexity均小于当前样本数，邻居数适配33或34个节点。组合只覆盖计划中选定的组合，并非全面搜索，也没有根据最高分反复挑选随机种子。')

page('问题2  统一评价指标与基线结果')
para('为避免将MDS内部stress、t-SNE的KL损失与UMAP目标直接横向比较，统一使用外部尺度拟合Stress-1、距离Spearman相关、5近邻重合率及trustworthiness。设d为原相异度、δ为二维成对距离，先估计最小二乘比例c，再计算归一化残差；同一比较使用相同上三角城市对。')
equation('c = Σ(dᵢⱼδᵢⱼ) / Σ(δᵢⱼ²)； S = √[Σ(dᵢⱼ − cδᵢⱼ)² / Σdᵢⱼ²]')
para('Stress越低、相关与邻域指标越高越好。近邻重合率是每个城市原空间与二维空间5近邻交集比例的平均；trustworthiness按高维排名惩罚二维新增的虚假近邻。network_only指标在34节点嵌入完成后仅截取33节点重新计分，不重新拟合；独立33节点则从一开始不含台北。')
table(['节点','方法','Stress','Spearman','5近邻','可信度'],[[r['node_count'],r['algorithm'],fmt(r['external_scale_fitted_stress1']),fmt(r['distance_spearman']),fmt(r['neighbor_overlap_k5']),fmt(r['trustworthiness_k5'])] for r in basem],[1.3,2,3,3.4,3.3,3.4],caption='种子42基线统一外部指标')
picture('figures/stage2_baseline_20261114/baseline_external_quality.png','基线全体与连通33节点的统一指标对照',2.95)
para('基线MDS的全局保真度较高；但每种方法都要同时检查全局和局部指标。运行保存原始坐标、配置、实际耗时和可用内部属性；本实现没有提供完整迭代损失轨迹，不能绘造不存在的收敛曲线。',True)

page('问题2  惩罚节点为何改变MDS评价')
picture('figures/stage2_baseline_20261114/baseline_MDS_network_comparison.png','MDS完整34节点 内部33节点与独立33节点对照',3.25)
picture('figures/stage2_baseline_20261114/baseline_MDS_connected33.png','独立33节点MDS  坐标仅为嵌入维度',4.15)
para('34节点全图外部stress约0.0364，但其内部33节点约0.1808，独立33节点约0.1792。前者的大额台北相异度容易拟合且增加归一化分母，不能据此声称内地及港澳关系大幅改善。独立33节点的较高残差与非欧氏、非度量输入相容，不是用更大惩罚应当消除的错误。',True)

page('问题2  t-SNE和UMAP的表示边界')
picture('figures/stage2_baseline_20261114/baseline_tSNE_network_comparison.png','t-SNE完整与连通网络对照  perplexity为10',3.25)
picture('figures/stage2_baseline_20261114/baseline_UMAP_network_comparison.png','UMAP完整与连通网络对照  近邻数10 最小间距0.1',3.25)
para('两种方法能够展开局部邻近关系，但全局距离拟合弱于本次MDS基线。t-SNE的簇间空白和相对面积没有直接的分钟解释，UMAP的视觉分离也依赖近邻图和优化参数。比较时统一城市标签和配色；不同图的坐标朝向、反射及尺度任意，不能把“向东”“离海更近”等字面位置解释为交通方向。')

page('问题2  参数改变全局与局部的取舍')
picture('figures/stage2_parameters_20261114/parameter_ofat_quality.png','单因素参数比较的统一外部质量',5.6)
para('33节点t-SNE的perplexity从10增至20，距离秩相关从约0.7662升至0.7959，5近邻重合率却从0.7455降至0.6485。UMAP近邻数10增至20时，stress从0.6384降至0.5954，而近邻重合率从0.7394降至0.6970。较大邻域可能提高较大尺度关系保真，代价是局部邻接的变化。')
para('本研究保留基线用于一致对照，不把任何单一分数最高的配置当作普遍最佳参数。特殊地区假设、全局和局部目标以及稳定性须共同决定展示取舍。')

page('问题2  MDS初始化与非度量对照')
picture('figures/stage2_parameters_20261114/parameter_layout_MDS_metric.png','度量和非度量MDS的实际布局',3.4)
picture('figures/stage2_parameters_20261114/parameter_MDS_settings.png','MDS初始化次数与度量设置的指标比较',4.1)
para('n_init比较1、4、8次起始搜索。增加初始化扩大同一算法内的搜索，但本样本不能据此保证全局最优。非度量MDS允许单调变换，优化对象与原分钟残差不同；其内部归一化stress小，也不意味着对原旅时的外部stress更小。',True)

page('问题2  t-SNE与UMAP的布局敏感性')
picture('figures/stage2_parameters_20261114/parameter_layout_tSNE_perplexity.png','t-SNE的三种perplexity布局',3.15)
picture('figures/stage2_parameters_20261114/parameter_layout_UMAP_neighbors.png','UMAP的三种近邻数布局',3.15)
para('t-SNE比较500、1000、2000次迭代；UMAP另比较min_dist为0、0.1、0.5。增加t-SNE迭代后的变化较小，只能说明本组已观测结果变化有限，不能代替基于完整优化轨迹的收敛证明。min_dist改变低维点可压缩的程度，较紧密的小团不能直接认定为更强的实际交通联系。')
para('选定组合同时改变少量参数以检查单因素结论是否依赖基线；完整组合配置及评分保存在experiment_metrics.csv。所有比较均使用实际运行记录，不补造未执行的全因子实验。')

page('问题2  三种随机种子的稳定性')
picture('figures/stage2_parameters_20261114/parameter_seed_quality.png','三个种子的连通网络质量均值与波动',3.45)
picture('figures/stage2_parameters_20261114/parameter_seed_stability.png','平移 旋转 反射及尺度调整后的种子稳定性',3.25)
para('每种代表模型使用0、42、2026三个种子，两两比较形成24对。Procrustes仅消除刚性方向和统一尺度自由度，不进行任意拉伸；另以嵌入成对距离排名和近邻重合检查稳定性。')
para('34节点非度量MDS全图Procrustes差异均值约0.00021，看似高度稳定，但连通33节点的最大差异约0.9693、平均邻域重合约0.4586。台北主导全图尺度会掩盖内部变化，故“全图稳定”与“内部网络稳定”不能互换。三个种子只能描述已测随机性的范围。',True)

page('问题2  特殊地区假设的敏感性')
picture('figures/stage2_parameters_20261114/parameter_penalty_sensitivity.png','台北三种惩罚量级及独立33节点的比较',3.8)
picture('figures/stage2_parameters_20261114/parameter_access_sensitivity.png','澳门30 60 90分钟假设的连通网络指标',3.5)
para('惩罚量级增大时，MDS全图stress降低并不等于连通网络获得了更多信息。澳门时间假设作用于含澳门的行程，同时可能通过时刻衔接和口岸时段产生非线性影响，不能机械认为每条城市对必定只增加固定30分钟。九种34节点输入和三个33节点接驳对照均保留，避免以单一假设替代测量。',True)

page('问题2  真实地理位置与时间空间')
para('地理参考固定Natural Earth提交版本789c9904087846cc3361302857aa2e76b0ae71ff（2022年5月13日），访问日期2026年11月14日。城市对采用半径6371.0088公里的haversine大圆距离；绘图使用中心经度105°、纬度35°的球面方位等距投影，单位公里。投影不保证任意两点距离均精确，因此成对统计仍使用大圆距离[3]。')
picture('figures/stage2_geography_20261114/geography_city_reference34.png','34个城市地理参考点  不作为实际乘车坐标',4.6)
para('时间与地理距离在33节点528对城市中Spearman相关为0.87424，剔除澳门的32节点为0.88108，说明总体同向变化但不等价。海口—澳门地理大圆距离约410.38公里、双向平均模型旅时2047分钟；北京—广州约1888.65公里而旅时437分钟。该对照说明线路、班次和衔接会改变相对可达性，具体机制还需行程证据。')

page('问题2  地理对齐的结果和限制')
picture('figures/stage2_geography_20261114/geography_connected33_model_alignment.png','四种独立33节点代表模型与地理参考对齐',5.15)
geo_rows=[r for r in rows(GEO/'geographic_alignment_quality.csv') if r['dataset_id']=='access_60_n33']
table(['方法','Procrustes差异','投影RMS公里','大圆距离秩相关'],[[r['model'],fmt(r['projected_procrustes_disparity']),fmt(r['projected_rms_residual_km'],1),fmt(r['geo_distance_spearman'])] for r in geo_rows],[3.2,4.2,4.2,4.8],caption='独立33节点的地理对齐')
para('独立33节点t-SNE的投影形状差异约0.14174，小于MDS的0.43909，但它对原铁路距离的保真并不因此更好。地理贴近与旅时保真是不同目标；12项对齐同时区分34节点全体、34结果中的33节点和独立33节点。',True)
h('AI辅助使用说明')
para('Codex辅助编写预计算接口、实验表、评分与核验脚本，基于保存结果制作R图并讨论指标边界；精确模型版本未提供。本人安装经确认的UMAP依赖，实际完成基线、82份配置及地理对齐并回传输出，审阅分析说明后同意继续。未记录的独立推导、手工调参或人工代码改写不作为已完成事实陈述。',True)

page('问题3  三种聚类机制与比较规则',1)
para('选择平均连接层次聚类HAC、以实际城市为中心的PAM式k-medoids，以及密度聚类DBSCAN，分别考察层级合并、代表点分配和可识别噪声的局部密度结构。原铁路相异度可直接输入三种预计算方法；二维MDS、t-SNE、UMAP另按实际坐标的欧氏距离聚类。未使用不适合一般相异度的Ward，也未将距离矩阵行误当作欧氏特征。')
table(['方法','参数与机制','注意事项'],[
 ['HAC平均连接','两簇间所有成对距离的均值；k=3/4/5','确定性树与切分；较大簇加单点簇也可能得高轮廓'],
 ['PAM式k-medoids','随机不同中心；穷举最佳单次交换；k=3/4/5；代表k=4比较3种子','最多100次交换；验证无改进单交换；不等于经典BUILD初始化或全局最优'],
 ['DBSCAN','第三个其他邻居距离的0.1/0.25/0.5/0.75/0.9分位作eps；中位eps比较min_samples=3/4/5','近邻计数包含自身；保留单簇和噪声退化结果[6]']],[2.5,7.4,6.5],caption='聚类方法及关键参数')
para('输入共34种表示，其中8种主参数表示。每个表示除以自己的正上三角距离中位数，使密度参数采用相对尺度；这与问题2统一537.5分钟的情景尺度不同，二者不能混写。共198次聚类：50次HAC、66次PAM、82次DBSCAN；代表结果在评分前固定k=4、PAM种子42、DBSCAN中位eps与min_samples=4。')
para('轮廓系数在当前距离和原始铁路距离中分别计算，均排除噪声且使用相同保留节点；另外报告覆盖率、簇数与大小。CH越高、DB越低，但只在实际二维欧氏特征上计算，原相异度不适用。ARI/NMI既报告全节点把噪声视作标签的版本，也报告共同非噪声交集并标注平凡划分。')

page('问题3  原铁路矩阵的地理分组')
picture('figures/stage3_clustering_20261114/cluster_raw_geographic_comparison.png','原铁路34节点与33节点的三种聚类地理对照',4.75)
raw_rep=[r for r in clum if r['family']=='rail_time' and r['representative']=='True' and r['dataset_id'] in ['access_60_alpha_5_n34','access_60_n33']]
table(['节点','方法','簇数','噪声','覆盖','原铁路轮廓'],[[r['node_count'],r['algorithm'],r['n_clusters'],r['n_noise'],fmt(r['assigned_fraction'],3),fmt(r['silhouette_original_rail'])] for r in raw_rep],[1.3,3.3,1.6,1.6,3.2,5.4],caption='原铁路代表配置结果')
para('地图显示的是代表城市在所定义成本结构下的分组。颜色仅在同一算法内向33节点参考作显示匹配，未修改原标签；不同算法同色不表示同一经济区域。完整节点和原标签见附录A。',True)

page('问题3  相同显示坐标下的划分差异')
picture('figures/stage3_clustering_20261114/cluster_raw_on_common_MDS33.png','原铁路三种聚类标签投到同一33节点MDS显示空间',3.3)
picture('figures/stage3_clustering_20261114/cluster_sizes_and_noise.png','簇规模和噪声  显示不平衡与覆盖范围',3.45)
para('33节点HAC在k=4时形成30+1+1+1，海口、拉萨和乌鲁木齐为单点簇，轮廓0.57122；完整34节点变为31+1+1+1，单点是海口、拉萨和台北。较高轮廓揭示离群的成本结构，同时也表明它不是四个规模均衡的区域。')
para('33节点PAM规模为14、13、1、5，中心城市是北京、广州、拉萨、兰州，轮廓0.38794。西部5节点组含西安、兰州、西宁、银川、乌鲁木齐，拉萨单列。它提供另一种代表点视角，而不是官方城市群边界。',True)

page('问题3  层次结构及参数切分')
picture('figures/stage3_clustering_20261114/cluster_HAC_trees.png','平均连接层次树及k等于4的切分',3.65)
picture('figures/stage3_clustering_20261114/cluster_k_sensitivity.png','HAC与PAM的k值3 4 5敏感性',4.0)
para('树高为已缩放表示中的实际平均连接合并高度，叶序仅为展示顺序。k从3变到5会改变某些离群点是否单独成簇，不能把预设k等同于自然存在的城市群数量。结合簇规模和完整划分检查，才可判断分数变化来自实质关系还是多出单点簇。',True)

page('问题3  密度参数和不可计算的评分')
picture('figures/stage3_clustering_20261114/cluster_DBSCAN_sensitivity.png','DBSCAN密度阈值与最小样本数的比较',5.05)
para('原铁路33节点代表配置得到3簇和5个噪声点，覆盖28/33，轮廓0.27710；噪声为福州、海口、成都、拉萨、乌鲁木齐。这只是当前eps和min_samples下的密度定义，不代表城市无铁路或数据有误。改变阈值会同时改变覆盖率、簇数和评分所用的节点集合。')
para('MDS33上的代表DBSCAN结果只有1簇并有13个噪声，无法计算有效的簇间轮廓、CH与DB指标。198份配置中共26份轮廓不可用，原值保留NaN及原因，不填零、不删除以美化平均分，也不能以更少节点的高分直接压过完整覆盖的划分。')

page('问题3  二维高分是否保留铁路结构')
picture('figures/stage3_clustering_20261114/cluster_input_vs_rail_quality.png','当前表示轮廓与同一保留节点的原铁路轮廓',4.55)
repq=rows(CLU/'representative_cluster_quality.csv')
main_reps={r['representation_id'] for r in rows(P/'data/analysis/user_stage3_cluster_plan_20261114_171648_630964/representation_inventory.csv') if r['main_parameter_input']=='True'}
emb_rep=[r for r in repq if r['dataset_id']=='access_60_n33' and r['family']!='rail_time' and r['representation_id'] in main_reps]
table(['表示','方法','噪声','二维轮廓','原铁路轮廓'],[[r['family'],r['algorithm'],r['n_noise'],fmt(r['silhouette_input']),fmt(r['silhouette_original_rail'])] for r in emb_rep],[2.3,3.8,1.6,4.2,4.5],caption='独立33节点二维聚类与原铁路评分对照',size=8.5)
para('UMAP33上的DBSCAN二维轮廓约0.46926，而同一保留节点回到铁路距离仅0.04484。二维聚合可由表示优化强化；以原距离复核后，不能把投影小团直接写成客观交通城市群。MDS-HAC两种轮廓相近，说明该例的分组较多保留了原结构，但仍须考虑规模不平衡。',True)

page('问题3  随机性及表示稳定性')
picture('figures/stage3_clustering_20261114/cluster_raw_embedding_agreement.png','表示变化后与原铁路划分的一致性',4.6)
para('全部结果保存176项参数或种子稳定性比较、183项表示比较。原铁路34和33节点的PAM代表配置在0、42、2026三种子间均为ARI=1、NMI=1，且全部PAM运行通过单次交换局部最优验证，无未收敛运行。这仅支持“已测初始化得到同一局部结果”，不是全局最优的数学证明。')
para('降维参数、种子或台北惩罚的变化可能重排二维距离，随后得到不同划分。ARI/NMI对标签编号置换不敏感；全节点版本把噪声当作一类，可能使共同噪声显得稳定，因此须同时检查共同非噪声版本及覆盖率。视觉上平移、旋转不改变欧氏距离；非刚性的布局变化才可能影响聚类。')

page('问题3  特殊地区与代表划分的解释')
picture('figures/stage3_clustering_20261114/cluster_special_region_sensitivity.png','澳门接驳和台北惩罚变化下的划分比较',4.75)
para('台北结构不可达及算法惩罚是一项建模处理。完整34节点中它经常成为单点或噪声，不应解释为实际经济落后或城市缺乏联系。剔除台北的33节点控制能区分这一人工距离尺度与其余网络关系；澳门假设也须在30、60、90分钟间比较，保持铁路与接驳成本的不同来源。')
para('综合三种机制，本研究不以最高轮廓自动选出一个“最优区域划分”。原铁路PAM的代表点和完整覆盖便于叙述，HAC适合揭示长旅时节点，DBSCAN展示局部密度与噪声；其差异本身就是发现。降维聚类作为探索性对照，报告其回到原铁路距离后的保真程度。')

page('问题3  空间联系与外部证据')
para('样本代表34个省级行政区，但每区只有一个城市，不能完整描述省内铁路覆盖、人口服务缺口或县级站点需求。第七次全国人口普查的2020年大陆31省区口径为东部39.93%、中部25.83%、西部27.12%、东北6.98%[7]。这些宏观份额可作为空间背景，不能当作本研究34城市的2026年人口权重或客流，也不能直接解释某个聚类标签。')
para('2021年发布的国家综合立体交通网规划纲要以2021—2035年为规划期，涉及京津冀、长三角、粤港澳大湾区、成渝等交通极和综合通道组织[8]。本研究的分组与这些规划范围并非同一统计单位；只有在实际行程显示走廊、枢纽和衔接的作用时，才作背景性比较，不把探索性划分包装成规划验证。')
h('海口与港澳联系')
para('主方案海口至澳门2793分钟，反向1301分钟，均值2047分钟。前者从海口经北京西、广州南至珠海；后者从珠海经广州南、长沙南、广州白云至海口。这种绕行和方向差异受已采集车站、日期窗口与同站换乘约束，不能据此断言全国真实最短行程必须北绕。')
table(['方向','铁路运行','铁路等待','接驳假设','总分钟'],[['海口→澳门','2588','145','60','2793'],['澳门→海口','1086','155','60','1301']],[3.6,3.1,3.1,3.3,3.3],caption='同一模型中的方向性行程分解')
para('2024年琼州海峡客滚运输资料说明跨海运输及海铁港区组织是客运背景[9]，不证明某趟2026列车的延误或等待成因。建议优先测量广州白云至广州南等实际跨站接驳时间、口岸流程及可衔接班次，再比较可行替代方案；定性预期是识别或减少不必要绕行和等待。当前未估计改善分钟数、客流、成本或收益，不据此直接提出新建线路。')

page('问题3  有证据边界的改善建议')
h('长旅时节点先区分运行时间与衔接')
para('模型中拉萨至北京2453分钟为同一列车运行；拉萨至重庆1941分钟由运行1830分钟与等待111分钟组成。HAC的单点簇和PAM的拉萨代表点反映该成本结构的特殊性，但并不意味着所有西部城市一致落后。中国科学院关于青藏铁路冻土路基工程的资料描述高原、冻土和生态工程约束[10]，可作为运行环境背景，不能据此确定本次111分钟等待的具体成因。')
para('建议把长距离本身、班次安排、同站换乘缓冲和高原可靠性分别评估，在客流及列车运行资料支持下优先研究既有走廊和枢纽的衔接与可靠性。预期改善可达性与换乘可控性，但不能假定111分钟全部可压缩。新线路或新站选址还需人口、产业、地形、生态、建设成本和现行规划，34城市矩阵不足以支持工程选线。')
h('相对时间压缩的干线应研究协同')
para('北京—广州大圆距离约1888.65公里，模型双向平均437分钟，表现为相对地理距离的时间压缩。广州市交通运输局2024年运行图资料提到京广高铁全线按350公里时速高标准运营及当时最快约7小时16分的服务[11]；其年份早于本次查询，不拿它替代2026时刻或证明当年仍为最快。')
para('建议在既有干线基础上研究支线、城市内换乘和枢纽班次协同，检验时间优势能否传递到更广人群，避免把已经存在的走廊写成待建设项目。定性预期是改善接续和服务均衡；本研究未使用GDP或客流回归，不作交通引致经济增长的因果判断，也不编造投资回报。')
h('AI辅助使用说明')
para('Codex辅助生成聚类、评分、稳定性及R绘图脚本，复核保存标签与指标，协助查找官方背景资料并组织解释。本人完成198次实际运行及结果回传，审阅分析核对稿后回复“没什么问题继续吧”。该记录仅说明审阅与继续构建的确认，不替代独立理论推导或不存在的手工修改记录；最终学术解释由提交者负责。工具精确模型版本未提供，提示词及辅助范围见附录D。')

page('结论与研究限制',1)
para('本研究建立了保留方向、日期、站点与来源的34节点时间网络。有限33节点关系完整，但其最短性受采集范围和窗口约束；澳门是铁路加显式假设接驳，台北的有限惩罚只服务算法。原始旅时、结构不可达和算法值分别保存，未对普通缺失作伪装性填充。')
para('在统一外部评价下，MDS较好保持本次全局旅时关系。参数变化体现了距离保真与局部邻域之间的取舍，种子对照揭示全图稳定可能掩盖连通网络变化。时间与地理总体正相关，但地理形状接近不等于旅时结构保真；应依据城市对、可行行程和明确年份的外部资料解释差异。')
para('原铁路HAC、PAM和DBSCAN给出不同但可解释的划分：层次法突出长旅时节点，代表点法提供完整分配，密度法同时报告噪声与覆盖。二维UMAP上较高的聚类轮廓回到原铁路可显著下降，说明投影图中的小团不能独立证明客观城市群。')
table(['限制','对解释的影响','可继续核验的方向'],[
 ['样本与窗口','34个代表城市并非全国所有车站和服务；无全局最短保证','扩展中转站、实际跨站衔接和日期覆盖'],
 ['假设性成本','澳门接驳和台北惩罚会影响表示与划分','用接驳实测分布替代情景；保留33节点控制'],
 ['无需求和因果设计','不能推断省内覆盖或投资效益','补充人口、客流、产业、成本及规划'],
 ['随机性与评价','三种子和小规模参数计划非穷尽；内部损失不可直接比','按用途联合比较全局、局部、覆盖和稳定性']],[3,6.4,7],caption='主要限制和下一步研究条件')
para('以上建议定位为基于已核验数据的待验证方向，优先衔接与服务组织，不从单一算法标签直接推出建设结论。')

page('参考文献',1)
refs=[
 ('[1] 中国铁路12306. 官方旅客列车查询与时刻表. 本研究最终采集版本截至2026年11月14日；服务日期见正文。','https://kyfw.12306.cn/otn/leftTicket/init'),
 ('[2] 澳门特别行政区政府旅游局. 关闸. 开放时段06:00至次日01:00，访问2026年11月13日；非完整通关耗时。','https://www.macaotourism.gov.mo/zh-hans/sightseeing/other-attractions/border-gate-portas-do-cerco'),
 ('[3] Natural Earth. 1:10m populated places simple. 固定提交789c9904087846cc3361302857aa2e76b0ae71ff，2022-05-13，访问2026-11-14。','https://github.com/nvkelso/natural-earth-vector/blob/789c9904087846cc3361302857aa2e76b0ae71ff/geojson/ne_10m_populated_places_simple.geojson'),
 ('[4] van der Maaten L, Hinton G. Visualizing Data using t-SNE. Journal of Machine Learning Research, 2008, 9:2579–2605.','https://www.jmlr.org/papers/v9/vandermaaten08a.html'),
 ('[5] McInnes L, Healy J, Melville J. UMAP Uniform Manifold Approximation and Projection for Dimension Reduction. 2018, arXiv:1802.03426.','https://arxiv.org/abs/1802.03426'),
 ('[6] Ester M, Kriegel H P, Sander J, Xu X. A Density-Based Algorithm for Discovering Clusters in Large Spatial Databases with Noise. KDD, 1996:226–231.','https://cdn.aaai.org/KDD/1996/KDD96-037.pdf'),
 ('[7] 国家统计局. 第七次全国人口普查公报 第三号. 2021-05-11；2020年大陆31省区口径。','https://www.stats.gov.cn/xxgk/sjfb/zxfb2020/202105/t20210511_1817198.html'),
 ('[8] 中共中央 国务院. 国家综合立体交通网规划纲要. 2021-02-24，规划期2021—2035年。','https://app.www.gov.cn/govdata/gov/202102/24/468663/article.html'),
 ('[9] 交通运输部珠江航务局. 2024年琼州海峡客滚运输情况. 2025-01-03发布；2024年度口径。','https://zjhy.mot.gov.cn/zzhxxgk/jigou/jsdw/202501/t20250103_4162023.html'),
 ('[10] 中国科学院. 筑梦高原 情牵天路 青藏铁路工程冻土路基筑路技术攻关纪实. 页面标注2024-03-04。','https://www.cas.cn/zt/sszt/75yq/zlzq/202409/t20240913_5031700.shtml'),
 ('[11] 广州市交通运输局. 6月15日起广州南站实施新的列车运行图. 2024-06-12。','https://jtj.gz.gov.cn/gkmlpt/content/9/9698/post_9698995.html'),
 ('[12] scikit-learn. MDS与流形学习官方文档. 本实验按本地1.9.0接口与保存配置执行，网站版本可能后续更新。','https://scikit-learn.org/stable/modules/manifold.html')]
for title,url in refs:
    pp=para(title,True);pp.paragraph_format.keep_with_next=True
    pp=doc.add_paragraph();pp.paragraph_format.first_line_indent=Pt(0);pp.paragraph_format.space_after=Pt(7)
    link=OxmlElement('w:hyperlink');link.set(qn('r:id'),doc.part.relate_to(url,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True))
    rr=OxmlElement('w:r');rpr=OxmlElement('w:rPr');sz=OxmlElement('w:sz');sz.set(qn('w:val'),'16');rpr.append(sz);rr.append(rpr);tt=OxmlElement('w:t');tt.text=url;rr.append(tt);link.append(rr);pp._p.append(link)

# Full city table from the final geographic overlay; never overwrite pinned inputs.
support=OUT/'supporting';support.mkdir(exist_ok=True)
with (support/'nodes_34_final_with_geographic_reference.csv').open('w',encoding='utf-8-sig',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=list(nodes[0]));wr.writeheader();wr.writerows(nodes)
for start in range(0,34,12):
    page('附录A  完整节点与候选车站'+('  续' if start else ''),1 if start==0 else 2)
    para('坐标为CRS84城市地理参考点，不是铁路站或通关端测量点。普通节点采用省会、首府或直辖市代表；N32至N34另见下述特殊定义。内部编码固定，完整来源与附加字段保存在配套节点CSV。',True)
    table(['编码','省级区域','代表城市','经度','纬度','候选铁路车站'],[[r['node_id'],r['province'],r['representative_city'],fmt(r['longitude'],4),fmt(r['latitude'],4),r['candidate_stations']] for r in nodes[start:start+12]],[1.15,2.55,1.7,2,2,7],caption=f'节点清单 {start+1}至{min(start+12,34)}',size=8.5)
    if start==24:para('香港：城市参考点与香港西九龙实际乘车点分开；澳门：关闸澳门侧为运营端点，珠海站仅作内地铁路网关，采用步行通关假设；台北：保留城市代表点与结构不可达掩码，不虚构跨海铁路服务。普通首末端未计通关不意味着实际旅客无需预留相应时间。',True)

page('附录A  原铁路代表划分与可复现文件')
assign=rows(CLU/'representative_city_assignments.csv')
pam=[r for r in assign if r['family']=='rail_time' and r['algorithm']=='PAM' and r['dataset_id']=='access_60_n33']
groups={}
for r in pam:groups.setdefault(r['cluster'],[]).append(r['city'])
table(['原标签','规模','成员城市'],[[k,len(v),'、'.join(v)] for k,v in sorted(groups.items(),key=lambda x:int(x[0]))],[1.6,1.3,13.5],caption='33节点PAM代表结果 原标签未重编号')
para('HAC33的单点簇是海口、拉萨、乌鲁木齐，其余30城同簇。DBSCAN33的噪声为福州、海口、成都、拉萨、乌鲁木齐，剩余28城形成3簇。所有算法原标签、种子与分组保存在representative_city_assignments.csv及逐次labels.csv中，显示配色不改变原记录。')
table(['资料','项目内位置'],[
 ['最终有向矩阵与算法矩阵','data/processed/user_stage1n_special_20261114_140146_715895'],
 ['带坐标完整节点','reports/supporting/nodes_34_final_with_geographic_reference.csv'],
 ['参数与三种子实验','data/analysis/user_stage2_experiments_20261114_151354_734440'],
 ['地理对齐','data/analysis/user_stage2_geographic_analysis_20261114_165132_458783'],
 ['聚类与稳定性','data/analysis/user_stage3_clustering_20261114_171710_794272'],
 ['脚本与来源','scripts；evidence/source_register.csv；原始文件含SHA256'],
 ['图形与清单','figures各最终阶段目录；figure_manifest.json']],[4.2,12.2],caption='主要复现材料 不要求重新执行全部实验',size=8.5)
para('项目根目录：'+str(P),True)

# Landscape evidence pages keep real screenshot glyphs readable.
land=doc.add_section(WD_SECTION_START.NEW_PAGE);land.orientation=WD_ORIENT.LANDSCAPE;land.page_width=Cm(29.7);land.page_height=Cm(21)
land.left_margin=Cm(1.7);land.right_margin=Cm(1.7);land.top_margin=Cm(1.45);land.bottom_margin=Cm(1.45)
land.header_distance=Cm(0.5);land.footer_distance=Cm(0.5)
def evpage(title,items,note=''):
    if not title.endswith('第一组'):doc.add_page_break()
    doc.add_heading(title,level=2)
    for index,(path,caption,height) in enumerate(items):
        if index:
            doc.add_page_break();doc.add_heading(title+'  续',level=2)
        picture(path,caption,5.6,True)
    if note:para(note,True)
evpage('附录B  问题1最终矩阵构建 第一组',[
 ('evidence/user_stage1n_verified_20261114/screenshot_3.png','问题1核心代码35 重算33节点并生成完整34节点算法矩阵',5.9)],'以下为本人回传的最终矩阵构建代码，与随后实际输出对应。')
evpage('附录B  问题1最终矩阵输出',[
 ('evidence/user_stage1n_verified_20261114/screenshot_4.png','33节点三种情景均完整 九组矩阵可用及澳门方向行程',3.5),
 ('evidence/user_stage1n_verified_20261114/screenshot_5.png','实际列车行程及有限 对称 节点顺序 零对角检查通过',2.35)])
evpage('附录B  问题2基线运行与复核',[
 ('evidence/user_stage2_baseline_verified_20261114/screenshot_1.png','问题2核心代码2 六次实际基线运行及完成输出',3.6),
 ('evidence/user_stage2_baseline_verified_20261114/screenshot_2.png','问题2核心代码3 读取已保存结果并统一评分',1.9)])
evpage('附录B  问题2基线实际指标',[
 ('evidence/user_stage2_baseline_verified_20261114/screenshot_3.png','基线六次评分和坐标哈希 节点顺序 外部指标复现验证',5.7)])
evpage('附录B  问题2参数与种子实验',[
 ('evidence/user_stage2_experiments_verified_20261114/screenshot_3.png','问题2核心代码5 复用基线并执行76次新增拟合',1.55),
 ('evidence/user_stage2_experiments_verified_20261114/screenshot_4.png','问题2核心代码6 读取全部结果并核验汇总',3.15)],'冗长逐次进度按本人要求不再截图；后续实际验收输出与82份保存结果共同证明完成情况。')
evpage('附录B  问题2参数实验验收输出',[
 ('evidence/user_stage2_experiments_verified_20261114/screenshot_6.png','82份运行结果 24种子对及36情景比较通过实际保存结果核验',5.65)])
evpage('附录B  问题2地理对齐运行',[
 ('evidence/user_stage2_geography_verified_20261114/screenshot_2.png','问题2核心代码8 12项对齐及528对城市的时间地理分析',2.8),
 ('evidence/user_stage2_geography_verified_20261114/screenshot_3.png','问题2核心代码9 复核来源及地理评分',2.4)])
evpage('附录B  问题2地理对齐输出',[
 ('evidence/user_stage2_geography_verified_20261114/screenshot_4.png','12项地理评分及时间相对较高和较低的城市对',5.7)])
evpage('附录B  问题3执行与验收代码',[
 ('evidence/user_stage3_verified_20261114/screenshot_2.png','问题3核心代码2 执行三种聚类及参数对照',1.6),
 ('evidence/user_stage3_verified_20261114/screenshot_3.png','问题3核心代码3 复核标签和评分并汇总稳定性',3.7)],'逐次198行进度按本人要求不另截图；保留实际代码、下一页验收输出及全部逐次保存文件。')
evpage('附录B  问题3聚类实际验收输出',[
 ('evidence/user_stage3_verified_20261114/screenshot_4.png','198次运行 102个代表划分 哈希及评分复现 PAM局部最优核验',5.9)])

portrait=doc.add_section(WD_SECTION_START.NEW_PAGE);portrait.orientation=WD_ORIENT.PORTRAIT;portrait.page_width=Cm(21);portrait.page_height=Cm(29.7)
portrait.left_margin=Cm(2.3);portrait.right_margin=Cm(2.3);portrait.top_margin=Cm(2.1);portrait.bottom_margin=Cm(2.1)
portrait.header_distance=Cm(.8);portrait.footer_distance=Cm(.8)
doc.add_heading('附录C  AI使用范围与提示词原文',1)
para('工具为Codex desktop，精确模型与产品版本未提供，故不推断。AI承担协议与程序草拟、调试协助、保存结果核验、R绘图、官方资料查找及文本排版；Python课程模型由本人逐阶段在pda312运行并回传真实截图。图形使用r-academic-plots配套辅助与统一风格，私有原书图库不可用，未宣称照搬其现成图。')
para('可确认的本人操作包括实际运行、截图回传、授权安装UMAP、同意澳门假设及独立补充数据版本、确定报告取舍和提交日期，以及审阅分析说明后同意构建。未独立记录的逐行手工修改或理论推导不能在报告中冒称已完成。本人仍须对方法理解和最终解释负责，运行成功不等于自动理解。')
para('原始任务提示完整保留如下。原文包含分阶段的操作约定，它用于说明AI辅助范围；正文最终数据与方法以本次实际执行和后续明确确认的口径为准。后续关键指令包括“在构建文件的时候补数据断网检查可以不用说明只用呈现最终数据就好”“核心代码五的结果你应该有太多了我就不截图了”“核心代码二的结果太多了我没截图”及“没什么问题继续吧”。')
prompt=(P/'evidence/user_request_original.txt').read_text(encoding='utf-8-sig')
for line in prompt.splitlines():
    if not line.strip():continue
    line=re.sub(r'^#{1,6}\s*','',line);line=line.replace('**','').replace('`','')
    pp=para(line,True);pp.paragraph_format.line_spacing=1.18;pp.paragraph_format.space_after=Pt(3)

doc.core_properties.title='中国省级行政区核心城市铁路网络 降维可视化与聚类分析'
doc.core_properties.author='刘阳';doc.core_properties.subject='人工智能与机器学习 第二次作业'
doc.core_properties.keywords='铁路时刻表,MDS,t-SNE,UMAP,HAC,PAM,DBSCAN'
# Place authentic code/output evidence inside each problem, as required by the
# supplied course document. Keep landscape pages as three local section groups.
elements=list(doc.element.body)
def ptext(e): return ''.join(t.text or '' for t in e.iter(qn('w:t')))
first_ev=next(i for i,e in enumerate(elements) if ptext(e).startswith('附录B  问题1最终矩阵构建'))
first_ai=next(i for i,e in enumerate(elements) if ptext(e).startswith('附录C  AI使用范围'))
portrait_proto=deepcopy(doc.sections[1]._sectPr)
land_proto=deepcopy(doc.sections[2]._sectPr)
# Boundary paragraphs generated by add_section have no text and contain sectPr.
ev_elements=elements[first_ev:first_ai]
if ev_elements and ev_elements[-1].xpath('./w:pPr/w:sectPr'):ev_elements=ev_elements[:-1]
groups={1:[],2:[],3:[]};current=1
for e in ev_elements:
    txt=ptext(e)
    if txt.startswith('附录B  问题2'):current=2
    elif txt.startswith('附录B  问题3'):current=3
    groups[current].append(e)
for e in elements[first_ev-1:first_ai]:
    if e.getparent() is not None:e.getparent().remove(e)
def boundary(proto,reset=False):
    el=OxmlElement('w:p');pp=OxmlElement('w:pPr');sp=deepcopy(proto)
    pg=sp.find(qn('w:pgNumType'))
    if pg is not None and not reset:pg.attrib.pop(qn('w:start'),None)
    typ=sp.find(qn('w:type'))
    if typ is None:typ=OxmlElement('w:type');sp.insert(0,typ)
    typ.set(qn('w:val'),'nextPage');pp.append(sp);el.append(pp);return el
targets={
 1:'使用Codex辅助确定数据协议',
 2:'Codex辅助编写预计算接口',
 3:'Codex辅助生成聚类、评分'}
for problem,needle in targets.items():
    anchor=next(e for e in doc.element.body if ptext(e).startswith(needle))
    resume=anchor.getnext()
    pieces=[boundary(portrait_proto,reset=problem==1),*groups[problem],boundary(land_proto)]
    for e in pieces:anchor.addnext(e);anchor=e
    # The following explicit break is redundant after a next-page section break.
    if resume is not None:
        if resume.tag==qn('w:p') and list(resume.iter(qn('w:br'))):
            after=resume.getnext();resume.getparent().remove(resume);resume=after
        if resume is not None:
            for bb in resume.xpath('./w:pPr/w:pageBreakBefore'):bb.getparent().remove(bb)
    for e in groups[problem]:
        for t in e.iter(qn('w:t')):
            if t.text:t.text=t.text.replace('附录B  问题', '问题')
    first=groups[problem][0]
    for bb in first.xpath('./w:pPr/w:pageBreakBefore'):bb.getparent().remove(bb)
    if problem==3:
        runtime=[]
        for alg in ['HAC_average','PAM','DBSCAN']:
            vals=[float(r['seconds']) for r in clum if r['algorithm']==alg]
            runtime.append(f'{alg}中位数{statistics.median(vals):.4f}秒（范围{min(vals):.4f}至{max(vals):.4f}秒）')
        runtime_text='本次逐次聚类耗时：'+'；'.join(runtime)+'。这些是本机33或34节点、不同表示和配置的实际计时，不含采集、降维和绘图；不能作为算法的一般速度排名。PAM均在100次交换上限内停止，且逐次验证单交换无进一步改进；HAC为有限层级构建，DBSCAN为有限密度扩展，不将二者称为迭代目标函数收敛。'
        # Add to the stability discussion before its evidence group.
        runtime_par=doc.add_paragraph(runtime_text);anchor_for_runtime=next(e for e in doc.element.body if ptext(e).startswith('全部结果保存176项'))
        anchor_for_runtime.addprevious(runtime_par._p)
# Prompt appendix is now B; no empty evidence appendix remains.
for pe in doc.element.body.iter(qn('w:p')):
    for tt in pe.iter(qn('w:t')):
        if tt.text:tt.text=tt.text.replace('附录C','附录B').replace('附录D','附录B')
    if ptext(pe).startswith('附录B  AI使用范围'):
        pp=pe.get_or_add_pPr();bb=OxmlElement('w:pageBreakBefore');pp.append(bb)
# Remove inherited character-based indentation in styles as well as paragraphs.
for name in ['Normal','Title','Heading 1','Heading 2','Heading 3','Caption']:
    style=doc.styles[name]
    for ind in style.element.xpath('./w:pPr/w:ind'):
        for attr in ['firstLineChars','leftChars','rightChars']:ind.attrib.pop(qn('w:'+attr),None)
    for kern in style.element.xpath('./w:rPr/w:kern'):kern.getparent().remove(kern)
# The retained source uses a non-English default paragraph style. Apply our body
# roles explicitly, avoiding its grid snapping and inherited character indents.
body_started=False
for element in doc.element.body:
    if element.tag==qn('w:p') and ''.join(element.itertext()).startswith('研究概述'):body_started=True
    if not body_started:continue
    ps=[element] if element.tag==qn('w:p') else list(element.iter(qn('w:p')))
    for pe in ps:
        pr=pe.find(qn('w:pPr'))
        if pr is None:pr=OxmlElement('w:pPr');pe.insert(0,pr)
        style=pr.find(qn('w:pStyle'))
        if style is None:
            style=OxmlElement('w:pStyle');style.set(qn('w:val'),doc.styles['Normal'].style_id);pr.insert(0,style)
        snap=OxmlElement('w:snapToGrid');snap.set(qn('w:val'),'0');pr.append(snap)
        ind=pr.find(qn('w:ind'))
        if ind is not None:
            for attr in ['firstLineChars','leftChars','rightChars']:ind.attrib.pop(qn('w:'+attr),None)
        # Body references are explicit; numbering follows the actual insertion order.
        for tt in pe.iter(qn('w:t')):
            if tt.text:
                tt.text=tt.text.replace('附录D','附录C')
                for src,dst in [
                    ('主方案33节点的1056个有向','图1所示主方案33节点的1056个有向'),
                    ('主方案α=5时，仅66个','图4中主方案α=5时，仅66个'),
                    ('34节点全图外部stress约','图6与图7对照表明，34节点全图外部stress约'),
                    ('33节点t-SNE的perplexity从','图10中33节点t-SNE的perplexity从'),
                    ('34节点非度量MDS全图','图16中34节点非度量MDS全图'),
                    ('独立33节点t-SNE的投影','表5及图20表明，独立33节点t-SNE的投影'),
                    ('33节点HAC在k=4时','图21至图23及表7中，33节点HAC在k=4时'),
                    ('UMAP33上的DBSCAN二维轮廓','图27与表8中，UMAP33上的DBSCAN二维轮廓'),
                    ('主方案海口至澳门2793分钟','表9中的主方案海口至澳门2793分钟')]:tt.text=tt.text.replace(src,dst)
# Replace break-only paragraphs with break-before on the following heading. A
# break paragraph that spills after a full page would otherwise create a blank.
for pe in list(doc.element.body):
    if pe.tag!=qn('w:p') or list(pe.iter(qn('w:t'))) or list(pe.iter(qn('w:drawing'))):continue
    br=[b for b in pe.iter(qn('w:br')) if b.get(qn('w:type'))=='page']
    if br:
        nxt=pe.getnext()
        if nxt is not None and nxt.tag==qn('w:p'):
            pr=nxt.find(qn('w:pPr'))
            if pr is None:pr=OxmlElement('w:pPr');nxt.insert(0,pr)
            bb=OxmlElement('w:pageBreakBefore');pr.append(bb);pe.getparent().remove(pe)
for section in list(doc.sections)[1:]:
    grid=section._sectPr.find(qn('w:docGrid'))
    if grid is not None:grid.set(qn('w:type'),'default')
for section in list(doc.sections)[2:]:
    pg=section._sectPr.find(qn('w:pgNumType'))
    if pg is not None:pg.attrib.pop(qn('w:start'),None)
doc.save(FINAL)
with zipfile.ZipFile(FINAL) as z:
    for n,sha in source_media.items():assert hashlib.sha256(z.read(n)).hexdigest()==sha
    assert z.testzip() is None
assert digest(REF)=='9cbc9850a16f804c08dce1e3f616aa5e0cfd68a70c82a886236fd2247c197853'
manifest={'output':str(FINAL),'sha256':digest(FINAL),'created_at':datetime.now().isoformat(),'figures':fig_n,'tables':table_n,'evidence_images':evidence_n,'source_cover_sha256':digest(REF),'source_media_preserved':True,'body_page_sections':page_titles,'assets':asset_records,'authorization':'2026-11-14 用户回复 没什么问题继续吧','render_and_visual_qa':'pending'}
(OUT/'report_build_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'output':str(FINAL),'figures':fig_n,'tables':table_n,'evidence_images':evidence_n},ensure_ascii=False))
