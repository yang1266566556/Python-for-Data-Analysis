from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256
from collections import Counter
import json
from lxml import etree
from docx import Document

root = Path(__file__).parent
manifest = json.loads((root / 'build_manifest.json').read_text(encoding='utf-8'))
target = Path(manifest['output'])
doc = Document(target)
with ZipFile(target) as z:
    assert z.testzip() is None
    hashes = {sha256(z.read(n)).hexdigest() for n in z.namelist() if n.startswith('word/media/')}
    xml = etree.fromstring(z.read('word/document.xml'))
ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main', 'm': 'http://schemas.openxmlformats.org/officeDocument/2006/math'}
paragraphs = [''.join(p.itertext()) for p in []]
texts = [''.join(p.xpath('.//w:t/text()', namespaces=ns)) for p in xml.xpath('.//w:p', namespaces=ns)]
counts = Counter(texts)
checks = {}
checks['source_template_unchanged'] = sha256((root.parent / '作业报告模板.doc').read_bytes()).hexdigest() == manifest['source_template_sha256']
for kind in ['screenshots', 'figures']:
    checks[kind + '_all_original_bytes_present'] = all(item['sha256'] in hashes for item in manifest[kind])
    checks[kind + '_all_captions_once'] = all(counts[item['label']] == 1 for item in manifest[kind])
checks['all_sections_a4'] = all(abs(sorted([s.page_width.cm, s.page_height.cm])[0]-21) < .03 and abs(sorted([s.page_width.cm, s.page_height.cm])[1]-29.7) < .03 for s in doc.sections)
checks['table_count_19'] = len(doc.tables) == 19
checks['equation_count_42'] = len(xml.xpath('.//m:oMath', namespaces=ns)) == 42
alltext = '\n'.join(texts)
checks['no_unresolved_placeholders_or_reference_errors'] = not any(x in alltext for x in ['[待截图]', '错误! 未找到引用源', 'Error! Reference source not found', '$$'])
pages = json.loads((root / 'page_text.json').read_text(encoding='utf-8'))
checks['render_68_pages'] = len(pages) == 68
checks['no_blank_pages'] = all(len(p['text'].strip()) > 15 for p in pages)
expected = [2,8,13,19,28,42,45,55,63]
checks['question_headings_match_toc_pages'] = all(f'问题 {i}' in pages[p]['text'][:150] for i,p in enumerate(expected, 1))
result = {'file': str(target), 'sha256': sha256(target.read_bytes()).hexdigest(), 'pages': len(pages), 'screenshots': len(manifest['screenshots']), 'figures': len(manifest['figures']), 'tables': len(doc.tables), 'sections': len(doc.sections), 'checks': checks, 'visual_review': '原生Word渲染；最终68页均查看联系表，重点页面另查看单页大图。未发现裁切、重叠或缺图。内部QA PDF不作为交付文件。', 'pending': '用户审阅封面信息、分析措辞及个人理解记录；用户确认后再输出最终PDF。'}
(root / '最终核验记录.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(result, ensure_ascii=False, indent=2))
assert all(checks.values()), 'Final audit failed'
