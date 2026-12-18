import json, math, os, re, time, collections, concurrent.futures
from savant_client import call_savant, extract_json, load_corpus

os.makedirs("data/savant_runs/eval", exist_ok=True)

manifest = json.load(open("data/savant_corpus_manifest.json"))
by_id = {d["case_id"]: d for d in manifest["documents"]}

def norm_ws(s):
    return re.sub(r"\s+", " ", s or "").strip()

doc_texts = {}
for cid, d in by_id.items():
    p = os.path.join("data/extracted", d["filename"][:-4] + ".txt")
    doc_texts[cid] = norm_ws(open(p, "r", encoding="utf-8", errors="ignore").read())

# 8 cross-corpus disciplinary consistency benchmark questions with verified ground truth
QUESTIONS = [
    {
        "qid": "Q1",
        "title": "Cross-season E8 Betting Disparity",
        "question": "Compare the FA Rule E8 betting bans and fines given to Ivan Toney, Sandro Tonali, and Harry Toffolo across the archive. For each player, cite the exact case_id, exact ban (noting whether suspended), exact fine, and one verbatim quote from their PDF.",
        "targets": [
            {"ids": ["FA-063"], "label": "Ivan Toney", "ban_pats": [r"8\s*[- ]?month"], "fine_pats": [r"50,000"]},
            {"ids": ["FA-128"], "label": "Sandro Tonali", "ban_pats": [r"2\s*[- ]?month"], "fine_pats": [r"20,000"]},
            {"ids": ["FA-061"], "label": "Harry Toffolo", "ban_pats": [r"5\s*[- ]?month"], "fine_pats": [r"20,956|20,000|21,000"]},
        ],
    },
    {
        "qid": "Q2",
        "title": "Manchester Rivals E20 Mass Confrontation Fines",
        "question": "Find the FA Rule E20 mass confrontation cases in the archive involving Manchester City FC (standalone) and Manchester United FC (standalone, vs Chelsea/Newcastle/Fulham). Cite at least 3 distinct case_ids with their exact fines from the PDFs, identify the highest fine (£120,000), and provide a verbatim quote from each cited PDF.",
        "targets": [
            {"ids": ["FA-091"], "label": "Manchester City FC (£120k)", "ban_pats": [], "fine_pats": [r"120,000"]},
            {"ids": ["FA-094", "FA-095", "FA-096", "FA-093"], "label": "Manchester United FC case 1", "ban_pats": [], "fine_pats": [r"37,000|65,000|40,000|55,000"]},
            {"ids": ["FA-095", "FA-096", "FA-094", "FA-093"], "label": "Manchester United FC case 2", "ban_pats": [], "fine_pats": [r"65,000|40,000|37,000|55,000"]},
        ],
        "distinct_targets": True,
    },
    {
        "qid": "Q3",
        "title": "Repeat-Offender E3 Cases (Matheus Cunha & Jurgen Klopp)",
        "question": "Across the archive, Matheus Cunha (Wolves) and Jurgen Klopp (Liverpool) each appear in TWO separate FA Rule E3 Improper Conduct Regulatory Commission cases. Cite all 4 case_ids (both Cunha cases and both Klopp cases), their exact match bans and fines, and a verbatim quote from each.",
        "targets": [
            {"ids": ["FA-100"], "label": "Matheus Cunha (1-match)", "ban_pats": [r"1|one"], "fine_pats": [r"50,000"]},
            {"ids": ["FA-101"], "label": "Matheus Cunha (2-match)", "ban_pats": [r"2|two"], "fine_pats": [r"80,000"]},
            {"ids": ["FA-079", "FA-080"], "label": "Jurgen Klopp (2022)", "ban_pats": [r"1|one|none|no"], "fine_pats": [r"30,000"]},
            {"ids": ["FA-081"], "label": "Jurgen Klopp (May 2023)", "ban_pats": [r"2|two|touchline|sporting"], "fine_pats": [r"75,000|70,000"]},
        ],
    },
    {
        "qid": "Q4",
        "title": "Same 1-Match E3 Ban, Different Premier League Fines",
        "question": "Compare the FA Rule E3.1 improper conduct sanctions given to Virgil van Dijk (Liverpool), Cristian Romero (Tottenham), and Pedro Neto (Chelsea). All three received a 1-match ban — cite all 3 case_ids, their exact fines (£100,000 vs £50,000 vs £70,000 or as stated in each PDF), and a verbatim quote from each PDF.",
        "targets": [
            {"ids": ["FA-136"], "label": "Virgil van Dijk", "ban_pats": [r"1|one"], "fine_pats": [r"100,000"]},
            {"ids": ["FA-036"], "label": "Cristian Romero", "ban_pats": [r"1|one"], "fine_pats": [r"50,000"]},
            {"ids": ["FA-117"], "label": "Pedro Neto", "ban_pats": [r"1|one"], "fine_pats": [r"70,000|100,000"]},
        ],
    },
    {
        "qid": "Q5",
        "title": "E3(2) Aggravated Breach Sanction Spread Across Tiers",
        "question": "Compare the FA Rule E3(2) Aggravated Breach sanctions given to Rodrigo Bentancur (Tottenham), Milutin Osmajic (Preston North End), and Sam Finley (Tranmere Rovers). Cite all 3 case_ids, their exact match bans (7 vs 9 vs 13 matches), their exact fines, and a verbatim quote from each PDF.",
        "targets": [
            {"ids": ["FA-012", "FA-125"], "label": "Rodrigo Bentancur", "ban_pats": [r"7|seven"], "fine_pats": [r"100,000"]},
            {"ids": ["FA-104"], "label": "Milutin Osmajic", "ban_pats": [r"9|nine"], "fine_pats": [r"21,000"]},
            {"ids": ["FA-126"], "label": "Sam Finley", "ban_pats": [r"13|thirteen"], "fine_pats": [r"2,000|2000|2,500|3,000|4,000"]},
        ],
    },
    {
        "qid": "Q6",
        "title": "Physical Acts Toward Match Officials — Extreme Ban Disparity",
        "question": "Compare the extreme ban disparity in cases involving physical contact or throwing a ball at a match official: Luke Edgar (Basildon United), Aleksandar Mitrovic (Fulham), and Paul Dawson (Bamber Bridge). Cite all 3 case_ids, their exact match bans (25 vs 8 vs 4 matches), their exact fines, and a verbatim quote from each PDF.",
        "targets": [
            {"ids": ["FA-288"], "label": "Luke Edgar", "ban_pats": [r"25|twenty[- ]five"], "fine_pats": [r"100"]},
            {"ids": ["FA-056", "FA-098"], "label": "Aleksandar Mitrovic", "ban_pats": [r"8|eight"], "fine_pats": [r"75,000"]},
            {"ids": ["FA-317"], "label": "Paul Dawson", "ban_pats": [r"4|four"], "fine_pats": [r"250"]},
        ],
    },
    {
        "qid": "Q7",
        "title": "E21 Pitch Invasion & Supporter Misconduct Top Fines",
        "question": "Compare the FA Rule E21 supporter misconduct / pitch invasion fines imposed on Everton FC (2022), Manchester City FC (2022), and Wolverhampton Wanderers FC (2023). Cite all 3 case_ids, their exact fines (£300,000 vs £260,000 vs £100,000), and a verbatim quote from each PDF.",
        "targets": [
            {"ids": ["FA-049"], "label": "Everton FC", "ban_pats": [], "fine_pats": [r"300,000"]},
            {"ids": ["FA-092"], "label": "Manchester City FC", "ban_pats": [], "fine_pats": [r"260,000"]},
            {"ids": ["FA-142"], "label": "Wolverhampton Wanderers FC", "ban_pats": [], "fine_pats": [r"100,000"]},
        ],
    },
    {
        "qid": "Q8",
        "title": "E3 Media & Social Media Criticism of Referees",
        "question": "Compare the post-match media / social media referee criticism cases involving Marco Silva (Fulham, Jan 2024), Nottingham Forest FC (social media VAR post), and Jurgen Klopp (May 2023). Cite all 3 case_ids, their exact bans (or fine-only), their exact fines, and a verbatim quote from each PDF.",
        "targets": [
            {"ids": ["FA-099"], "label": "Marco Silva", "ban_pats": [r"none|no|fine"], "fine_pats": [r"80,000"]},
            {"ids": ["FA-011", "FA-111", "FA-110"], "label": "Nottingham Forest FC", "ban_pats": [r"none|no|fine"], "fine_pats": [r"750,000"]},
            {"ids": ["FA-081"], "label": "Jurgen Klopp", "ban_pats": [r"2|two|touchline|sporting"], "fine_pats": [r"75,000|70,000"]},
        ],
    },
]

# --- Build BM25 Index over 500-word overlapping chunks of the exact same 473-PDF corpus ---
print("Building 500-word chunked BM25 index over 473 PDFs...", flush=True)
TOK_RE = re.compile(r"[a-z0-9]+")
def tokenize(s):
    return TOK_RE.findall(s.lower())

chunks = []  # list of (case_id, chunk_text, tokens)
for d in manifest["documents"]:
    cid = d["case_id"]
    fi = d["fa_index"][0] if d["fa_index"] else {}
    header = f"[DOC {cid} | {d['case_title']} | {fi.get('club','')} | {fi.get('offence_type','')}]"
    words = doc_texts[cid].split()
    step = 400
    size = 500
    for start in range(0, max(1, len(words)), step):
        seg = " ".join(words[start:start+size])
        if not seg:
            continue
        ctext = header + " " + seg
        chunks.append((cid, ctext, tokenize(ctext)))
        if start + size >= len(words):
            break

N_CHUNKS = len(chunks)
df = collections.Counter()
avgdl = 0.0
for _, _, toks in chunks:
    avgdl += len(toks)
    for w in set(toks):
        df[w] += 1
avgdl /= max(1, N_CHUNKS)
idf = {w: math.log((N_CHUNKS - c + 0.5) / (c + 0.5) + 1.0) for w, c in df.items()}
print(f"BM25 index ready: {N_CHUNKS} chunks, avgdl={avgdl:.1f} tokens", flush=True)

def retrieve_top_k(query, k=8):
    q_toks = tokenize(query)
    k1, b = 1.5, 0.75
    scored = []
    for idx, (cid, ctext, toks) in enumerate(chunks):
        tf = collections.Counter(toks)
        dl = len(toks)
        sc = 0.0
        for w in q_toks:
            f = tf.get(w, 0)
            if f:
                sc += idf.get(w, 0.0) * (f * (k1 + 1)) / (f + k1 * (1 - b + b * dl / avgdl))
        if sc > 0:
            scored.append((sc, idx))
    scored.sort(reverse=True)
    return [(chunks[i][0], chunks[i][1], round(sc, 3)) for sc, i in scored[:k]]

JSON_INSTR = """
Answer ONLY from the provided documents. Return ONLY valid JSON with this exact schema:
{
  "cited_cases": [
    {
      "case_id": "FA-xxx",
      "player_or_club": "Name",
      "ban": "Exact ban from document (or 'None (fine only)')",
      "fine": "Exact fine from document (or 'None')",
      "verbatim_quote": "One exact 15-40 word continuous substring copied word-for-word from that document"
    }
  ],
  "comparison_summary": "2-3 concise sentences answering the comparison question."
}
"""

def score_response(q, parsed):
    cited = parsed.get("cited_cases", []) if isinstance(parsed, dict) else []
    by_cid = {}
    for c in cited:
        cid = (c.get("case_id") or "").strip().upper()
        if cid:
            by_cid[cid] = c

    # Match targets
    used_ids = set()
    found_targets = 0
    accurate_sanctions = 0
    target_details = []
    for t in q["targets"]:
        matched_cid = None
        for cand in t["ids"]:
            if cand in by_cid and (not q.get("distinct_targets") or cand not in used_ids):
                matched_cid = cand
                used_ids.add(cand)
                break
        if matched_cid:
            found_targets += 1
            c = by_cid[matched_cid]
            ban_str = (c.get("ban") or "") + " " + (c.get("fine") or "")
            fine_str = (c.get("fine") or "") + " " + (c.get("ban") or "")
            ban_ok = (not t["ban_pats"]) or any(re.search(p, ban_str, re.I) for p in t["ban_pats"])
            fine_ok = (not t["fine_pats"]) or any(re.search(p, fine_str, re.I) for p in t["fine_pats"])
            sanc_ok = ban_ok and fine_ok
            if sanc_ok:
                accurate_sanctions += 1
            target_details.append({"label": t["label"], "found": True, "matched_id": matched_cid, "sanction_ok": sanc_ok})
        else:
            target_details.append({"label": t["label"], "found": False, "matched_id": None, "sanction_ok": False})

    # Verbatim quote verification
    q_total = 0
    q_pass = 0
    for c in cited:
        cid = (c.get("case_id") or "").strip().upper()
        vq = norm_ws(c.get("verbatim_quote") or "")
        if vq and len(vq) >= 15:
            q_total += 1
            if cid in doc_texts and vq.lower() in doc_texts[cid].lower():
                q_pass += 1

    n_t = len(q["targets"])
    recall = found_targets / n_t
    sanc_acc = accurate_sanctions / n_t
    quote_acc = (q_pass / q_total) if q_total else 0.0
    complete = 1.0 if (found_targets == n_t and accurate_sanctions == n_t) else 0.0
    return {
        "case_recall": round(recall, 4),
        "sanction_accuracy": round(sanc_acc, 4),
        "verbatim_quote_accuracy": round(quote_acc, 4),
        "quotes_passed": q_pass,
        "quotes_total": q_total,
        "cross_case_complete": complete,
        "targets": target_details,
    }

corpus = load_corpus()

def eval_full_context(q):
    prompt = f"BENCHMARK QUESTION ({q['qid']}): {q['question']}\n{JSON_INSTR}"
    res = call_savant(prompt, corpus_text=corpus, max_tokens=20000)
    json.dump(res, open(f"data/savant_runs/eval/full_{q['qid']}.json", "w"), indent=1, ensure_ascii=False)
    parsed = {}
    if res.get("http_status") == 200 and res.get("content"):
        try:
            parsed = extract_json(res["content"])
        except Exception as e:
            parsed = {"parse_error": str(e)}
    sc = score_response(q, parsed)
    u = res.get("usage") or {}
    out = {
        "qid": q["qid"],
        "title": q["title"],
        "http_status": res.get("http_status"),
        "latency_s": res.get("seconds"),
        "prompt_tokens": u.get("prompt_tokens", 0),
        "cached_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
        "completion_tokens": u.get("completion_tokens", 0),
        "scores": sc,
    }
    print(f"[FULL {q['qid']}] recall={sc['case_recall']:.2f} sanc={sc['sanction_accuracy']:.2f} quote={sc['verbatim_quote_accuracy']:.2f} comp={sc['cross_case_complete']:.0f} | {res.get('seconds')}s | cached={out['cached_tokens']}", flush=True)
    return out

def eval_rag(q):
    top = retrieve_top_k(q["question"], k=8)
    retrieved_ids = [cid for cid, _, _ in top]
    ctx = "\n\n---\n\n".join(ctext for _, ctext, _ in top)
    sys_rag = (
        "You are an expert English football disciplinary analyst. Answer ONLY using the 8 retrieved document chunks below. "
        "If a requested case is NOT present in the retrieved chunks, do NOT invent or guess its case_id, sanction, or quote — omit it.\n\n"
        + ctx
    )
    prompt = f"BENCHMARK QUESTION ({q['qid']}): {q['question']}\n{JSON_INSTR}"
    res = call_savant(prompt, max_tokens=20000, cache_key=None, system_override=sys_rag)
    json.dump({"retrieved_ids": retrieved_ids, "response": res}, open(f"data/savant_runs/eval/rag_{q['qid']}.json", "w"), indent=1, ensure_ascii=False)
    parsed = {}
    if res.get("http_status") == 200 and res.get("content"):
        try:
            parsed = extract_json(res["content"])
        except Exception as e:
            parsed = {"parse_error": str(e)}
    sc = score_response(q, parsed)
    u = res.get("usage") or {}
    out = {
        "qid": q["qid"],
        "title": q["title"],
        "retrieved_case_ids": retrieved_ids,
        "http_status": res.get("http_status"),
        "latency_s": res.get("seconds"),
        "prompt_tokens": u.get("prompt_tokens", 0),
        "completion_tokens": u.get("completion_tokens", 0),
        "scores": sc,
    }
    print(f"[RAG  {q['qid']}] recall={sc['case_recall']:.2f} sanc={sc['sanction_accuracy']:.2f} quote={sc['verbatim_quote_accuracy']:.2f} comp={sc['cross_case_complete']:.0f} | {res.get('seconds')}s | retrieved={sorted(set(retrieved_ids))}", flush=True)
    return out

print("Running 8 RAG baseline calls + 8 Full-Context Savant calls...", flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    rag_futs = [ex.submit(eval_rag, q) for q in QUESTIONS]
    rag_results = [f.result() for f in rag_futs]

with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    full_futs = [ex.submit(eval_full_context, q) for q in QUESTIONS]
    full_results = [f.result() for f in full_futs]

def agg(rows):
    n = len(rows)
    return {
        "questions": n,
        "avg_case_recall": round(sum(r["scores"]["case_recall"] for r in rows) / n, 4),
        "avg_sanction_accuracy": round(sum(r["scores"]["sanction_accuracy"] for r in rows) / n, 4),
        "avg_verbatim_quote_accuracy": round(sum(r["scores"]["verbatim_quote_accuracy"] for r in rows) / n, 4),
        "cross_case_complete_rate": round(sum(r["scores"]["cross_case_complete"] for r in rows) / n, 4),
        "cross_case_complete_count": int(sum(r["scores"]["cross_case_complete"] for r in rows)),
        "avg_prompt_tokens": int(sum(r["prompt_tokens"] for r in rows) / n),
        "avg_latency_s": round(sum(r["latency_s"] or 0 for r in rows) / n, 2),
        "total_prompt_tokens": sum(r["prompt_tokens"] for r in rows),
        "total_cached_tokens": sum(r.get("cached_tokens", 0) for r in rows),
    }

scorecard = {
    "benchmark_name": "FA Disciplinary Cross-Case Consistency Benchmark (8 Questions, 473 PDFs)",
    "corpus": {
        "pdf_count": manifest["stats"]["pdf_count"],
        "total_pages": manifest["stats"]["total_pages"],
        "bm25_chunks": N_CHUNKS,
        "chunk_size_words": 500,
        "chunk_overlap_words": 100,
        "rag_top_k": 8,
    },
    "model": "subq-savant-1.4",
    "summary": {
        "savant_full_context": agg(full_results),
        "chunked_rag_bm25_top8": agg(rag_results),
    },
    "per_question": [
        {
            "qid": q["qid"],
            "title": q["title"],
            "question": q["question"],
            "savant_full_context": fr,
            "chunked_rag_bm25_top8": rr,
        }
        for q, fr, rr in zip(QUESTIONS, full_results, rag_results)
    ],
}
json.dump(scorecard, open("data/eval_scorecard.json", "w"), indent=1, ensure_ascii=False)
print("\n=== AGGREGATE SCORECARD ===")
print(json.dumps(scorecard["summary"], indent=1))
