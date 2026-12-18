"""Build the slim frontend data files for the static site from the verified Phase 2 JSON."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'data')
OUT_DIRS = [os.path.join(ROOT, 'webapp', 'data')] + [os.path.join(ROOT, a, 'data') for a in sys.argv[1:]]

def norm(s): return re.sub(r'\s+', ' ', s or '').strip()
def load(n): return json.load(open(os.path.join(D, n), encoding='utf-8'))

man = load('savant_corpus_manifest.json')
docs = {d['case_id']: d for d in man['documents']}
def text(cid):
    return norm(open(os.path.join(D, 'extracted', docs[cid]['filename'][:-4] + '.txt'), encoding='utf-8', errors='ignore').read())

def parse_content(c):
    t = (c or '').strip()
    if t.startswith('\x60\x60\x60'):
        t = t.split('\n', 1)[1]
        if t.endswith('\x60\x60\x60'): t = t[:-3].strip()
    i, j = t.find('{'), t.rfind('}')
    try: return json.loads(t[i:j+1])
    except Exception: return {'parse_error': True, 'raw': t}

cases = []
for d in man['documents']:
    fi = (d['fa_index'] or [{}])[0]
    cases.append({
        'case_id': d['case_id'], 'title': d['case_title'], 'participant': fi.get('participant'), 'club': fi.get('club'),
        'offence_type': fi.get('offence_type'), 'season': fi.get('season'), 'suspension': fi.get('suspension') or None,
        'fine_band': fi.get('fine_band'), 'date': d.get('date'), 'pages': d.get('pages'),
        'pdf_url': d['source_url'], 'filename': d['filename'], 'kind': d.get('document_kind'),
        'snippet': d.get('snippet'),
    })

ev = load('eval_scorecard.json')
for q in ev['per_question']:
    qid = q['qid']
    f = json.load(open(os.path.join(D, 'savant_runs', 'eval', 'full_' + qid + '.json')))
    r = json.load(open(os.path.join(D, 'savant_runs', 'eval', 'rag_' + qid + '.json')))
    for side, raw in (('savant_full_context', f), ('chunked_rag_bm25_top8', r.get('response', {}))):
        out = parse_content(raw.get('content'))
        cited = out.get('cited_cases', []) if isinstance(out, dict) else []
        for c in cited:
            cid = (c.get('case_id') or '').strip().upper()
            vq = norm(c.get('verbatim_quote'))
            c['quote_verified'] = bool(cid in docs and len(vq) >= 15 and vq.lower() in text(cid).lower())
            c['pdf_url'] = docs[cid]['source_url'] if cid in docs else None
        q[side]['output'] = out
    q['chunked_rag_bm25_top8']['retrieved_case_ids'] = r.get('retrieved_ids')
    q['ground_truth'] = [{'label': t['label'], 'matched_id': t.get('matched_id')} for t in q['savant_full_context']['scores']['targets']]

matchups = load('matchups.json')
panel = load('panel_game.json')
insights = load('insights.json')

qstats = {'total': 0, 'pass': 0}
def check(cid, q):
    qstats['total'] += 1
    ok = norm(q) in text(cid)
    qstats['pass'] += ok
    return ok
for m in matchups['matchups']:
    for s in ('case_a', 'case_b'):
        for qq in m[s]['exact_quotes']:
            qq['verified'] = check(m[s]['case_id'], qq['quote'])
for g in panel['cases']:
    g['exact_quote']['verified'] = check(g['case_id'], g['exact_quote']['quote'])

site_stats = {
    'pdf_count': man['stats']['pdf_count'], 'total_pages': man['stats']['total_pages'],
    'savant_prompt_tokens': json.load(open(os.path.join(D, 'savant_runs', 'matchups_raw.json')))['usage']['prompt_tokens'],
    'quotes_total': qstats['total'], 'quotes_verified': qstats['pass'],
    'seasons': '2021-22 to 2026-27',
}
bundle = {'stats': site_stats, 'cases': cases, 'matchups': matchups['matchups'], 'panel': panel['cases'],
          'insights': insights['insights'], 'eval': ev}
for od in OUT_DIRS:
    os.makedirs(od, exist_ok=True)
    json.dump(bundle, open(os.path.join(od, 'site_data.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(json.dumps(site_stats), 'bytes', os.path.getsize(os.path.join(OUT_DIRS[0], 'site_data.json')))
for q in ev['per_question']:
    print(q['qid'], 'full cited', len(q['savant_full_context']['output'].get('cited_cases', [])), 'rag cited', len(q['chunked_rag_bm25_top8']['output'].get('cited_cases', [])))
