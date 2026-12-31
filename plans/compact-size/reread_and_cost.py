# text re-read word for word: lines of the new chat's read results that the old chat's tool results (or its own written files) held
import pickle,sys,re,collections,statistics as st,json
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,sys.argv[2]); from scan_moves import *
from datetime import datetime
P=lambda t:datetime.fromisoformat(t.replace('Z','+00:00')).timestamp()
norm=lambda l:re.sub(r'^\s*(?:[\w./:\\-]+\.\w+[:-])?\d*[\t:→-]?\s*','',l).strip()
def lines(t): return [x for x in (norm(l) for l in t.splitlines()) if len(x)>=20]
def load(f):
    calls=[];res={};use=[]
    seen=set()
    for l in open(f,encoding='utf-8',errors='replace'):
        try:e=json.loads(l)
        except ValueError: continue
        if e.get('isSidechain'): continue
        m=e.get('message') or {};c=m.get('content')
        if not isinstance(c,list): continue
        u=m.get('usage') or {}
        if e.get('type')=='assistant' and m.get('id') not in seen and u.get('cache_read_input_tokens') is not None:
            seen.add(m.get('id')); cc=u.get('cache_creation') or {}
            h=cc.get('ephemeral_1h_input_tokens',0) or 0; w=u.get('cache_creation_input_tokens') or 0
            use.append((len(calls),(u.get('input_tokens') or 0)+.1*(u.get('cache_read_input_tokens') or 0)+2*h+1.25*(w-h)+5*(u.get('output_tokens') or 0),sum(int(u.get(k) or 0) for k in('input_tokens','cache_creation_input_tokens','cache_read_input_tokens'))))
        for p in c:
            if not isinstance(p,dict): continue
            if p.get('type')=='tool_use':
                i=p.get('input') or {}; calls.append((p['name'],str(i.get('command') or i.get('file_path') or i.get('skill') or ''),p['id'],json.dumps(i,ensure_ascii=False)))
            if p.get('type')=='tool_result': res[p['tool_use_id']]=text(p.get('content'))
    return calls,res,use
def one(a):
    s,o=a
    oc,ores,_=load(o['f']); old=set()
    for t in ores.values(): old.update(lines(t))
    for n,c,i,j in oc: old.update(lines(json.loads(j).get('command','') or json.loads(j).get('content','') or json.loads(j).get('new_string','') or '' if j.startswith('{') else ''))
    nc,nres,use=load(s['f'])
    edited=set()
    for n,c,i,j in nc:
        if n in('Edit','Write'): edited.add(base(c))
        elif re.search(r'cat >|<<|sed -i|write\(',j): edited|={base(p) for p in PATHS.findall(c)} if re.search(r'open\(|sed -i|cat >',j) else set()
    tot=same=need=early=0
    for k,(n,c,i,j) in enumerate(nc):
        if cat(n,c)!='read work' or 'handoffs' in c: continue
        L=lines(nres.get(i,'')); t=sum(map(len,L)); r=sum(len(x) for x in L if x in old)
        tot+=t; same+=r
        if {base(p) for p in PATHS.findall(c)}&edited: need+=r
        if k<40: early+=r
    return dict(title=s['title'],id=base(s['f'])[:8],tot=tot,same=same,need=need,early=early,use=use)
if __name__=='__main__':
    S=pickle.load(open(sys.argv[1],'rb')); saver={}
    for s in S:
        for n in s['saves']: saver.setdefault(n,[]).append(s)
    J=[]
    for s in S:
        if not s['first']: continue
        prev=[p for p in saver.get(s['first'],[]) if p is not s and P(p['msgs'][0]['ts'])<P(s['msgs'][0]['ts'])]
        if prev: J.append((s,max(prev,key=lambda x:P(x['msgs'][-1]['ts']))))
    with ProcessPoolExecutor(6) as ex: R=list(ex.map(one,J))
    pickle.dump(R,open(sys.argv[3],'wb'))
    def kind(t): return 'Lead' if t.startswith('L:') else 'Manager' if t.startswith('M:') else 'talk'
    g=collections.defaultdict(list)
    for r in R: g[kind(r['title'])].append(r); g['all'].append(r)
    g['that session']=[r for r in R if 'додавання точок' in r['title']]
    for k,v in g.items():
        T=sum(r['tot'] for r in v); print(k,len(v),f"read work {T/len(v)/1e3:.0f}kch/chat, seen word for word before {sum(r['same'] for r in v)/T:.0%} ({sum(r['same'] for r in v)/len(v)/1e3:.0f}kch), of it in files later edited {sum(r['need'] for r in v)/max(1,sum(r['same'] for r in v)):.0%}, in the first 40 calls {sum(r['early'] for r in v)/max(1,sum(r['same'] for r in v)):.0%}")
    for r in g['that session'][-6:]: print(r['id'],{k:round(r[k]/1e3) for k in('tot','same','need','early')})
    # cost by limit: the average units per call with load point L0, growth g and reload cost, from the chats themselves
    print('--- cost model')
    for k,v in g.items():
        out=[]
        for r in v:
            u=r['use']
            if len(u)<30 or u[-1][2]<200000: continue
            j=min(20,len(u)-1); L0=u[j][2]; gr=(u[-1][2]-L0)/(len(u)-1-j) if len(u)-1>j else 0
            if gr<=0: continue
            out.append((L0,gr,sum(x[1] for x in u[:j+1])-sum(.1*x[2] for x in u[:j+1])))
        if not out: continue
        L0,gr,C=(st.median(x[i] for x in out) for i in range(3)); C+=60000
        f=lambda L,L0=L0,C=C: .1*(L0+L)/2+C/((L-L0)/gr)
        n=lambda L,L0=L0:(L-L0)/gr
        print(k,len(out),f"after 20 calls {L0/1e3:.0f}k, growth {gr/1e3:.1f}k/call, reload+save {C/1e3:.0f}k units |",' '.join(f"L{int(L/1e4)}%: {f(L)/f(330000):.2f} cost, {n(L):.0f} calls;" for L in(250000,330000,400000,450000,500000,600000)),f"| reload 40k less: {f(330000,L0-4e4,C-8e4)/f(330000):.2f} cost, {n(330000,L0-4e4):.0f} calls")
