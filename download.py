import json,os,re,subprocess,time,hashlib
from concurrent.futures import ThreadPoolExecutor
d=json.load(open('data/index/fa_cases_index.json'))
urls={}
for x in d:
    for r in x.get('Resources') or []:
        urls.setdefault(r['MediaUrl'], r)
def fname(u):
    n=u.rstrip('/').split('/')[-1]
    n=re.sub(r'\.ashx$','',n)
    return re.sub(r'[^A-Za-z0-9._-]+','-',n)[:150]+'.pdf'
names={}
for u in urls:
    f=fname(u)
    if f in names and names[f]!=u: f=f[:-4]+'-'+hashlib.md5(u.encode()).hexdigest()[:6]+'.pdf'
    names[f]=u
json.dump({f:u for f,u in names.items()},open('data/index/pdf_url_map.json','w'),indent=1)
def dl(item):
    f,u=item; p='data/pdfs/'+f
    if os.path.exists(p) and open(p,'rb').read(5)==b'%PDF-': return (f,'cached')
    full='https:'+u if u.startswith('//') else u.replace('http://','https://')
    for a in range(3):
        r=subprocess.run(['curl','-sSL','-m','120','-A','Mozilla/5.0','-o',p,'-w','%{http_code}',full],capture_output=True,text=True)
        code=r.stdout.strip()
        if code=='200' and os.path.exists(p) and open(p,'rb').read(5)==b'%PDF-': return (f,'ok')
        time.sleep(3*(a+1))
    return (f,'fail '+code)
res=[]
with ThreadPoolExecutor(4) as ex:
    for i,x in enumerate(ex.map(dl,names.items())):
        res.append(x)
        if i%100==0: print(i,flush=True)
import collections
print(collections.Counter(s.split()[0] for _,s in res))
for f,s in res:
    if s.startswith('fail'): print(f,s)
