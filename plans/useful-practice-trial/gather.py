import sys,os,re,json,time,subprocess,datetime as d,urllib.parse as up,collections
import importlib.util as I
sys.stdout.reconfigure(encoding='utf-8')
s=I.spec_from_file_location('sp',sys.argv[1]);sp=I.module_from_spec(s);s.loader.exec_module(sp)
import xml.etree.ElementTree as E
from concurrent.futures import ThreadPoolExecutor as T
now=sp.now; rows=[l.rstrip('\n').split('\t') for l in open(sys.argv[2],encoding='utf-8')][1:]
def link(i):
    c=[x for x in i if x.tag.split('}')[-1]=='link']
    for x in c:
        if x.get('href') and x.get('rel','alternate')=='alternate':return x.get('href')
    return next((x.text.strip() for x in c if x.text),'')
def one(r):
    a=r[2]; L=[]
    try:
        if a.startswith('tg:') or '//t.me/' in a:
            c=a.split('/')[-1].replace('tg:',''); b=''
            for _ in range(4):
                p=sp.get('https://t.me/s/'+c+(f'?before={b}' if b else ''))[1].decode('utf-8','replace'); P=re.split(r'data-post="[^"/]+/(\d+)"',p); old=False
                if len(P)<3:break
                for i,x in zip(P[1::2],P[2::2]):
                    t=re.search(r'<time[^>]*datetime="([^"]+)"',x); m=re.search(r'js-message_text[^>]*>(.*?)</div>',x,re.S); t=sp.date(t.group(1)) if t else None
                    L.append((t,sp.clean(m.group(1) if m else '')[:260],'',f'https://t.me/{c}/{i}')); old|=bool(t and (now-t).days>30)
                b=min(map(int,P[1::2]))
                if old:break
                time.sleep(.5)
        elif 'api.github.com' in a:
            q=re.sub(r'(created|pushed)(:|%3A)(>|%3E)=?\d{4}-\d\d-\d\d',lambda m:m[1]+':>'+(now-d.timedelta(30)).date().isoformat(),a.split('api.github.com/')[1])
            j=json.loads(subprocess.run(['gh','api',q.replace(' ','+')],capture_output=True,timeout=60).stdout)
            for x in (j.get('items',[]) if isinstance(j,dict) else j):
                if 'full_name' in x:L.append((sp.date(x['created_at']),x['full_name'],f"stars {x['stargazers_count']}; "+(x.get('description') or ''),x['html_url']))
                elif 'commit' in x:L.append((sp.date(x['commit']['author']['date']),x['commit']['message'].split('\n')[0],'',x['html_url']))
                else:L.append((sp.date(x.get('published_at') or x.get('created_at') or ''),x.get('name') or x.get('title') or x.get('tag_name') or '',x.get('body') or '',x.get('html_url','')))
        elif 'algolia' in a:
            b=re.sub(r'created_at_i(>|%3E)=?\d+',f'created_at_i>{int(now.timestamp())-2592000}',a)
            for h in json.loads(sp.get(b)[1])['hits']:L.append((sp.date(h['created_at']),h.get('title') or '',f"points {h.get('points')}",h.get('url') or 'https://news.ycombinator.com/item?id='+h['objectID']))
        else:
            b=sp.get(a)[1]
            for i in E.fromstring(b).iter():
                if i.tag.split('}')[-1] in('item','entry'):
                    g={c.tag.split('}')[-1]:''.join(c.itertext()) for c in i}
                    L.append((sp.date(g.get('published') or g.get('pubDate') or g.get('date') or g.get('updated') or ''),sp.clean(g.get('title')),sp.clean(g.get('description') or g.get('summary') or g.get('content') or ''),link(i)))
        return r,[x for x in L if x[1] and x[0] and (now-x[0]).days<=30],len(L),''
    except Exception as e:return r,[],0,repr(e)[:100]
slow=[r for r in rows if 'arxiv.org' in r[2]]; res=list(T(10).map(one,[r for r in rows if 'arxiv.org' not in r[2]]))
for r in slow:res.append(one(r));time.sleep(6)
seen=set(); out=collections.defaultdict(list); n=0
for r,L,k,e in res:
    if e or not k:print('FAIL',r[2],e or 'empty')
    for t,ti,de,u in L:
        key=re.sub(r'\W','',ti.lower())[:90]
        if len(key)<4 or (key in seen and 'release' not in r[1]):continue
        seen.add(key);n+=1
        for a in r[0].split(','):out[a].append((r[7],r[3][:30],t.date().isoformat()[5:],ti[:260],de[:140],u))
for a,L in out.items():
    L.sort(key=lambda x:(x[0],x[1])); f=f'{sys.argv[3]}/{a}.txt'
    open(f,'w',encoding='utf-8',newline='\n').write(''.join(f"{a[0]}{i} [{x[0]} {x[1]} {x[2]}] {x[3]}"+(f" :: {x[4]}" if x[4] else '')+'\n' for i,x in enumerate(L)))
    json.dump({f'{a[0]}{i}':x[5] for i,x in enumerate(L)},open(f'{sys.argv[3]}/{a}.links.json','w',encoding='utf-8'))
    print(a,len(L),'titles',os.path.getsize(f)//1000,'KB')
print('unique',n)
