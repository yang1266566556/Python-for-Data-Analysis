from pathlib import Path
from copy import deepcopy
import re,json,hashlib
import pandas as pd
from PIL import Image
from lxml import etree
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION_START,WD_ORIENT
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

# 目录按仓库内相对位置推导：build/ -> 第一次作业目录 -> reports/ -> 仓库根
W=Path(__file__).resolve().parent
REPO=W.parents[2]
P=REPO/'notebooks/imbalanced_classification'
OUT=W.parent/'刘阳_有监督不平衡分类作业报告_审阅版.docx'
doc=Document(W/'封面原始副本.docx')

def template_sha256():
    """原模板可能已不在仓库内；缺失时沿用 build_manifest.json 记录的 SHA256。"""
    template=W.parent/'作业报告模板.doc'
    if template.exists():
        return hashlib.sha256(template.read_bytes()).hexdigest()
    recorded=json.loads((W/'build_manifest.json').read_text(encoding='utf-8')).get('source_template_sha256')
    if not recorded:
        raise FileNotFoundError(f'缺少原模板 {template}，且 build_manifest.json 无记录')
    return recorded

manifest={'source_template_sha256':template_sha256(),'screenshots':[],'figures':[],'tables':[]}

def font_style(style,cn='宋体',size=11,bold=False):
    style.font.name='Times New Roman';style.font.size=Pt(size);style.font.bold=bold;style.font.color.rgb=RGBColor(0,0,0)
    style.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),cn)
    fmt=style.paragraph_format;fmt.space_after=Pt(6);fmt.line_spacing=1.25
    fmt.widow_control=True
    snap=OxmlElement('w:snapToGrid');snap.set(qn('w:val'),'0');style.element.get_or_add_pPr().append(snap)

for name,cn,size,bold in [('ReportBody','宋体',11,False),('ReportCaption','宋体',10,False),('ReportSmall','宋体',9.5,False),('ReportAI','宋体',10,False),('ReportTable','宋体',9.5,False)]:
    if name not in doc.styles:doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
    font_style(doc.styles[name],cn,size,bold)
doc.styles['ReportBody'].paragraph_format.first_line_indent=Pt(22)
for name,size in [('Heading 1',16),('Heading 2',12)]:
    if name not in doc.styles:doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
    font_style(doc.styles[name],'黑体',size,True)
    outline=OxmlElement('w:outlineLvl');outline.set(qn('w:val'),str(int(name[-1])-1));doc.styles[name].element.get_or_add_pPr().append(outline)
    doc.styles[name].paragraph_format.keep_with_next=True
    doc.styles[name].paragraph_format.space_before=Pt(10)
    doc.styles[name].paragraph_format.space_after=Pt(12)
    doc.styles[name].paragraph_format.first_line_indent=Pt(0)
doc.styles['ReportTable'].paragraph_format.line_spacing=1.15
doc.styles['ReportTable'].paragraph_format.space_after=Pt(1)
doc.styles['ReportTable'].paragraph_format.space_before=Pt(1)
doc.styles['ReportCaption'].paragraph_format.keep_with_next=True
doc.styles['ReportCaption'].paragraph_format.space_before=Pt(8)
doc.styles['ReportCaption'].paragraph_format.space_after=Pt(5)
doc.styles['ReportSmall'].paragraph_format.line_spacing=1.2
doc.styles['ReportAI'].paragraph_format.line_spacing=1.2

# Preserve the original cover's content box, image and typography while centering it on A4.
cover=doc.sections[0];dw=Cm(21)-cover.page_width;dh=Cm(29.7)-cover.page_height
cover.left_margin+=dw//2;cover.right_margin+=dw-dw//2
cover.top_margin+=dh//2;cover.bottom_margin+=dh-dh//2
cover.page_width=Cm(21);cover.page_height=Cm(29.7)
body=doc.sections[1]
body.page_width=Cm(21);body.page_height=Cm(29.7)
body.top_margin=Cm(1.8);body.bottom_margin=Cm(1.8);body.left_margin=Cm(2);body.right_margin=Cm(2)
body.header_distance=Cm(.8);body.footer_distance=Cm(.8)
body.start_type=WD_SECTION_START.NEW_PAGE
for grid in list(body._sectPr.findall(qn('w:docGrid'))):body._sectPr.remove(grid)
body.footer.is_linked_to_previous=False;body.header.is_linked_to_previous=False
for p in body.footer.paragraphs:p.clear()
f=body.footer.paragraphs[0];f.alignment=WD_ALIGN_PARAGRAPH.CENTER
f.style=doc.styles['ReportSmall']
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');f._p.append(fld)
pg=OxmlElement('w:pgNumType');pg.set(qn('w:start'),'1');body._sectPr.append(pg)
orientation='portrait'

def new_section(orient='portrait'):
    global orientation
    sec=doc.add_section(WD_SECTION_START.NEW_PAGE)
    sec.orientation=WD_ORIENT.LANDSCAPE if orient=='landscape' else WD_ORIENT.PORTRAIT
    sec.page_width=Cm(29.7 if orient=='landscape' else 21)
    sec.page_height=Cm(21 if orient=='landscape' else 29.7)
    sec.left_margin=sec.right_margin=Cm(2)
    sec.top_margin=sec.bottom_margin=Cm(1.6 if orient=='landscape' else 1.8)
    sec.header_distance=sec.footer_distance=Cm(.8)
    for node in list(sec._sectPr.findall(qn('w:pgNumType'))):sec._sectPr.remove(node)
    sec.footer.is_linked_to_previous=True
    orientation=orient

def nextpage(orient='portrait'):
    if orientation!=orient:new_section(orient)
    else:doc.add_page_break()

def math_run(text):
    r=OxmlElement('m:r');t=OxmlElement('m:t');t.text=text;r.append(t);return r
def equation(latex):
    latex=latex.replace('\\ne','≠').replace('\\times','×').replace('\\sum','∑').replace('\\approx','≈').replace('\\ldots','…').replace('\\%','%')
    om=OxmlElement('m:oMath')
    # These exact table formulae use native stacked fractions.
    fractions={'p/K':('p','K'),'1/K':('1','K'),'2p/[K(1+p)]':('2p','K(1+p)'),'2p^2/(1+p)':('2p^2','1+p')}
    def nodes(text):
        out=[];pos=0
        for m in re.finditer(r'([A-Za-z]+)([_^])(?:\{([^}]+)\}|([A-Za-z0-9]+))',text):
            if m.start()>pos:out.append(math_run(text[pos:m.start()]))
            s=OxmlElement('m:sSub' if m[2]=='_' else 'm:sSup');e=OxmlElement('m:e');e.append(math_run(m[1]));s.append(e)
            part=OxmlElement('m:sub' if m[2]=='_' else 'm:sup');part.append(math_run(m[3] or m[4]));s.append(part);out.append(s);pos=m.end()
        if pos<len(text):out.append(math_run(text[pos:]))
        return out
    if latex in fractions:
        num,den=fractions[latex];frac=OxmlElement('m:f')
        for tag,val in [('m:num',num),('m:den',den)]:
            el=OxmlElement(tag)
            for n in nodes(val):el.append(n)
            frac.append(el)
        om.append(frac)
    else:
        for n in nodes(latex):om.append(n)
    return om

def text_runs(p,text):
    for token in re.split(r'(\$[^$]+\$)',text):
        if token.startswith('$') and token.endswith('$'):p._p.append(equation(token[1:-1]))
        else:p.add_run(token.replace('`','').replace('**',''))
    return p

def para(text,style='ReportBody'):
    p=doc.add_paragraph(style=style);text_runs(p,text);return p
def heading(text,level=1):return doc.add_paragraph(text,style=f'Heading {level}')
def caption(text):return para(text,'ReportCaption')

table_no={i:0 for i in range(1,10)}
def table(q,title,headers,rows,widths=None):
    table_no[q]+=1;label=f'表{q}-{table_no[q]} {title}'
    caption(label);manifest['tables'].append({'label':label,'rows':len(rows)})
    t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    total=17 if orientation=='portrait' else 25.7
    widths=widths or [total/len(headers)]*len(headers)
    for col,w in zip(t.columns,widths):col.width=Cm(w)
    for ri,values in enumerate([headers]+list(rows)):
        row=t.rows[0] if ri==0 else t.add_row()
        trpr=row._tr.get_or_add_trPr();cant=OxmlElement('w:cantSplit');trpr.append(cant)
        if ri==0:
            repeat=OxmlElement('w:tblHeader');trpr.append(repeat)
        for cell,w,value in zip(row.cells,widths,values):
            cell.width=Cm(w);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cp=cell._tc.get_or_add_tcPr();shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E7EDF3' if ri==0 else ('F7F9FB' if ri%2==0 else 'FFFFFF'));cp.append(shade)
            margins=OxmlElement('w:tcMar')
            for side in ['top','bottom','left','right']:
                e=OxmlElement('w:'+side);e.set(qn('w:w'),'65' if side in ['top','bottom'] else '80');e.set(qn('w:type'),'dxa');margins.append(e)
            cp.append(margins)
            borders=OxmlElement('w:tcBorders')
            for side in ['top','bottom','left','right']:
                e=OxmlElement('w:'+side);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'3');e.set(qn('w:color'),'CBD3DC');borders.append(e)
            cp.append(borders)
            p=cell.paragraphs[0];p.style=doc.styles['ReportTable'];p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next=ri<len(rows)
            text_runs(p,str(value))
            if ri==0:
                for run in p.runs:run.bold=True
    doc.add_paragraph(style='ReportSmall').paragraph_format.space_after=Pt(2)

def image_block(path,label,kind,maxw=17,maxh=22):
    path=Path(path);im=Image.open(path);w,h=im.size
    scale=min(maxw/w,maxh/h);width=w*scale
    caption(label)
    p=doc.add_paragraph(style='ReportSmall');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent=Pt(0)
    p.paragraph_format.left_indent=Pt(0);p.paragraph_format.right_indent=Pt(0)
    p.paragraph_format.space_after=Pt(6);p.paragraph_format.line_spacing=1
    shape=p.add_run().add_picture(str(path),width=Cm(width))
    shape._inline.docPr.set('descr',label)
    manifest[kind].append({'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'label':label})

source_names={1:'问题1_分析与结论.md',2:'问题2_推导与分析.md',3:'问题3_分析与结论.md',4:'问题4_分析与结论.md',5:'问题5_分析与结论.md',6:'问题6_极端参数分析.md',7:'问题7_分析与结论.md',8:'问题8_分析与结论.md',9:'问题9_过拟合与欠拟合分析.md'}
titles={1:'不平衡数据集与类别分布',2:'常数预测与评价指标推导',3:'默认分类器比较',4:'标准化与预测质量及效率',5:'关键参数与交叉验证',6:'极端参数下的模型行为',7:'类别权重与不平衡处理',8:'gamma与欠拟合及过拟合',9:'各分类器的拟合风险与数据条件'}

def analysis(q):
    raw=(P/source_names[q]).read_text(encoding='utf-8')
    lines=raw.splitlines();i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line or line.startswith('#'):i+=1;continue
        if line.startswith('|'):
            block=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                block.append([v.strip() for v in lines[i].strip().strip('|').split('|')]);i+=1
            names={2:['三种平均方式的理论公式','逐类理论代入值与实际输出','三种平均指标的实际数值'],3:['默认模型测试集表现'],4:['标准化前后的总体指标与平均耗时']}
            title=names.get(q,['实验结果'])
            table(q,title[min(table_no[q],len(title)-1)],block[0],block[2:]);continue
        if line.startswith(('数据来源：','图2-1路径：','文档排版：','排版材料：','排版方式：','图表来源：','数据来源：q8','AI使用记录：')):i+=1;continue
        if q in [6,9] and line.startswith('本题以理论分析为主'):
            line=('本题以理论分析为主，无新增核心代码，引用问题5的参数曲线和问题3、4的实验记录。以下区分算法机制与有限参数扫描的实测证据，未重复测量的速度变化仅作机制解释。' if q==6 else '本题以理论分析为主，无新增核心代码，结合问题4、5、7、8的实验讨论四类分类器的拟合风险。样本规模、噪声水平和类别分布未分别开展控制实验，其影响应作为机制解释理解。')
        if line.startswith('引用材料：'):
            line='本题引用图4-1、图5-1至图5-4、图7-1至图7-2及图8-1至图8-2，对应核心代码与原始输出见相应题目。'
        line=re.sub(r'^\*\*[^*]+\*\*\s*','',line)
        line=line.replace('本次建议配置已生成','本次配置已生成')
        line=line.replace('实际配置、全部预测、逐类指标及警告记录保存在q3_runs/20261021_111602_87b2fd。助手已重新从保存的预测计算指标并核对混淆矩阵，均一致；','保存的预测、逐类指标和混淆矩阵核验一致；')
        line=line.replace('原始数据位于q5_runs/20261021_124751_b53362，完整可编辑表格见《问题5_完整结果表.md》，','完整参数结果见本题结果表，')
        line=re.sub(r'数据保存在q4_runs/20261021_122610_cb3b24。','',line)
        line=re.sub(r'本节使用第一题学生运行目录 `[^`]+` 中的真实数据与固定划分。','本节使用第一题的真实数据与固定划分。',line)
        line=line.replace('并已与学生第二题运行目录q2_runs/20261020_222308_143f6b中的逐类指标、平均指标和预测记录核验一致','并已与第二题实际输出的逐类指标、平均指标和预测记录核验一致')
        para(line);i+=1

figures={
1:[('runs/20261020_221259_7f297c/figures/q1_train_distribution.png','图1-1 训练集类别分布')],
2:[('q2_theory_from_q1/q2_constant_metrics.png','图2-1 常数预测的指标对比')],
3:[('q3_runs/20261021_111602_87b2fd/figures/q3_overall.png','图3-1 默认模型总体指标'),('q3_runs/20261021_111602_87b2fd/figures/q3_per_class.png','图3-2 默认模型逐类表现')],
4:[('q4_runs/20261021_122610_cb3b24/figures/q4_quality.png','图4-1 标准化前后预测质量'),('q4_runs/20261021_122610_cb3b24/figures/q4_timing.png','图4-2 标准化前后的训练与预测耗时')],
5:[(f'q5_runs/20261021_124751_b53362/figures/q5_{name}.png',f'图5-{i} {title}的参数影响') for i,(name,title) in enumerate([('lr','逻辑回归'),('tree','决策树'),('knn','KNN'),('svc','SVC')],1)],
7:[('q7_runs/20261021_130908_69c906/figures/q7_overall.png','图7-1 类别权重对总体指标的影响'),('q7_runs/20261021_130908_69c906/figures/q7_per_class.png','图7-2 类别权重对逐类Recall与F1的影响')],
8:[('q8_runs/20261021_132220_50e07c/figures/q8_train_test.png','图8-1 完整训练集与测试集macro-F1'),('q8_runs/20261021_132220_50e07c/figures/q8_validation.png','图8-2 训练内部验证与拟合程度')]}
orders={
1:['e931b9f7','395c6996','0f53df0d','25b05194','033d7232'],2:['9b46be6e','3d1215a0'],3:['f63373bf','a96b7746','ceb18c0e','b24ab0ac'],
4:['57a134c3','afa3a8e0','ae222706','7d044b88','2ef0eae8','c9801885','768b9fed'],
5:['d814c65f','0edf29ec','e1b86156','f4cbf291','33748151','9cebdeef','cd534383'],
7:['7efe1a43','f259c6b4','aecda910','07f1f11a','7d5571c4','596f5cd8','b456164d','80b60b7c'],
8:['f4db75f3','a237ed4c','ce2c1818','bf0eaa0a']}
descriptions={
1:['数据生成参数','固定数据与分层划分','类别统计及五折分布','首次导出报错记录（后已修复）','导出修复成功记录'],
2:['常数预测核心代码及逐类输出','平均指标计算与输出'],
3:['默认分类器配置','拟合及预测核心代码','总体评价与运行状态','逐类评价结果'],
4:['标准化对照配置','measure_once计时函数','执行与计时核心代码','正式运行记录（前27条）','正式运行记录（后13条）','结果汇总与变化计算代码','总体指标与耗时汇总结果'],
5:['参数范围及固定设置','参数扫描方案输出','单候选五折拟合与评价','参数扫描执行','47个候选的执行记录','参数选择与统计核心代码','折内推荐输出'],
7:['类别权重与少数类组定义','fit_and_predict拟合及权重核验函数','五折验证与差值计算完整补图','原五折验证及差值输出（完整代码见前图）','完整训练集拟合及测试评价','总体与逐类测试指标','少数类分组比较代码','逐类差值与分组结果'],
8:['仅凭验证选择gamma及结果','完整训练与测试曲线核心代码','七个参数的实际训练及测试得分','验证证据合并与泛化差距']}

def screenshots(q):
    files=list((P/f'materials/q{q}').rglob('*.png'))
    for i,key in enumerate(orders.get(q,[]),1):
        path=next(f for f in files if key in f.name);w,h=Image.open(path).size
        orient='landscape' if w>=950 and w/h>1.3 else 'portrait'
        if i==1:nextpage(orient)
        elif orient!=orientation:new_section(orient)
        maxw=25.3 if orient=='landscape' else min(17,w/37.8)
        maxh=16 if orient=='landscape' else (17 if i==len(orders[q]) else 22.8)
        image_block(path,f'截图{q}-{i} {descriptions[q][i-1]}','screenshots',maxw=maxw,maxh=maxh)

def extra_tables(q):
    if q==1:
        d=pd.read_csv(P/'runs/20261020_221259_7f297c/results/class_distribution.csv')
        tr=d.query("split == 'train'").set_index('class_label');te=d.query("split == 'test'").set_index('class_label')
        table(q,'实际类别计数与训练占比',['类别','训练样本数','训练占比','测试样本数'],[[i,int(tr.loc[i,'count']),f"{tr.loc[i,'proportion']:.2%}",int(te.loc[i,'count'])] for i in range(10)])
    if q==5:
        s=pd.read_csv(P/'q5_runs/20261021_124751_b53362/q5_summary.csv',keep_default_na=False)
        sels=json.loads((P/'q5_runs/20261021_124751_b53362/q5_selections.json').read_text(encoding='utf-8'))
        for scan,g in s.groupby('scan_id',sort=False):
            model={'LogisticRegression':'逻辑回归','DecisionTree':'决策树','KNN':'KNN','SVC':'SVC'}[g.iloc[0]['model']]
            rows=[]
            for _,r in g.iterrows():
                val='1/24' if scan=='svc_gamma' and r.candidate_index==3 else str(r.value_label)
                rows.append([val]+[f"{r[m+'_mean']:.6f} ± {r[m+'_std']:.6f}" for m in ['train_macro_f1','validation_macro_f1','validation_accuracy']])
            table(q,f'{model} {g.iloc[0]["parameter"]}扫描的五折得分',['参数值','训练macro-F1','验证macro-F1','验证Accuracy'],rows,[2.3,4.9,4.9,4.9])
        rows=[]
        for s in sels:
            val='1/24' if s['scan_id']=='svc_gamma' else str(s['selected_value'])
            rows.append([{'LogisticRegression':'逻辑回归','DecisionTree':'决策树','KNN':'KNN','SVC':'SVC'}[s['model']],s['parameter'],val,f"{s['validation_macro_f1_mean']:.6f}"])
        table(q,'各单参数扫描的推荐值',['模型','参数','推荐值','验证macro-F1'],rows,[3,6,3,5])
    if q==7:
        root=P/'q7_runs/20261021_130908_69c906'
        cv=pd.read_csv(root/'q7_cv_summary.csv');te=pd.read_csv(root/'q7_test_summary.csv').set_index('strategy')
        rows=[]
        for _,r in cv.iterrows():rows.append([r.strategy,f'{r.accuracy_mean:.6f} ± {r.accuracy_std:.6f}',f'{r.macro_f1_mean:.6f} ± {r.macro_f1_std:.6f}',f'{te.loc[r.strategy,"accuracy"]:.6f}',f'{te.loc[r.strategy,"macro_f1"]:.6f}'])
        table(q,'类别权重的验证与测试总体指标',['策略','验证Accuracy','验证macro-F1','测试Accuracy','测试macro-F1'],rows,[2,4.3,4.3,3.2,3.2])
        pc=pd.read_csv(root/'q7_per_class.csv').set_index(['strategy','class_label'])
        table(q,'逐类Recall及F1对比',['类别','原始Recall','加权Recall','原始F1','加权F1'],[[i]+[f'{pc.loc[(name,i),metric]:.6f}' for metric in ['recall','f1'] for name in ['none','balanced']] for i in range(10)])
        g=pd.read_csv(root/'q7_group_summary.csv')
        table(q,'少数类及多数类分组表现',['策略/组别','样本数','平均Recall','平均F1','组内Accuracy'],[[r.strategy+('/少数五类' if r.group=='minority_5' else '/类别0'),r.test_support,f'{r.mean_class_recall:.6f}',f'{r.mean_class_f1:.6f}',f'{r.group_accuracy:.6f}'] for r in g.itertuples()],[4.6,2,3.4,3.4,3.6])
    if q==8:
        s=pd.read_csv(P/'q8_runs/20261021_132220_50e07c/q8_comparison.csv')
        rows=[]
        for r in s.itertuples():rows.append(['1/24' if r.candidate_index==3 else f'{r.gamma:g}',f'{r.train_macro_f1:.6f}',f'{r.test_macro_f1:.6f}',f'{r.validation_macro_f1_mean:.6f} ± {r.validation_macro_f1_std:.6f}',f'{r.train_test_gap:.6f}'])
        table(q,'完整训练、测试与内部验证macro-F1',['gamma','完整训练','固定测试','五折验证均值±标准差','训练−测试差距'],rows,[2,3,3,5.5,3.5])

original=(P/'request_original.txt').read_text(encoding='utf-8')
question_prompts={int(n):text for n,text in re.findall(r'问题(\d)：([^\n]+)',original)}
user_prompts={1:'尚未开始，先做初始化和问题1',2:'继续第二题',3:'继续第三题我发给你每个题的截图之后没什么问题你就自己继续下一题的',4:'第四题的截图',5:'核心代码4的结果太多了需要我一个个截图吗还是你可以直接帮我做成表格写入',6:'本题依据已授权的逐题推进流程，未收到独立新增提示。',7:'第七题的截图',8:'第八题截图',9:'本题依据已授权的逐题推进流程，未收到独立新增提示。'}
def ai_record(q):
    start=len(doc.paragraphs)
    para('AI使用记录','ReportCaption')
    para('工具：OpenAI Codex（GPT-6家族，精确模型版本未知）。'+('图表由r-academic-plots技能根据真实结果生成。' if q not in [6,9] else '本题为理论机制与既有实验的对照分析，无新增模型训练。'),'ReportAI')
    para('题目提示原文：“问题'+str(q)+'：'+question_prompts[q]+'”','ReportAI')
    if q in [6,9]:para(user_prompts[q],'ReportAI')
    else:para('阶段提示原文：“'+user_prompts[q]+'”。共同实验协议及后续补充要求见附录。','ReportAI')
    contribution=('AI提供理论推导、证据对应与分析草稿。' if q in [2,6,9] else 'AI提供Python代码、结果核验、图表及分析草稿。')
    state='实际运行：学生已运行相关代码并提供原始截图，保存结果已与预测或计数核对。' if q not in [6,9] else '验证：分析中数值已与对应实验结果核对，未开展新的样本量、噪声或联合参数实验。'
    para(contribution+state+'个人修改与理解：尚未收到逐题文字说明，审阅时据实补充。','ReportAI')
    for p in doc.paragraphs[start:-1]:p.paragraph_format.keep_with_next=True

# Contents in the original second (blank) section.
toc_title=doc.add_paragraph('目 录',style='Heading 1')
# Exclude contents heading itself from the TOC.
toc_title.style=doc.styles['ReportCaption'];toc_title.runs[0].font.size=Pt(18);toc_title.runs[0].bold=True
p=doc.add_paragraph();fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'TOC \\o "1-1" \\h \\z \\u');p._p.append(fld)
para('统一实验说明','ReportCaption')
para('本报告基于同一份10类不平衡合成数据，按问题1—9完成数据统计、常数基线、四模型对照、标准化、单参数验证、类别权重及拟合程度分析。总体评价同时使用Accuracy与macro-F1；训练内部五折验证负责选参，测试集用于预定展示。默认模型中SVC总体得分最高；类别加权提升macro-F1并牺牲部分Accuracy，过大的gamma则导致明显泛化失败。')
para('运行环境为Python 3.12.13、scikit-learn 1.9.0及pda312内核。数据、划分、五折与模型随机种子分别为1637、20261020、20261021、20261022。训练/测试比例75%/25%，全部指标覆盖标签0—9，zero_division=0。')

for q in range(1,10):
    nextpage('portrait');heading(f'问题{q} {titles[q]}')
    if q==1:
        para('make_classification设置：n_samples=4800，n_features=24，n_informative=14，n_redundant=6，n_repeated=0，n_classes=10，n_clusters_per_class=2，class_sep=1.2，flip_y=0.015。类别权重依次为0.32、0.19、0.13、0.095、0.075、0.06、0.045、0.035、0.03、0.02；shift=0、scale=1、shuffle=True、hypercube=True。')
    analysis(q)
    extra_tables(q)
    for path,label in figures.get(q,[]):
        image_block(P/path,label,'figures',maxh=22.4)
    screenshots(q)
    if orientation!='portrait':new_section('portrait')
    ai_record(q)

nextpage('portrait');heading('附录 共同提示词与材料来源')
para('以下为协作过程中的共同输入记录；各题题目原文已列于对应AI使用记录。后续补充要求用于确定实际协作与交付方式。','ReportSmall')
for t in ['代码给我就好我会自己运行','我不需要r语言代码你只用skill最好帮我生成图片就好，以及分析部分我需要你帮我直接给出分析和结论后续问题也一致','你没明白我的意思我发给你的代码截图也要出现在文件中，分析部分进一步分析部分合并不需要分很多段到时候在文档中你调整吧，后续的问题都是这个要求','继续第三题我发给你每个题的截图之后没什么问题你就自己继续下一题的','全部材料已发送了吧你帮我检查一下没有问题就开始按照先前的计划开始构建文档']:
    para('“'+t+'”','ReportSmall')
para('原始共同要求','ReportCaption')
common=original.split('统一实验协议：',1)[1]
for block in common.split('\n\n'):
    if block.strip():para(block.strip(),'ReportSmall')
para('实验来源标识','ReportCaption')
para('问题1：20261020_221259_7f297c；问题2：20261020_222308_143f6b；问题3：20261021_111602_87b2fd；问题4：20261021_122610_cb3b24；问题5：20261021_124751_b53362；问题7：20261021_130908_69c906；问题8：20261021_132220_50e07c。问题6与9引用对应实验。数据与划分SHA256：267db14403d8885a89d6396fa644614f8ec2a06e60a3c45ac35e508b6f6723d4。','ReportSmall')

settings=doc.settings.element;update=OxmlElement('w:updateFields');update.set(qn('w:val'),'true');settings.append(update)
doc.core_properties.title='有监督不平衡分类问题求解'
doc.core_properties.author='刘阳'
doc.core_properties.subject='人工智能与机器学习第一次作业'
doc.core_properties.keywords='不平衡分类,宏平均F1,交叉验证'
assert len(manifest['screenshots'])==37
assert len(manifest['figures'])==14
doc.save(OUT)
manifest['output']=str(OUT)
_template=W.parent/'作业报告模板.doc'
manifest['source_template_unchanged']=(hashlib.sha256(_template.read_bytes()).hexdigest()==manifest['source_template_sha256']) if _template.exists() else 'not_checked_template_absent'
(W/'build_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print('Saved',OUT,'screenshots',len(manifest['screenshots']),'figures',len(manifest['figures']),'tables',len(manifest['tables']))
