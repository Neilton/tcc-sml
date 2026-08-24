from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
E=json.loads((ROOT/'artifacts/tcc-v3-abnt/evidence/pilot-evidence.json').read_text(encoding='utf-8'))
OUT=ROOT/'artifacts/tcc-v3-abnt/figures'; OUT.mkdir(parents=True,exist_ok=True)
font_path=Path(r'C:/Windows/Fonts/arial.ttf'); bold_path=Path(r'C:/Windows/Fonts/arialbd.ttf')
if not font_path.exists(): font_path=Path(r'C:/Windows/Fonts/DejaVuSans.ttf')
def F(n,b=False): return ImageFont.truetype(str(bold_path if b and bold_path.exists() else font_path),n)
def arrow(d,a,b,color='#24557a',width=5):
    d.line((*a,*b),fill=color,width=width); x,y=b; d.polygon([(x,y),(x-18,y-11),(x-18,y+11)],fill=color)

im=Image.new('RGB',(1400,980),'white'); d=ImageDraw.Draw(im)
d.text((55,30),'Piloto exploratório CORD-v1 (N=5): qualidade observada',fill='black',font=F(34,True))
rows=[('Status success + parse','5/5 (100%)','5/5 (100%)',100,100),('Documento integral','2/5 (40%)','2/5 (40%)',40,40),('Total string EM','3/4 (75%)','3/4 (75%)',75,75),('Descrição','6/8 (75%)','6/8 (75%)',75,75),('Quantidade','6/8 (75%)','8/8 (100%)',75,100),('Amount','7/8 (87,5%)','7/8 (87,5%)',87.5,87.5)]
for i,(lab,bt,ct,b,c) in enumerate(rows):
    y=115+i*125; d.text((45,y+25),lab,fill='black',font=F(24)); x0=350
    d.rectangle((x0,y,x0+b*7.2,y+38),fill='#4c78a8'); d.text((x0+b*7.2+12,y+3),f'B {bt}',fill='black',font=F(21))
    d.rectangle((x0,y+52,x0+c*7.2,y+90),fill='#f58518'); d.text((x0+c*7.2+12,y+55),f'C {ct}',fill='black',font=F(21))
d.text((45,900),'Fonte: metrics.json B/C. Comparação descritiva; denominadores distintos; sem equivalência.',fill='black',font=F(21))
im.save(OUT/'fig-qualidade-piloto.png',dpi=(220,220))

docs=['50','87','84','15','49']
def lat(arm):
    p=E['arms'][arm]['payload']['predictions']; return [next(r for r in p if r['document_id'].split(':')[2]==doc)['generation_seconds'] for doc in docs]
im=Image.new('RGB',(1400,900),'white'); d=ImageDraw.Draw(im); d.text((45,28),'Latência pareada por documento',fill='black',font=F(34,True)); d.text((45,72),'Instrumentação observada; não constitui benchmark.',fill='#444',font=F(23))
for i,doc in enumerate(docs):
    y=135+i*130; d.text((35,y+28),f'validation:{doc}',fill='black',font=F(23)); x0=270
    for off,val,col,arm in [(0,lat('B')[i],'#4c78a8','B'),(50,lat('C')[i],'#f58518','C')]:
        d.rectangle((x0,y+off,x0+val*48,y+off+38),fill=col); d.text((x0+val*48+12,y+off+5),f'{arm} {val:.2f} s',fill='black',font=F(21))
d.text((35,825),'Fonte: payload.json dos attempts B/C N=5; ordem sequencial, sem repetições.',fill='black',font=F(20)); im.save(OUT/'fig-latencia-pareada.png',dpi=(220,220))

im=Image.new('RGB',(1500,900),'white'); d=ImageDraw.Draw(im)
d.text((45,30),'Pipeline observado e desenho confirmatório',fill='black',font=F(34,True))
d.text((45,88),'OBSERVADO NO PILOTO',fill='#1b5e20',font=F(24,True))
obs=[(60,'Documento\n(imagem)'),(390,'Qwen3-VL 4B\nB ou C'),(720,'JSON\ntotal/items')]
for x,txt in obs:
    d.rounded_rectangle((x,145,x+250,315),radius=18,fill='#d9ead3',outline='#1b5e20',width=5); d.multiline_text((x+35,195),txt,fill='black',font=F(23),spacing=8,align='center')
arrow(d,(310,230),(390,230),'#1b5e20'); arrow(d,(640,230),(720,230),'#1b5e20')
d.text((45,390),'DESENHO CONFIRMATÓRIO PENDENTE',fill='#8a4b08',font=F(24,True))
pending=[(230,'Validação + regras\n+ score a(x)'),(620,'Aceite local'),(1000,'LLM L\n(se egress permitido)'),(1000,'Revisão humana\n(irrecuperável/OOD/egress vedado)')]
x,y=230,450; d.rounded_rectangle((x,y,x+300,y+170),radius=18,fill='#fff2cc',outline='#b45f06',width=4); d.multiline_text((x+35,y+48),pending[0][1],fill='black',font=F(22),spacing=8,align='center')
for box_y,txt in [(430,'Aceite local'),(610,'LLM L\n(se egress permitido)'),(750,'Revisão humana\n(irrecuperável/OOD/egress vedado)')]:
    d.rounded_rectangle((760,box_y,1320,box_y+105),radius=16,fill='#fff7e6',outline='#b45f06',width=4); d.multiline_text((800,box_y+24),txt,fill='black',font=F(21),spacing=5)
for end in [(760,482),(760,662),(760,802)]:
    d.line((530,535,650,end[1],740,end[1]),fill='#b45f06',width=4); d.polygon([(760,end[1]),(740,end[1]-10),(740,end[1]+10)],fill='#b45f06')
d.text((55,850),'Caixas verdes: execução observada. Caixas amarelas e ramificações: arquitetura futura sem resultados.',fill='black',font=F(21))
im.save(OUT/'fig-pipeline-observado-planejado.png',dpi=(220,220))
print('FIGURES_PASS',len(list(OUT.glob('*.png'))))
