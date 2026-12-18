import json, os, re, collections

full = json.load(open('data/full_library_manifest.json'))['documents']
curated = json.load(open('data/corpus_manifest.json'))['documents']
curated_map = {d['filename']: d['corpus_category'] for d in curated}

INCLUDE_ALL_OTS = {
    'E3 - Improper Conduct',
    'E20 - Failure to ensure players and/or officials conducted themselves in an orderly fashion',
    'Violent Conduct',
    'E3 - Violent Conduct',
    'E3 Abusive and or insulting words and or gestures',
    'E3 - Threatening language and/or behaviour',
    'E3 - Successful Deception of a Match Official',
    'Standard Punishment Clearly Insufficient',
    'Spitting',
}

selected = []
seen = set()

def add_doc(d, cat=None):
    if d['filename'] in seen:
        return
    seen.add(d['filename'])
    ot = (d['fa_index'][0]['offence_type'] or 'Other') if d['fa_index'] else 'Other'
    dd = dict(d)
    dd['corpus_category'] = cat or curated_map.get(d['filename']) or ot
    selected.append(dd)

# 1. All 142 curated high-profile PDFs first
for d in curated:
    add_doc(d, d['corpus_category'])

# 2. All remaining docs in INCLUDE_ALL_OTS
for d in full:
    ot = (d['fa_index'][0]['offence_type'] or '') if d['fa_index'] else ''
    if ot in INCLUDE_ALL_OTS:
        add_doc(d, ot)

# 3. Additional E3(2) Aggravated Breach (up to 35 more, preferring shorter/medium-sized diverse bans)
e32_rem = [d for d in full if d['filename'] not in seen and d['fa_index'] and d['fa_index'][0]['offence_type'] == 'E3 (2) - Improper Conduct "Aggravated" breach']
e32_rem.sort(key=lambda d: d['estimated_tokens'])
for d in e32_rem[:35]:
    add_doc(d, 'E3(2) - Improper Conduct aggravated breach')

# 4. Additional E8 Betting (up to 35 more, excluding giant >30k token outlier)
e8_rem = [d for d in full if d['filename'] not in seen and d['fa_index'] and d['fa_index'][0]['offence_type'] == 'E8 - Failure to comply with FA Betting Regulations' and d['estimated_tokens'] < 25000]
e8_rem.sort(key=lambda d: d['estimated_tokens'])
for d in e8_rem[:35]:
    add_doc(d, 'E8 - FA Betting Regulations')

# 5. Recognisable Serious Foul Play (up to 35, preferring PL/EFL/WSL or shorter)
sfp_rem = [d for d in full if d['filename'] not in seen and d['fa_index'] and d['fa_index'][0]['offence_type'] == 'Serious Foul Play']
PL_CLUBS = ('Arsenal', 'Liverpool', 'Manchester', 'Chelsea', 'Tottenham', 'Everton', 'Newcastle', 'Aston Villa', 'West Ham', 'Crystal Palace', 'Brentford', 'Bournemouth', 'Brighton', 'Fulham', 'Wolverhampton', 'Nottingham Forest', 'Southampton', 'Leicester', 'Ipswich', 'Leeds', 'Burnley', 'Sheffield', 'Sunderland', 'Women')
sfp_rem.sort(key=lambda d: (0 if any(c in (d['fa_index'][0].get('club') or '') for c in PL_CLUBS) else 1, d['estimated_tokens']))
for d in sfp_rem[:35]:
    add_doc(d, 'Serious Foul Play')

# Assign clean FA-001 .. FA-NNN IDs and build savant_corpus.txt
parts = []
manifest_docs = []
total_chars = 0
total_pages = 0

for idx, d in enumerate(selected, 1):
    cid = f"FA-{idx:03d}"
    d['case_id'] = cid
    txt_path = os.path.join('data/extracted', d['filename'][:-4] + '.txt')
    raw = open(txt_path, errors='ignore').read()
    # Clean excessive blank lines and trailing spaces while preserving verbatim text
    lines = [re.sub(r'[ \t]+$', '', ln) for ln in raw.splitlines()]
    cleaned = re.sub(r'\n{3,}', '\n\n', '\n'.join(lines)).strip()
    fi = d['fa_index'][0] if d['fa_index'] else {}
    header = (
        f"=== DOC [{cid}] | {d['case_title']} | DATE: {d.get('date') or fi.get('season') or 'Unknown'} "
        f"| CLUB: {fi.get('club') or 'Unknown'} | RULE: {fi.get('offence_type') or 'Unknown'} "
        f"| INDEX_BAN: {fi.get('suspension') or 'None'} | INDEX_FINE: {fi.get('fine_band') or 'None'} "
        f"| URL: {d['source_url']} ==="
    )
    block = header + "\n" + cleaned + "\n=== END DOC [" + cid + "] ===\n"
    parts.append(block)
    total_chars += len(block)
    total_pages += d.get('pages') or 0
    manifest_docs.append(d)

corpus_text = "\n".join(parts)
open('data/savant_corpus.txt', 'w').write(corpus_text)

cats = collections.Counter(d['corpus_category'] for d in manifest_docs)
ots = collections.Counter((d['fa_index'][0]['offence_type'] if d['fa_index'] else 'Unknown') for d in manifest_docs)
seasons = collections.Counter((d['fa_index'][0]['season'] if d['fa_index'] else 'Unknown') for d in manifest_docs)

out = {
    'description': 'SubQ Savant single-call long-context corpus of English FA Written Reasons PDFs',
    'stats': {
        'pdf_count': len(manifest_docs),
        'total_pages': total_pages,
        'total_chars': total_chars,
        'estimated_tokens': total_chars // 4,
        'corpus_file_bytes': os.path.getsize('data/savant_corpus.txt'),
        'categories': dict(cats),
        'fa_offence_types': dict(ots),
        'seasons': dict(seasons),
    },
    'documents': manifest_docs,
}
json.dump(out, open('data/savant_corpus_manifest.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps(out['stats'], indent=1, ensure_ascii=False))
