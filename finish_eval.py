import json, os, re, time
from savant_client import call_savant, extract_json, load_corpus

manifest = json.load(open("data/savant_corpus_manifest.json"))
by_id = {d["case_id"]: d for d in manifest["documents"]}

def norm_ws(s):
    return re.sub(r"\s+", " ", s or "").strip()

doc_texts = {
    cid: norm_ws(open(os.path.join("data/extracted", d["filename"][:-4] + ".txt"), encoding="utf-8", errors="ignore").read())
    for cid, d in by_id.items()
}

# Load QUESTIONS from run_eval.py by parsing just the block or duplicating cleanly
QUESTIONS = [
    {
        "qid": "Q1", "title": "Cross-season E8 Betting Disparity",
        "question": "Compare the FA Rule E8 betting bans and fines given to Ivan Toney, Sandro Tonali, and Harry Toffolo across the archive. For each player, cite the exact case_id, exact ban (noting whether suspended), exact fine, and one verbatim quote from their PDF.",
        "targets": [
            {"ids": ["FA-063"], "label": "Ivan Toney", "ban_pats": [r"8\s*[- ]?month"], "fine_pats": [r"50,000"]},
            {"ids": ["FA-128"], "label": "Sandro Tonali", "ban_pats": [r"2\s*[- ]?month"], "fine_pats": [r"20,000"]},
            {"ids": ["FA-061"], "label": "Harry Toffolo", "ban_pats": [r"5\s*[- ]?month"], "fine_pats": [r"20,956|20,000|21,000"]},
        ],
    },
    {
        "qid": "Q2", "title": "Manchester Rivals E20 Mass Confrontation Fines",
        "question": "Find the FA Rule E20 mass confrontation cases in the archive involving Manchester City FC (standalone) and Manchester United FC (standalone, vs Chelsea/Newcastle/Fulham). Cite at least 3 distinct case_ids with their exact fines from the PDFs, identify the highest fine (£120,000), and provide a verbatim quote from each cited PDF.",
        "targets": [
            {"ids": ["FA-091"], "label": "Manchester City FC (£120k)", "ban_pats": [], "fine_pats": [r"120,000"]},
            {"ids": ["FA-094", "FA-095", "FA-096", "FA-093"], "label": "Manchester United FC case 1", "ban_pats": [], "fine_pats": [r"37,000|65,000|40,000|55,000"]},
            {"ids": ["FA-095", "FA-096", "FA-094", "FA-093"], "label": "Manchester United FC case 2", "ban_pats": [], "fine_pats": [r"65,000|40,000|37,000|55,000"]},
        ],
        "distinct_targets": True,
    },
    {
        "qid": "Q3", "title": "Repeat-Offender E3 Cases (Matheus Cunha & Jurgen Klopp)",
        "question": "Across the archive, Matheus Cunha (Wolves) and Jurgen Klopp (Liverpool) each appear in TWO separate FA Rule E3 Improper Conduct Regulatory Commission cases. Cite all 4 case_ids (both Cunha cases and both Klopp cases), their exact match bans and fines, and a verbatim quote from each.",
        "targets": [
            {"ids": ["FA-100"], "label": "Matheus Cunha (1-match)", "ban_pats": [r"1|one"], "fine_pats": [r"50,000"]},
            {"ids": ["FA-101"], "label": "Matheus Cunha (2-match)", "ban_pats": [r"2|two"], "fine_pats": [r"80,000"]},
            {"ids": ["FA-079", "FA-080"], "label": "Jurgen Klopp (2022)", "ban_pats": [r"1|one|none|no"], "fine_pats": [r"30,000"]},
            {"ids": ["FA-081"], "label": "Jurgen Klopp (May 2023)", "ban_pats": [r"2|two|touchline|sporting"], "fine_pats": [r"75,000|70,000"]},
        ],
    },
    {
        "qid": "Q4", "title": "Same 1-Match E3 Ban, Different Premier League Fines",
        "question": "Compare the FA Rule E3.1 improper conduct sanctions given to Virgil van Dijk (Liverpool), Cristian Romero (Tottenham), and Pedro Neto (Chelsea). All three received a 1-match ban — cite all 3 case_ids, their exact fines (£100,000 vs £50,000 vs £70,000 or as stated in each PDF), and a verbatim quote from each PDF.",
        "targets": [
            {"ids": ["FA-136"], "label": "Virgil van Dijk", "ban_pats": [r"1|one"], "fine_pats": [r"100,000"]},
            {"ids": ["FA-036"], "label": "Cristian Romero", "ban_pats": [r"1|one"], "fine_pats": [r"50,000"]},
            {"ids": ["FA-117"], "label": "Pedro Neto", "ban_pats": [r"1|one"], "fine_pats": [r"70,000|100,000"]},
        ],
    },
    {
        "qid": "Q5", "title": "E3(2) Aggravated Breach Sanction Spread Across Tiers",
        "question": "Compare the FA Rule E3(2) Aggravated Breach sanctions given to Rodrigo Bentancur (Tottenham), Milutin Osmajic (Preston North End), and Sam Finley (Tranmere Rovers). Cite all 3 case_ids, their exact match bans (7 vs 9 vs 13 matches), their exact fines, and a verbatim quote from each PDF.",
        "targets": [
            {"ids": ["FA-012", "FA-125"], "label": "Rodrigo Bentancur", "ban_pats": [r"7|seven"], "fine_pats": [r"100,000"]},
            {"ids": ["FA-104"], "label": "Milutin Osmajic", "ban_pats": [r"9|nine"], "fine_pats": [r"21,000"]},
            {"ids": ["FA-126"], "label": "Sam Finley", "ban_pats": [r"13|thirteen"], "fine_pats": [r"2,000|2000|2,500|3,000|4,000"]},
        ],
    },
    {
        "qid": "Q6", "title": "Physical Acts Toward Match Officials — Extreme Ban Disparity",
        "question": "Compare the extreme ban disparity in cases involving physical contact or throwing a ball at a match official: Luke Edgar (Basildon United), Aleksandar Mitrovic (Fulham), and Paul Dawson (Bamber Bridge). Cite all 3 case_ids, their exact match bans (25 vs 8 vs 4 matches), their exact fines, and a verbatim quote from each PDF.",
        "targets": [
            {"ids": ["FA-288"], "label": "Luke Edgar", "ban_pats": [r"25|twenty[- ]five"], "fine_pats": [r"100"]},
            {"ids": ["FA-056", "FA-098"], "label": "Aleksandar Mitrovic", "ban_pats": [r"8|eight"], "fine_pats": [r"75,000"]},
            {"ids": ["FA-317"], "label": "Paul Dawson", "ban_pats": [r"4|four"], "fine_pats": [r"250"]},
        ],
    },
    {
        "qid": "Q7", "title": "E21 Pitch Invasion & Supporter Misconduct Top Fines",
        "question": "Compare the FA Rule E21 supporter misconduct / pitch invasion fines imposed on Everton FC (2022), Manchester City FC (2022), and Wolverhampton Wanderers FC (2023). Cite all 3 case_ids, their exact fines (£300,000 vs £260,000 vs £100,000), and a verbatim quote from each PDF.",
        "targets": [
            {"ids": ["FA-049"], "label": "Everton FC", "ban_pats": [], "fine_pats": [r"300,000"]},
            {"ids": ["FA-092"], "label": "Manchester City FC", "ban_pats": [], "fine_pats": [r"260,000"]},
            {"ids": ["FA-142"], "label": "Wolverhampton Wanderers FC", "ban_pats": [], "fine_pats": [r"100,000"]},
        ],
    },
    {
        "qid": "Q8", "title": "E3 Media & Social Media Criticism of Referees",
        "question": "Compare the post-match media / social media referee criticism cases involving Marco Silva (Fulham, Jan 2024), Nottingham Forest FC (social media VAR post), and Jurgen Klopp (May 2023). Cite all 3 case_ids, their exact bans (or fine-only), their exact fines, and a verbatim quote from each PDF.",
        "targets": [
            {"ids": ["FA-099"], "label": "Marco Silva", "ban_pats": [r"none|no|fine"], "fine_pats": [r"80,000"]},
            {"ids": ["FA-011", "FA-111", "FA-110"], "label": "Nottingham Forest FC", "ban_pats": [r"none|no|fine"], "fine_pats": [r"750,000"]},
            {"ids": ["FA-081"], "label": "Jurgen Klopp", "ban_pats": [r"2|two|touchline|sporting"], "fine_pats": [r"75,000|70,000"]},
        ],
    },
]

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
    by_cid = {(c.get("case_id") or "").strip().upper(): c for c in cited if (c.get("case_id") or "").strip()}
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
    return {
        "case_recall": round(found_targets / n_t, 4),
        "sanction_accuracy": round(accurate_sanctions / n_t, 4),
        "verbatim_quote_accuracy": round((q_pass / q_total) if q_total else 0.0, 4),
        "quotes_passed": q_pass,
        "quotes_total": q_total,
        "cross_case_complete": 1.0 if (found_targets == n_t and accurate_sanctions == n_t) else 0.0,
        "targets": target_details,
    }

corpus = None
full_results = []
rag_results = []

for q in QUESTIONS:
    qid = q["qid"]
    # Load FULL
    fp = f"data/savant_runs/eval/full_{qid}.json"
    fres = json.load(open(fp)) if os.path.exists(fp) else {}
    if fres.get("http_status") != 200:
        if corpus is None:
            corpus = load_corpus()
        print(f"Running FULL {qid}...", flush=True)
        prompt = f"BENCHMARK QUESTION ({qid}): {q['question']}\n{JSON_INSTR}"
        fres = call_savant(prompt, corpus_text=corpus, max_tokens=20000)
        json.dump(fres, open(fp, "w"), indent=1, ensure_ascii=False)
    fparsed = extract_json(fres["content"]) if fres.get("http_status") == 200 and fres.get("content") else {}
    fsc = score_response(q, fparsed)
    fu = fres.get("usage") or {}
    full_results.append({
        "qid": qid, "title": q["title"], "http_status": fres.get("http_status"),
        "latency_s": fres.get("seconds"),
        "prompt_tokens": fu.get("prompt_tokens", 0),
        "cached_tokens": (fu.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
        "completion_tokens": fu.get("completion_tokens", 0),
        "scores": fsc,
    })

    # Load RAG
    rp = f"data/savant_runs/eval/rag_{qid}.json"
    robj = json.load(open(rp))
    rres = robj["response"]
    rparsed = extract_json(rres["content"]) if rres.get("http_status") == 200 and rres.get("content") else {}
    rsc = score_response(q, rparsed)
    ru = rres.get("usage") or {}
    rag_results.append({
        "qid": qid, "title": q["title"], "retrieved_case_ids": robj["retrieved_ids"],
        "http_status": rres.get("http_status"),
        "latency_s": rres.get("seconds"),
        "prompt_tokens": ru.get("prompt_tokens", 0),
        "completion_tokens": ru.get("completion_tokens", 0),
        "scores": rsc,
    })
    print(f"{qid} | FULL: rec={fsc['case_recall']:.2f} sanc={fsc['sanction_accuracy']:.2f} q={fsc['verbatim_quote_accuracy']:.2f} comp={fsc['cross_case_complete']:.0f} ({fres.get('seconds')}s) || RAG: rec={rsc['case_recall']:.2f} sanc={rsc['sanction_accuracy']:.2f} q={rsc['verbatim_quote_accuracy']:.2f} comp={rsc['cross_case_complete']:.0f} ({rres.get('seconds')}s)", flush=True)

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
        "bm25_chunks": 2775,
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
            "qid": q["qid"], "title": q["title"], "question": q["question"],
            "savant_full_context": fr, "chunked_rag_bm25_top8": rr,
        }
        for q, fr, rr in zip(QUESTIONS, full_results, rag_results)
    ],
}
json.dump(scorecard, open("data/eval_scorecard.json", "w"), indent=1, ensure_ascii=False)
print("\n=== FINAL AGGREGATE SCORECARD ===")
print(json.dumps(scorecard["summary"], indent=1))
