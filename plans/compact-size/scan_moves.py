import json,re,sys,glob,os,time,collections,statistics as st
from concurrent.futures import ProcessPoolExecutor
ROOT='C:/Users/korov/.claude/projects'
HAND=re.compile(r'(?:load|handoff:)\s+"?([\w.-]+\.md)')
PATHS=re.compile(r'''[\w./:\\~-]*[\w-]+\.(?:md|py|ps1|js|ts|tsx|css|json|jsonl|html|cs|txt|kt|sql|mjs|svelte|yml|toml)\b''')
READCMD=re.compile(r'\b(cat|sed -n|head|tail|grep|rg|Get-Content|git (?:show|diff|log))\b')
def text(c):
    if isinstance(c,str): return c
    return "\n".join(p.get('text','') for p in c or [] if isinstance(p,dict) and p.get('type')=='text')
def base(p): return p.replace('\\','/').rstrip('/').split('/')[-1].lower()
def scan(f):
    try: rows=[json.loads(l) for l in open(f,encoding='utf-8',errors='replace') if l.strip()]
    except Exception: return None
    title='';first=None;msgs=[];seen={};saves=set();uses={};res={}
    order=[]
    for e in rows:
        t=e.get('type')
        if t=='custom-title': title=e.get('customTitle') or title
        elif t=='agent-name': title=title or e.get('agentName') or ''
        if e.get('isSidechain'): continue
        m=e.get('message') or {}
        c=m.get('content')
        if t=='user':
            if isinstance(c,list) and any(isinstance(p,dict) and p.get('type')=='tool_result' for p in c):
                for p in c:
                    if isinstance(p,dict) and p.get('type')=='tool_result':
                        res[p['tool_use_id']]=len(text(p.get('content')))
            else:
                x=text(c)
                if first is None and HAND.search(x): first=HAND.search(x).group(1)
                elif first is None and len(msgs)>0: first=''
                order.append(('u',len(x),e.get('isMeta'),x[:60]))
        elif t=='assistant':
            u=m.get('usage') or {}
            ctx=sum(int(u.get(k) or 0) for k in('input_tokens','cache_creation_input_tokens','cache_read_input_tokens'))
            i=m.get('id')
            if ctx and i not in seen:
                seen[i]=len(msgs);msgs.append(dict(ctx=ctx,out=0,ts=e.get('timestamp'),tools=[],model=m.get('model'),text=False)); order.append(('a',len(msgs)-1))
            if i in seen:
                M=msgs[seen[i]]; M['out']=max(M['out'],int(u.get('output_tokens') or 0))
                for p in c or []:
                    if isinstance(p,dict) and p.get('type')=='tool_use':
                        inp=p.get('input') or {}; s=json.dumps(inp,ensure_ascii=False)
                        M['tools'].append((p['name'],p['id'],inp.get('command') or inp.get('file_path') or inp.get('skill') or '',len(s)))
                        for n in re.findall(r'handoff save[^"\n]*--file\s+\\?"?([\w.-]+\.md)',s): saves.add(n)
                        if p['name']=='Write' and '/handoffs/' in s.replace('\\\\','/'): saves.add(base(inp.get('file_path','')))
                    if isinstance(p,dict) and p.get('type')=='text' and p['text'].strip(): M['text']=True
    if not msgs: return None
    for M in msgs: M['tools']=[(n,cmd,res.get(i,0),l) for n,i,cmd,l in M['tools']]
    return dict(f=f,title=title,first=first,saves=saves,msgs=msgs)
def cat(name,cmd):
    c=cmd.replace('\\','/')
    if name=='Skill': return 'skill'
    if name in('Agent','SendMessage'): return 'helpers'
    if name in('Edit','Write'): return 'edit'
    if '/handoffs/' in c: return 'handoff'
    if name in('Read','Grep','Glob') or (name in('Bash','PowerShell') and READCMD.search(c)):
        if re.search(r'SKILL\.md|slots\.md|messages\.md|claude-facts|plugins/[\w-]+/(skills|rules|docs)|/CLAUDE\.md|dev-kit\.md|\.claude/(docs|skills)',c): return 'read rules'
        return 'read work'
    return 'run'
if __name__=='__main__':
    now=time.time(); fs=[f for f in glob.glob(ROOT+'/*/*.jsonl') if now-os.path.getmtime(f)<9*86400]
    with ProcessPoolExecutor(6) as ex: S=[x for x in ex.map(scan,fs,chunksize=4) if x]
    import pickle; pickle.dump(S,open(sys.argv[1],'wb'))
    print(len(fs),len(S),sum(bool(s['first']) for s in S))
