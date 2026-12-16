import sys; sys.path.insert(0,'.')
from gen import *
DA='C:/Users/korov/MyRepositories/Zhratva/.agent-env/dish-approval-shots/'
WK='C:/Users/korov/MyRepositories/Zhratva/.claude/worktrees/review-cards-review/.agent-env/review-shots/'
def real(path):
    im=Image.open(path).convert('RGB'); r=runs(im)
    cut=(r[0][1]+r[1][0])//2
    fs=round((r[1][1]-r[1][0])/0.74)
    body=im.crop((0,cut,im.width,im.height))
    strip=r[1][1]+8-cut
    segs=halves(body,strip)
    fs=max(fs,round(im.width/60))
    return relabel(body,segs,strip,fs), fs, segs
def phone(a,b):
    a=Image.open(WK+a).convert('RGB'); b=Image.open(WK+b).convert('RGB')
    if b.height>4000: b=b.crop((0,0,b.width,a.height))
    H=max(a.height,b.height)
    a=a.resize((round(a.width*H/a.height),H)); b=b.resize((round(b.width*H/b.height),H))
    gap=max(8,round(H/60)); lab=max(32,round(H/16)); fs=round(lab*0.5)
    W=a.width+b.width+3*gap; fs=max(fs,round(W/60)); lab=round(fs*1.5)
    f=ImageFont.truetype('arialbd.ttf',fs)
    res=Image.new('RGB',(W,lab+H+gap),'white'); d=ImageDraw.Draw(res); x=gap
    for img,t in ((a,'Мокап'),(b,'Зроблено')):
        tw=d.textlength(t,font=f); d.text((x+(img.width-tw)/2,(lab-fs*1.15)/2),t,fill=(17,17,17),font=f)
        res.paste(img,(x,lab)); x+=img.width+gap
    return res, fs, None
E=[
 (WK+'pair-1-dish-type.png', ['1. Дуже широка пара, короткий підпис']),
 (WK+'pair-1-dish-type.png', ['2. Та сама дуже широка пара, але довгий підпис: так буде, коли сесія пише в підписі багато слів про стан','Шрифт менший, бо тексту більше']),
 (WK+'pair-2-step.png', ['3. Середня пара, короткий підпис']),
 (WK+'pair-2-step.png', ['4. Середня пара, підпис середньої довжини про уточнення до кроку']),
 (WK+'pair-2-step.png', ['5. Середня пара, довгий підпис: уточнення до кроку, три позиції в ряд, одна розгорнута','Тексту багато, тому шрифт менший і в кілька рядків']),
 (WK+'pair-3-fact.png', ['6. Інша широка пара, підпис середньої довжини про склад і обладнання']),
 ('narrow', ['7. Вузька пара (дві різні картки, лише для прикладу), довгий підпис: так текст переноситься на кілька рядків, коли слів багато','Шрифт не менший за «Мокап» і «Зроблено»']),
 ('phone', ['8. Екрани телефона']),
 ('phone', ['9. Пара двох екранів телефона, довгий підпис про порядок позицій','Перенос на кілька рядків']),
]
for i,(src,lines) in enumerate(E,1):
    if src=='phone': body,fs,r=phone('walk-3-order-before.png','walk-3-order-after.png')
    elif src=='narrow': body,fs,r=phone('walk-1-cheese.png','walk-2-reason.png')
    else: body,fs,r=real(src)
    res,size,nr=caption3(body,lines,fs,1.25)
    res.save(OUT+'v5-ex%d.webp'%i,lossless=True)
    print(i,res.size,"label",fs,"caption",size,"rows",nr)
