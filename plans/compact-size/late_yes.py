import glob,json,re,os,statistics as st
from datetime import datetime
P=lambda t:datetime.fromisoformat(t.replace('Z','+00:00')).timestamp()
Q=re.compile(r'Це все, що хотів обговорити\?|Закриваємо\?')
def units(m):
    u=m.get('usage') or {};cc=u.get('cache_creation') or {};h=cc.get('ephemeral_1h_input_tokens',0) or 0;w=u.get('cache_creation_input_tokens') or 0
    return (u.get('input_tokens') or 0)+.1*(u.get('cache_read_input_tokens') or 0)+2*h+1.25*(w-h)+5*(u.get('output_tokens') or 0)
def ctx(m):
    u=m.get('usage') or {};return sum(int(u.get(k) or 0) for k in('input_tokens','cache_creation_input_tokens','cache_read_input_tokens'))
def rows(f):
    out=[];seen=set()
    for l in open(f,encoding='utf-8',errors='replace'):
        try:e=json.loads(l)
        except ValueError: continue
        if e.get('isSidechain') or e.get('type') not in('user','assistant'): continue
        m=e.get('message') or {};c=m.get('content');t=c if isinstance(c,str) else '\n'.join(p.get('text','') for p in c or [] if isinstance(p,dict) and p.get('type')=='text')
        k=(e.get('origin') or {}).get('kind') or ''; un=0
        if e['type']=='assistant' and m.get('id') not in seen: seen.add(m.get('id')); un=units(m)
        out.append((P(e['timestamp']),e['type'][0],k,t.strip(),un,ctx(m)))
    return out
late=[];loads=[];saves=[];early=0;never=0
for f in glob.glob('C:/Users/korov/.claude/projects/*/*.jsonl'):
    s=open(f,encoding='utf-8',errors='replace').read(200_000_000)
    if '<command-args>load ' in s[:60000]:
        r=rows(f); i=next((i for i,x in enumerate(r) if '<command-args>load ' in x[3]),None)
        if i is not None:
            n=0;su=0
            for x in r[i+1:]:
                if x[4]: su+=x[4];n+=1
                if n==8: loads.append(su);break
    if 'MOVE idle' in s:
        r=rows(f)
        for i,x in enumerate(r):
            if x[1]=='u' and 'MOVE idle: you have' in x[3][:600]:
                su=0
                for y in r[i+1:]:
                    if y[1]=='u' and y[2] in('human','peer'): break
                    su+=y[4]
                c=next((y[5] for y in r[i+1:] if y[5]),0)
                if c: saves.append((su,c))
    if Q.search(s):
        r=rows(f);i=0
        while i<len(r):
            if r[i][1]=='a' and Q.search(r[i][3]):
                j=next((j for j in range(i+1,len(r)) if r[j][1]=='u' and r[j][2]=='human' and '<command' not in r[j][3]),None)
                moved=any('MOVE idle' in x[3] for x in r[i+1:j])
                c=r[i][5]
                if j is None: never+=1; print('never here',c//1000,'moved' if moved else '',os.path.basename(f)[:8]); break
                g=(r[j][0]-r[i][0])/60
                if g<50: early+=1
                else:
                    su=0;n=0
                    for y in r[j+1:]:
                        if y[1]=='u' and y[2]=='human': break
                        su+=y[4]; n+=bool(y[4])
                    late.append((round(g),c//1000,round(su/1e3),n,r[j][3][:40],moved))
                i=j
            i+=1
print('answered under 50 min',early,'late',len(late),'never in that chat',never)
for x in late: print(x)
print('load, first 8 calls, units k: median',round(st.median(loads)/1e3),'n',len(loads))
big=[a for a in saves if a[1]>150000]
print('save on MOVE idle, k units: median',round(st.median(a[0] for a in big)/1e3),'at context',round(st.median(a[1] for a in big)/1e3),'n',len(big))
