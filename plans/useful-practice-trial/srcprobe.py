"""Usage: python -I srcprobe.py < candidates.txt   (one per line: a feed or page URL, or tg:<channel>)
Prints TSV: ok|dead|old|nofeed, source as readable, title, items in 30 days, newest date, 2 newest titles."""
import re,sys,html,datetime as d,urllib.request as u,urllib.parse as up
import xml.etree.ElementTree as E
from email.utils import parsedate_to_datetime as P
from concurrent.futures import ThreadPoolExecutor as T
sys.stdout.reconfigure(encoding='utf-8'); sys.stdin.reconfigure(encoding='utf-8')
now=d.datetime.now(d.timezone.utc)
def get(x):
    r=u.urlopen(u.Request(x,headers={'User-Agent':'Mozilla/5.0 (compatible; feed-reader/1.0)'}),timeout=25)
    return r.geturl(),r.read(6_000_000)
def clean(s):return ' '.join(html.unescape(re.sub(r'<[^>]+>',' ',s or '')).split())
def date(s):
    for f in (P,lambda v:d.datetime.fromisoformat(v.strip().replace('Z','+00:00'))):
        try:
            t=f(s); return t if t.tzinfo else t.replace(tzinfo=d.timezone.utc)
        except Exception:pass
def feed(b):
    r=E.fromstring(b); L=[]; ti=''
    for i in r.iter():
        k=i.tag.split('}')[-1]
        if k in('channel','feed') and not ti: ti=clean(next((c.text for c in i if c.tag.endswith('title')),''))
        if k in('item','entry'):
            g={c.tag.split('}')[-1]:(c.text or '') for c in i}
            L.append((date(g.get('published') or g.get('pubDate') or g.get('date') or g.get('updated') or ''),clean(g.get('title'))))
    return ti,L
def one(s):
    s=s.strip()
    try:
        if s.startswith('tg:'):
            p=get('https://t.me/s/'+s[3:])[1].decode('utf-8','replace'); t=re.search(r'og:title" content="([^"]*)',p); L=[]
            for x in re.split(r'data-post="',p)[1:]:
                a=re.search(r'<time[^>]*datetime="([^"]+)"',x); m=re.search(r'js-message_text[^>]*>(.*?)</div>',x,re.S)
                L.append((date(a.group(1)) if a else None,clean(m.group(1) if m else '')[:110]))
            ti,src=clean(t.group(1) if t else ''),s
        else:
            src,b=get(s)
            try:ti,L=feed(b)
            except E.ParseError:
                p=b.decode('utf-8','replace'); C=[up.urljoin(src,html.unescape(h.group(1))) for l in re.findall(r'<link[^>]+>',p) if re.search(r'application/(rss|atom)\+xml',l) and (h:=re.search(r'href="?([^" >]+)',l))]
                C+=[up.urljoin(src,q) for q in('/feed','/rss.xml','/feed.xml','/atom.xml','/index.xml','/rss')]
                for c in C:
                    try:
                        src2,b=get(c); ti,L=feed(b)
                        if L: src=src2; break
                    except Exception:pass
                else:return '\t'.join(['nofeed',s,'','','',''])
        D=sorted([x for x in L if x[0]],key=lambda x:x[0],reverse=True)
        if not L:return '\t'.join(['dead',s,ti,'0','','no items'])
        n=sum((now-t).days<=30 for t,_ in D); new=D[0][0].date().isoformat() if D else '?'
        st='old' if D and (now-D[0][0]).days>120 else 'ok'
        return '\t'.join([st,src,ti[:70],str(n)+('+' if n==len(L) else ''),new,' || '.join(x[1][:90] for x in (D or L)[:2])])
    except Exception as e:return '\t'.join(['dead',s,'','','',str(e)[:80]])
if __name__=='__main__':
    for r in T(8).map(one,[l for l in sys.stdin if l.strip()]):print(r,flush=True)
