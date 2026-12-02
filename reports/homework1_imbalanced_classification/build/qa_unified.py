from pathlib import Path
import json
import pypdfium2 as pdfium
from PIL import Image,ImageDraw,ImageFont
from pypdf import PdfReader
W=Path(__file__).resolve().parent  # 历史版式：需 build/ 下先有 render_unified.ps1 导出的 统一页面排版检查.pdf
out=W/'unified_pages';out.mkdir(exist_ok=True)
pdf=pdfium.PdfDocument(str(W/'统一页面排版检查.pdf'))
reader=PdfReader(W/'统一页面排版检查.pdf')
records=[];font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
for i,page in enumerate(pdf):
    image=page.render(scale=1.25).to_pil();image.save(out/f'page-{i+1:03}.png')
    text=reader.pages[i].extract_text() or ''
    records.append({'page':i+1,'width':page.get_width(),'height':page.get_height(),'text':text})
for start in range(0,len(pdf),8):
    canvas=Image.new('RGB',(1600,1250),'#dddddd');draw=ImageDraw.Draw(canvas)
    for j in range(8):
        index=start+j
        if index>=len(pdf):break
        im=Image.open(out/f'page-{index+1:03}.png');im.thumbnail((390,580))
        x=(j%4)*400+(400-im.width)//2;y=(j//4)*625+30
        canvas.paste(im,(x,y));draw.text((j%4*400+10,j//4*625+5),f'Page {index+1}',font=font,fill='black')
    canvas.save(out/f'contact-{start+1:03}.png')
(W/'unified_page_text.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
print('Pages',len(pdf))
for r in records:
    lines=r['text'].splitlines()
    print(r['page'],'LAND' if r['width']>r['height'] else 'PORT',len(r['text']),' / '.join(lines[:2]),' END:', ' / '.join(lines[-2:]))
