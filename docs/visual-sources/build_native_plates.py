"""Build the editorial illustrations from committed aggregate CSVs. Standard-library Python.
Run from any directory in this checkout: python docs/visual-sources/build_native_plates.py
Optional --repo/--out/--rev let an independent reviewer rebuild against a pinned revision.
"""
import argparse,csv,io,math,subprocess
from pathlib import Path
from html import escape
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[2]);p.add_argument('--out',type=Path);p.add_argument('--rev',default='92dc50650741df66b7e11d66ac58b0229477aeb8');a=p.parse_args()
dst=a.out or a.repo/'docs/assets';dst.mkdir(parents=True,exist_ok=True)
STEM='notebooks/railway_analysis/data/analysis/user_stage2_baseline_20261114_145338_648190/'
CL='notebooks/imbalanced_classification/runs/20261020_221259_7f297c/results/class_distribution.csv'
Q3='notebooks/imbalanced_classification/q3_runs/20261021_111602_87b2fd/q3_summary.csv'
def rows(path):
 raw=subprocess.check_output(['git','-C',str(a.repo),'show',a.rev+':'+path])
 return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
xy=[(float(r['embedding_1']),float(r['embedding_2'])) for r in rows(STEM+'access_60_n33_MDS_seed42_coordinates.csv')]
counts=[int(r['count']) for r in rows(CL) if r['split']=='all']
scores=rows(Q3)
assert len(xy)==33 and sum(counts)==4800 and len(scores)==4
paper='#F5EFE1';ink='#132F2A';green='#12483F';navy='#20344E';ochre='#AB6028';muted='#57685E';light='#FAF6EB'
ss="Arial,'Microsoft YaHei',sans-serif";ser="Georgia,'Times New Roman',serif"; mono="Consolas,'Courier New',monospace"
def t(x,y,s,sz,c=ink,font=ss,b='400',anchor='start',spacing=0,style=''):
 return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{sz}" fill="{c}" font-weight="{b}" text-anchor="{anchor}" letter-spacing="{spacing}" {style}>{escape(str(s))}</text>'
def rect(x,y,w,h,c):return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{c}"/>'
def line(x,y,X,Y,c,w=1,extra=''):return f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{X:.2f}" y2="{Y:.2f}" stroke="{c}" stroke-width="{w}" {extra}/>'
def circ(x,y,r,fill,stroke='none',sw=1):return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
def svg(w,h,q,title,desc):return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title><desc>{escape(desc)}</desc>'+''.join(q)+'</svg>'
def mapplate(x,y,w,h):
 q=[rect(x,y,w,h,green)]
 xs,ys=zip(*xy); extent=max(max(xs)-min(xs),max(ys)-min(ys)); scale=min(w-48,h-63)/extent
 cx=(min(xs)+max(xs))/2;cy=(min(ys)+max(ys))/2
 for i in range(1,9):q.append(line(x+w*i/9,y+31,x+w*i/9,y+h-18,'#426A5B',0.65))
 for i in range(1,7):q.append(line(x+12,y+((h-45)*i/7)+24,x+w-12,y+((h-45)*i/7)+24,'#426A5B',0.65))
 q.append(t(x+13,y+20,'PLATE 01  /  MDS',13,'#E9E0BB',mono,'700',spacing=1))
 for i,(xx,yy) in enumerate(xy):
  px=x+w/2+(xx-cx)*scale; py=y+(h+15)/2-(yy-cy)*scale
  q+= [circ(px,py,4.1,'#FBEDD1',green,1.2)]
 q.append(t(x+12,y+h-7,'33 NODES  /  SEED 42',11,'#E2E6CF',mono,'400',spacing=1.1));return q
def cover(mob):
 w,h=(470,505) if mob else (1110,390); l=22 if mob else 42
 q=[rect(0,0,w,h,paper),line(l,38,w-l,38,ink,2),t(l,27,'THE ANALYSIS PAPERS',14,green,mono,'700',spacing=1.6),t(w-l,27,'VOL. 01',14,ochre,mono,'700','end',2)]
 if mob:
  q += [t(l,94,'Methods',49,ink,ser),t(222,94,'in practice.',43,green,ser,style='font-style="italic"'),t(l,132,'数据分析实验手记',28,navy,ss,'700'),t(l,159,'分类误差与铁路距离，各读一张证据图。',16,muted)]
  q+=mapplate(l,180,w-l*2,270)
  q +=[line(l,465,w-l,465,ink),t(l,488,'统计计算  /  两项独立实验',15,ink),t(w-l,488,'FOLIO · 01',13,ochre,mono,'700','end')]
 else:
  q += [t(l,117,'Methods',78,ink,ser),t(l,187,'in practice.',68,green,ser,style='font-style="italic"'),t(l,244,'数据分析实验手记',38,navy,ss,'700'),t(l,283,'一次读出分类误差，一次读出铁路节点间的距离。',19,muted)]
  q+=mapplate(650,54,418,278)
  q += [line(l,344,w-l,344,ink),t(l,371,'统计计算 · 应用手记',17,ink),t(520,371,'CLASSIFICATION  /  RAILWAY',14,ochre,mono,'700','middle',1),t(w-l,371,'FIGURE 01  /  33 节点嵌入',15,green,ss,'600','end')]
 return svg(w,h,q,'数据分析实验手记','右侧或下方的图是归档 33 节点、seed 42 的 MDS 坐标；不是地理地图。')
for mobile in (False,True):(dst/('analysis-papers-phone.svg' if mobile else 'analysis-papers.svg')).write_text(cover(mobile),encoding='utf-8')
def q3():
 w,h=795,378;q=[rect(0,0,w,h,paper),t(30,35,'EXHIBIT A.1',15,ochre,mono,'700',spacing=1.5),t(30,73,'谁的错误被平均数藏起来了？',30,ink,ss,'700'),t(30,101,'四种分类器 · 同一 Q3 归档批次',17,muted)]
 X=207;R=730;Y=140
 for v in range(5):
  x=X+(R-X)*v/4;q += [line(x,Y-4,x,304,'#CACCC0'),t(x,327,f'{v*25}%',15,muted,mono,'400','middle')]
 for i,rr in enumerate(sorted(scores,key=lambda r:-float(r['accuracy']))):
  y=Y+i*48; e=X+float(rr['accuracy'])*(R-X); f=X+float(rr['macro_f1'])*(R-X)
  q += [t(30,y+6,{'LogisticRegression':'Logistic Reg.','DecisionTree':'Decision Tree'}.get(rr['model'],rr['model']),18,navy,ser,'700'),line(f,y,e,y,'#919B88',3),circ(f,y,6,green),circ(e,y,6,paper,ochre,2.8)]
 q += [line(30,342,w-30,342,ink),circ(40,360,5,green),t(52,366,'Macro-F1',16,green),circ(174,360,5,paper,ochre,2),t(187,366,'Accuracy',16,ink),t(w-30,366,'线段连接同一模型的两种评价，不是置信区间。',14,muted,ss,'400','end')]
 return svg(w,h,q,'四种分类器的准确率和宏平均 F1','各模型用同一零至一尺度；空心圆表示准确率，实心圆表示 Macro-F1。')
(dst/'q3-paired-metrics.svg').write_text(q3(),encoding='utf-8')
