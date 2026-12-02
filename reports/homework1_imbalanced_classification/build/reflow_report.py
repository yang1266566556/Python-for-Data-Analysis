from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from shutil import copy2
from datetime import datetime
from lxml import etree as E
import json, hashlib, re, copy

ROOT=Path(__file__).parent
SOURCE=ROOT.parent/'刘阳_有监督不平衡分类作业报告_审阅版.docx'
BACKUP=ROOT/'文本修改后排版备份.docx'
if not BACKUP.exists(): copy2(SOURCE,BACKUP)
OUTPUT=ROOT/'排版调整工作稿.docx'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing','a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
def q(n):return '{'+NS['w']+'}'+n
def prop(p,name,attrs=None):
    pp=p.find(q('pPr'))
    if pp is None:pp=E.Element(q('pPr'));p.insert(0,pp)
    e=pp.find(q(name))
    if e is None:e=E.SubElement(pp,q(name))
    if attrs:
        for k,v in attrs.items():e.set(q(k),str(v))
    return e
def text(p):return ''.join(p.xpath('.//w:t/text()',namespaces=NS))
with ZipFile(BACKUP) as z: data={n:z.read(n) for n in z.namelist()}
x=E.fromstring(data['word/document.xml']); body=x.find(q('body'))
# Keep the cover section and final body section; obsolete landscape sections are no longer needed.
section_ps=body.xpath('./w:p[w:pPr/w:sectPr]',namespaces=NS)
main_section=section_ps[1].find('w:pPr/w:sectPr',NS)
final_section=body.find(q('sectPr'))
for e in list(final_section):
    if E.QName(e).localname in ['headerReference','footerReference','pgNumType','titlePg']:final_section.remove(e)
for e in main_section:
    if E.QName(e).localname in ['headerReference','footerReference','pgNumType']:final_section.insert(0,copy.deepcopy(e))
for p in section_ps[1:]:
    sp=p.find('w:pPr/w:sectPr',NS);sp.getparent().remove(sp)
cover_end=section_ps[0]
in_body=False
for p in list(body):
    if p is cover_end:in_body=True;continue
    if not in_body or p.tag!=q('p'):continue
    txt=text(p)
    # Heading paragraphs carry intentional question starts; remove redundant manual breaks.
    for br in p.xpath('.//w:br[@w:type="page"]',namespaces=NS):br.getparent().remove(br)
    for br in p.xpath('.//w:lastRenderedPageBreak',namespaces=NS):br.getparent().remove(br)
    if re.match(r'^问题\s*[1-9]\s',txt) and p.find('w:pPr/w:pStyle',NS).get(q('val'))=='2':
        prop(p,'pageBreakBefore',{'val':'1' if txt.startswith(('问题1 ','问题9 ')) else '0'});prop(p,'keepNext',{'val':'1'})
    if not txt.strip() and not p.xpath('.//w:drawing|.//w:pict|.//w:fldChar|.//w:instrText|.//w:sectPr',namespaces=NS):
        body.remove(p);continue
    if re.match(r'^(截图|图|表)\d+-\d+',txt):
        prop(p,'keepNext',{'val':'1'});prop(p,'keepLines',{'val':'1'})
        prop(p,'spacing',{'before':100,'after':60})
    if p.xpath('.//wp:inline',namespaces=NS):
        prop(p,'keepNext',{'val':'0'});prop(p,'keepLines',{'val':'1'})
        prop(p,'pageBreakBefore',{'val':'0'});prop(p,'spacing',{'before':0,'after':80,'line':240,'lineRule':'auto'})
        prop(p,'ind',{'left':0,'right':0,'firstLine':0});prop(p,'jc',{'val':'center'})
        label=text(p.getprevious()) if p.getprevious() is not None else ''
        for inline in p.xpath('.//wp:inline',namespaces=NS):
            ext=inline.find('wp:extent',NS);w=int(ext.get('cx'));h=int(ext.get('cy'))
            # Data figures can pair vertically; code screenshots retain their readable width.
            scale=min(1,17*360000/w)
            if label.startswith('图'):scale=min(scale,11.3*360000/h)
            if label.startswith('截图1-1'):scale=min(scale,13.2*360000/h)
            if label.startswith('截图1-3'):scale=min(scale,15.5*360000/h)
            if label.startswith(('图7-2','图8-2')):scale=min(scale,10*360000/h)
            if label.startswith('截图5-7'):scale=min(scale,13*360000/h)
            if label.startswith('截图8-1'):scale=min(scale,13.3*360000/h)
            if label.startswith('图2-1'):scale=min(scale,9.5*360000/h)
            if scale<1:
                ext.set('cx',str(round(w*scale)));ext.set('cy',str(round(h*scale)))
                for ae in inline.xpath('.//a:xfrm/a:ext',namespaces=NS):
                    ae.set('cx',str(round(int(ae.get('cx'))*scale)));ae.set('cy',str(round(int(ae.get('cy'))*scale)))
# Pair the metric figure with the shorter metric-code screenshot within question 2.
chart_cap=next(p for p in body if text(p).startswith('图2-1 常数预测'))
chart_img=chart_cap.getnext()
destination=next(p for p in body if text(p).startswith('截图2-2 '))
body.remove(chart_cap);body.remove(chart_img)
destination.addprevious(chart_cap);destination.addprevious(chart_img)
for p in list(body):
    if p.tag==q('p') and text(p)=='AI使用记录':
        group=[p];n=p.getnext()
        while n is not None and n.tag==q('p') and not text(n).startswith('问题'):
            group.append(n);n=n.getnext()
        for i,g in enumerate(group):
            prop(g,'keepLines',{'val':1});prop(g,'keepNext',{'val':int(i<len(group)-1)})
for table in body.findall(q('tbl')):
    rows=table.findall(q('tr'))
    for ri,row in enumerate(rows):
        trpr=row.find(q('trPr'))
        if trpr is None:trpr=E.Element(q('trPr'));row.insert(0,trpr)
        if trpr.find(q('cantSplit')) is None:E.SubElement(trpr,q('cantSplit'))
        for p in row.xpath('.//w:p',namespaces=NS):
            prop(p,'keepNext',{'val':0 if ri==len(rows)-1 else 1})
            prop(p,'keepLines',{'val':1})
    prev=table.getprevious()
    if prev is not None and prev.tag==q('p'):prop(prev,'keepNext',{'val':1})
for size in x.xpath('.//w:sectPr/w:pgSz',namespaces=NS):
    size.set(q('w'),'11906');size.set(q('h'),'16838');size.set(q('orient'),'portrait')
data['word/document.xml']=E.tostring(x,encoding='UTF-8',xml_declaration=True,standalone=True)
with ZipFile(OUTPUT,'w',ZIP_DEFLATED) as z:
    for n,v in data.items():z.writestr(n,v)
print('Saved working copy; current user text and original media retained.')
