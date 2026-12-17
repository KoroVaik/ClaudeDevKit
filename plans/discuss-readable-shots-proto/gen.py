import sys
from PIL import Image, ImageDraw, ImageFont
SRC='C:/Users/korov/MyRepositories/Zhratva/.claude/worktrees/review-cards-review/.agent-env/review-shots/'
OUT='C:/Users/korov/.claude/jobs/8c0fb0ed/tmp/ex/'
def runs(im):
    g=im.convert('L'); w,h=g.size; res=[]; cur=None
    for y in range(0,300):
        dark=sum(1 for x in range(0,w,3) if g.getpixel((x,y))<128)
        if dark and cur is None: cur=y
        if not dark and cur is not None: res.append((cur,y)); cur=None
    return res
def untitled(name):
    im=Image.open(SRC+name).convert('RGB'); r=runs(im)
    # r[0] title text, r[1] labels text
    cut=(r[0][1]+r[1][0])//2
    return im.crop((0,cut,im.width,im.height))
def phone_pair(src, boxes):
    im=Image.open(SRC+src).convert('RGB')
    a=im.crop(boxes[0]); b=im.crop(boxes[1])
    H=max(a.height,b.height); gap=max(8,round(H/60)); lab=max(32,round(H/16)); fs=round(lab*0.5)
    f=ImageFont.truetype('arialbd.ttf',fs)
    W=a.width+b.width+3*gap
    res=Image.new('RGB',(W,lab+H+gap),'white'); d=ImageDraw.Draw(res)
    x=gap
    for img,t in ((a,'Мокап'),(b,'Зроблено')):
        tw=d.textlength(t,font=f); d.text((x+(img.width-tw)/2,(lab-fs)/2),t,fill=(17,17,17),font=f)
        res.paste(img,(x,lab)); x+=img.width+gap
    return res, fs
def caption(body, lines, label_fs):
    w=body.width
    lo=label_fs; hi=3*label_fs
    probe=ImageFont.truetype('arial.ttf',100); d=ImageDraw.Draw(body)
    longest=max(d.textlength(l,font=probe) for l in lines)/100
    avail=w*0.94
    size=int(min(hi, avail/longest)); size=max(lo,size)
    f=ImageFont.truetype('arial.ttf',size)
    rows=[]
    for line in lines:
        cur=''
        for word in line.split():
            t=(cur+' '+word).strip()
            if d.textlength(t,font=f)<=avail or not cur: cur=t
            else: rows.append(cur); cur=word
        if cur: rows.append(cur)
    lh,pad=int(size*1.2),size//3
    bar=pad*2+lh*len(rows)
    res=Image.new('RGB',(w,body.height+bar),'white'); res.paste(body,(0,bar))
    dd=ImageDraw.Draw(res)
    for i,r in enumerate(rows): dd.text((pad,pad+i*lh),r,fill=(20,20,20),font=f)
    return res,size

def halves(im, top):
    g=im.convert('L'); w,h=g.size
    white=[all(g.getpixel((x,y))>245 for y in range(top+20,h-20,40)) for x in range(w)]
    segs=[];x=0
    while x<w:
        if not white[x]:
            s=x
            while x<w and not white[x]: x+=1
            segs.append((s,x))
        x+=1
    segs=[s for s in segs if s[1]-s[0]>100]
    return segs
def relabel(body, segs, lab_strip, fs):
    # body: picture without old title; first lab_strip px hold old labels
    w=body.width; img=body.crop((0,lab_strip,w,body.height))
    labH=round(fs*1.5)
    res=Image.new('RGB',(w,labH+img.height),'white'); res.paste(img,(0,labH))
    d=ImageDraw.Draw(res); f=ImageFont.truetype('arialbd.ttf',fs)
    for (a,b),t in zip(segs,('Мокап','Зроблено')):
        tw=d.textlength(t,font=f); d.text(((a+b-tw)/2,(labH-fs*1.15)/2),t,fill=(17,17,17),font=f)
    return res
def wrap(d,lines,f,avail):
    rows=[]
    for line in lines:
        words=line.split(); full=d.textlength(line,font=f)
        n=max(1,-(-int(full)//int(avail)))
        target=min(avail, full/n*1.12) if n>1 else avail
        cur=''
        for word in words:
            t=(cur+' '+word).strip()
            if d.textlength(t,font=f)<=target or not cur: cur=t
            else: rows.append(cur); cur=word
        if cur: rows.append(cur)
    return rows
def caption2(body, lines, label_fs, mult=2):
    w=body.width; d=ImageDraw.Draw(body)
    probe=ImageFont.truetype('arial.ttf',100)
    longest=max(d.textlength(l,font=probe) for l in lines)/100
    avail=w*0.94
    size=max(label_fs,int(min(mult*label_fs, avail/longest)))
    f=ImageFont.truetype('arial.ttf',size)
    rows=wrap(d,lines,f,avail)
    lh,pad=int(size*1.2),size//3
    bar=pad*2+lh*len(rows)
    res=Image.new('RGB',(w,body.height+bar),'white'); res.paste(body,(0,bar))
    dd=ImageDraw.Draw(res)
    for i,r in enumerate(rows): dd.text((pad,pad+i*lh),r,fill=(20,20,20),font=f)
    return res,size

def caption3(body, lines, label_fs, mult=2.5):
    w=body.width; d=ImageDraw.Draw(body)
    probe=ImageFont.truetype('arial.ttf',100)
    avail=w*0.96
    longest=max(d.textlength(l,font=probe) for l in lines)/100
    size=max(label_fs,int(min(mult*label_fs, avail/longest)))
    f=ImageFont.truetype('arial.ttf',size)
    rows=wrap(d,lines,f,avail)
    lh,pad=int(size*1.15),max(4,size//6)
    bar=pad*2+lh*len(rows)
    res=Image.new('RGB',(w,body.height+bar),'white'); res.paste(body,(0,bar))
    dd=ImageDraw.Draw(res)
    for i,r in enumerate(rows):
        tw=dd.textlength(r,font=f); dd.text(((w-tw)/2,pad+i*lh),r,fill=(20,20,20),font=f)
    return res,size,len(rows)
