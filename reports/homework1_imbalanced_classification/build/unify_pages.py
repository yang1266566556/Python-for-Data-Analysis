from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree
from shutil import copy2
from datetime import datetime

root = Path(__file__).parent
report = root.parent / '刘阳_有监督不平衡分类作业报告_审阅版.docx'
backup = root / ('统一页面前备份_' + datetime.now().strftime('%Y%m%d_%H%M%S') + '.docx')
copy2(report, backup)
ns = {'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main', 'wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing', 'a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
with ZipFile(report) as z:
    content = {n:z.read(n) for n in z.namelist()}
xml = etree.fromstring(content['word/document.xml'])
for size in xml.xpath('.//w:sectPr/w:pgSz', namespaces=ns):
    size.set('{'+ns['w']+'}w', '11906')
    size.set('{'+ns['w']+'}h', '16838')
    size.set('{'+ns['w']+'}orient', 'portrait')
changed = 0
for drawing in xml.xpath('.//wp:inline', namespaces=ns):
    extent = drawing.find('wp:extent',ns)
    width, height = int(extent.get('cx')), int(extent.get('cy'))
    max_width = 6120000  # 17 cm
    if width > max_width:
        factor = max_width / width
        extent.set('cx',str(max_width))
        extent.set('cy',str(round(height*factor)))
        for e in drawing.xpath('.//a:xfrm/a:ext',namespaces=ns):
            e.set('cx',str(round(int(e.get('cx'))*factor)))
            e.set('cy',str(round(int(e.get('cy'))*factor)))
        changed += 1
content['word/document.xml'] = etree.tostring(xml, xml_declaration=True, encoding='UTF-8', standalone=True)
temp = root / 'unified_pages.tmp.docx'
with ZipFile(temp,'w',ZIP_DEFLATED) as z:
    for name,data in content.items():z.writestr(name,data)
temp.replace(report)
print('Updated original report; scaled images:',changed,'; backup:',backup.name)
