import json,os,re,subprocess,hashlib
d=json.load(open('data/index/fa_cases_index.json'))
m=json.load(open('data/index/pdf_url_map.json'))
sel=json.load(open('data/index/corpus_selection.json'))
byurl={}
for x in d:
    for r in x.get('Resources') or []:
        byurl.setdefault(r['MediaUrl'],[]).append((x,r))
MON='January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec'
def date_of(title,stem,text):
    for src in (title, stem.replace('-',' ')):
        mm=re.search(r'(\d{1,2})\s+('+MON+r')\w*\s+(20\d\d)',src,re.I)
        if mm: return f"{mm.group(1)} {mm.group(2)} {mm.group(3)}"
    mm=re.search(r'(?:hearing|heard)[^.]{0,80}?(\d{1,2})\s+('+MON+r')\s+(20\d\d)',text[:4000],re.I)
    if mm: return f"{mm.group(1)} {mm.group(2)} {mm.group(3)}"
    mm=re.search(r'\b(\d\d)\.(\d\d)\.(\d\d)\b',title)
    if mm: return f"{mm.group(1)}/{mm.group(2)}/20{mm.group(3)} (from title, dd.mm.yy)"
    return None
def pages(p):
    info=subprocess.run(['pdfinfo',p],capture_output=True,text=True).stdout
    for l in info.splitlines():
        if l.startswith('Pages:'): return int(l.split()[1])
    return None
def entry(f):
    u=m[f]; xs=byurl[u]; x,r=xs[0]
    p='data/pdfs/'+f; t=open('data/extracted/'+f[:-4]+'.txt',errors='ignore').read()
    cases=[]
    for xx,_ in xs:
        cases.append({'participant':xx['IndividualName'],'club':xx.get('Club'),'offence_type':(xx.get('OffenceType') or {}).get('OffenceTypesName'),
          'season':(xx.get('Season') or {}).get('SeasonName'),'suspension':(' '.join(str(v) for v in [xx.get('Suspension'),(xx.get('SuspensionType') or {}).get('SuspensionTypeName')] if v not in (None,'')) or None),
          'fine_band':(xx.get('Fine') or {}).get('FineName'),'key_case':xx.get('KeyCase'),'fa_case_url':(xx.get('Url') or '').replace('http://','https://')})
    full='https:'+u if u.startswith('//') else u.replace('http://','https://')
    e={'filename':f,'source_url':full,'case_title':(r.get('Title') if r.get('Title') and not r.get('Title').endswith('.pdf') else 'The FA v '+xs[0][0]['IndividualName']),'date_note':'date as printed in the FA document title/filename (usually the hearing or decision date); null if not stated there',
       'date':date_of(r.get('Title') or '',f,t),'pages':pages(p),
       'char_count':len(t),'estimated_tokens':len(t)//4,'snippet':' '.join(t.split())[:300],
       'document_kind':'appeal_board' if 'appeal' in f.lower() else ('arbitration' if 'arbitration' in f.lower() else 'regulatory_commission'),
       'sha256':hashlib.sha256(open(p,'rb').read()).hexdigest(),'fa_index':cases}
    return e
allf=sorted(m)
full=[entry(f) for f in allf]
json.dump({'source':'https://www.thefa.com/football-rules-governance/discipline/written-reasons','index_endpoint':'https://www.thefa.com/Governance/WrittenReasons/SearchDisciplineCases','pdf_count':len(full),
  'total_pages':sum(e['pages'] or 0 for e in full),'total_chars':sum(e['char_count'] for e in full),'estimated_tokens':sum(e['char_count'] for e in full)//4,'documents':full},open('data/full_library_manifest.json','w'),indent=1,ensure_ascii=False)
corp=[]
for e in full:
    s=e['filename'][:-4]
    if s in sel:
        e=dict(e); e['corpus_category']=sel[s]; corp.append(e)
from collections import Counter
ot=Counter(); 
for e in corp:
    for c in e['fa_index']: ot[c['offence_type']]+=1
cats=Counter(e['corpus_category'] for e in corp)
stats={'pdf_count':len(corp),'total_pages':sum(e['pages'] or 0 for e in corp),'total_chars':sum(e['char_count'] for e in corp),'estimated_tokens':sum(e['char_count'] for e in corp)//4,
 'categories':dict(cats),'fa_offence_types':dict(ot),'seasons':dict(Counter(c['season'] for e in corp for c in e['fa_index'][:1]))}
json.dump({'description':'Curated Same Offence, Different Ban corpus: FA Written Reasons selected for recognisable cases and repeated FA rules with differing sanctions. Full library manifest: data/full_library_manifest.json',
  'stats':stats,'documents':corp},open('data/corpus_manifest.json','w'),indent=1,ensure_ascii=False)
print(json.dumps(stats,indent=1,ensure_ascii=False))
print('FULL',len(full),sum(e['pages'] or 0 for e in full),sum(e['char_count'] for e in full),sum(e['char_count'] for e in full)//4)
print('no date corpus',sum(1 for e in corp if not e['date']))
