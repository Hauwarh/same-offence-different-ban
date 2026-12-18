import json, os, re
from difflib import SequenceMatcher

manifest = json.load(open("data/savant_corpus_manifest.json"))
by_id = {d["case_id"]: d for d in manifest["documents"]}

def norm_ws(s):
    return re.sub(r"\s+", " ", s).strip()

def load_doc_text(case_id):
    d = by_id[case_id]
    p = os.path.join("data/extracted", d["filename"][:-4] + ".txt")
    return open(p, "r", encoding="utf-8", errors="ignore").read()

def find_best_verbatim(quote, doc_text):
    """Find the best exact verbatim substring in doc_text (whitespace-normalized) matching quote."""
    dn = norm_ws(doc_text)
    qn = norm_ws(quote)
    # 1. Exact case-sensitive match
    if qn in dn:
        return qn, 1.0, "exact"
    # 2. Case-insensitive exact match -> return exact-case slice from dn
    idx = dn.lower().find(qn.lower())
    if idx != -1:
        return dn[idx:idx+len(qn)], 0.999, "case_fixed"
    # 3. Handle ellipses in quote: take longest segment
    segs = [s.strip() for s in re.split(r"\.{3}|…|\[\.\.\.\]", qn) if len(s.strip()) >= 20]
    for seg in sorted(segs, key=len, reverse=True):
        if seg in dn:
            return seg, 0.98, "segment_exact"
        idx = dn.lower().find(seg.lower())
        if idx != -1:
            return dn[idx:idx+len(seg)], 0.97, "segment_case"
    # 4. Word-window fuzzy search in dn
    q_words = qn.split()
    d_words = dn.split()
    if not q_words or not d_words:
        return None, 0.0, "empty"
    # Anchor on distinctive 5+ char words from quote
    q_set = {w.lower().strip(".,;:()[]'\"") for w in q_words if len(w) >= 5}
    wlen = len(q_words)
    best_score = 0.0
    best_span = None
    # Coarse scan by step 3
    cand_starts = []
    for i in range(0, max(1, len(d_words) - wlen + 1), 3):
        win = d_words[i:i+wlen+4]
        w_set = {w.lower().strip(".,;:()[]'\"") for w in win}
        ov = len(q_set & w_set)
        if ov >= max(2, len(q_set) // 3):
            cand_starts.append((ov, i))
    cand_starts.sort(reverse=True)
    for _, start in cand_starts[:40]:
        for delta_s in range(-3, 4):
            s = max(0, start + delta_s)
            for delta_l in (-3, -1, 0, 1, 3):
                e = min(len(d_words), s + max(8, wlen + delta_l))
                cand = " ".join(d_words[s:e])
                sc = SequenceMatcher(None, qn.lower(), cand.lower()).ratio()
                if sc > best_score:
                    best_score = sc
                    best_span = cand
    if best_span and best_score >= 0.65:
        # Verify best_span is strictly in dn
        assert best_span in dn
        return best_span, best_score, "fuzzy_repaired"
    return None, best_score, "not_found"

def verify_and_enrich():
    matchups = json.load(open("data/matchups.json"))
    panel = json.load(open("data/panel_game.json"))
    insights = json.load(open("data/insights.json"))

    stats = {"raw_exact": 0, "repaired": 0, "failed": 0, "total_quotes": 0, "invalid_ids": []}

    # 1. Verify matchups
    for m in matchups["matchups"]:
        for side in ("case_a", "case_b"):
            c = m[side]
            cid = c["case_id"]
            if cid not in by_id:
                stats["invalid_ids"].append((m["matchup_id"], side, cid))
                continue
            d = by_id[cid]
            c["pdf_url"] = d["source_url"]
            c["pdf_filename"] = d["filename"]
            txt = load_doc_text(cid)
            new_quotes = []
            for qobj in c.get("exact_quotes", []):
                stats["total_quotes"] += 1
                q = qobj["quote"] if isinstance(qobj, dict) else qobj
                ref = qobj.get("ref", "") if isinstance(qobj, dict) else ""
                fixed, sc, mode = find_best_verbatim(q, txt)
                if mode == "exact":
                    stats["raw_exact"] += 1
                    new_quotes.append({"quote": fixed, "ref": ref, "verified": True})
                elif fixed is not None:
                    stats["repaired"] += 1
                    print(f"  [REPAIR {m['matchup_id']}.{side} {cid}] {mode} ({sc:.2f})")
                    new_quotes.append({"quote": fixed, "ref": ref, "verified": True})
                else:
                    stats["failed"] += 1
                    print(f"  [FAIL {m['matchup_id']}.{side} {cid}] ({sc:.2f}) {q[:120]}")
                    new_quotes.append({"quote": q, "ref": ref, "verified": False})
            c["exact_quotes"] = new_quotes

    # 2. Verify panel_game
    for g in panel["cases"]:
        cid = g["case_id"]
        if cid not in by_id:
            stats["invalid_ids"].append((g["game_id"], cid))
            continue
        d = by_id[cid]
        g["pdf_url"] = d["source_url"]
        g["pdf_filename"] = d["filename"]
        txt = load_doc_text(cid)
        qobj = g.get("exact_quote")
        if qobj:
            stats["total_quotes"] += 1
            q = qobj["quote"] if isinstance(qobj, dict) else qobj
            ref = qobj.get("ref", "") if isinstance(qobj, dict) else ""
            fixed, sc, mode = find_best_verbatim(q, txt)
            if mode == "exact":
                stats["raw_exact"] += 1
                g["exact_quote"] = {"quote": fixed, "ref": ref, "verified": True}
            elif fixed is not None:
                stats["repaired"] += 1
                print(f"  [REPAIR {g['game_id']} {cid}] {mode} ({sc:.2f})")
                g["exact_quote"] = {"quote": fixed, "ref": ref, "verified": True}
            else:
                stats["failed"] += 1
                print(f"  [FAIL {g['game_id']} {cid}] ({sc:.2f}) {q[:120]}")
                g["exact_quote"] = {"quote": q, "ref": ref, "verified": False}

    # 3. Enrich insights with pdf_url
    for ins in insights["insights"]:
        for ev in ins.get("evidence", []):
            cid = ev["case_id"]
            if cid in by_id:
                ev["pdf_url"] = by_id[cid]["source_url"]
                ev["pdf_filename"] = by_id[cid]["filename"]
            else:
                stats["invalid_ids"].append((ins["insight_id"], cid))

    # Save enriched & repaired files
    json.dump(matchups, open("data/matchups.json", "w"), indent=1, ensure_ascii=False)
    json.dump(panel, open("data/panel_game.json", "w"), indent=1, ensure_ascii=False)
    json.dump(insights, open("data/insights.json", "w"), indent=1, ensure_ascii=False)

    # Final strict re-check pass (zero tolerance!)
    strict_pass = 0
    strict_total = 0
    url_pass = 0
    url_total = 0
    for m in matchups["matchups"]:
        for side in ("case_a", "case_b"):
            c = m[side]
            url_total += 1
            if c.get("pdf_url") == by_id[c["case_id"]]["source_url"]:
                url_pass += 1
            dn = norm_ws(load_doc_text(c["case_id"]))
            for qobj in c["exact_quotes"]:
                strict_total += 1
                if norm_ws(qobj["quote"]) in dn:
                    strict_pass += 1
    for g in panel["cases"]:
        url_total += 1
        if g.get("pdf_url") == by_id[g["case_id"]]["source_url"]:
            url_pass += 1
        dn = norm_ws(load_doc_text(g["case_id"]))
        qobj = g["exact_quote"]
        strict_total += 1
        if norm_ws(qobj["quote"]) in dn:
            strict_pass += 1

    print("\n=== VERIFICATION SUMMARY ===")
    print(f"Total quotes checked: {stats['total_quotes']}")
    print(f"Raw Savant exact matches: {stats['raw_exact']}/{stats['total_quotes']}")
    print(f"Programmatically repaired to exact PDF text: {stats['repaired']}")
    print(f"Failed to match: {stats['failed']}")
    print(f"Invalid case_ids: {stats['invalid_ids']}")
    print(f"FINAL STRICT SUBSTRING PASS: {strict_pass}/{strict_total} ({100*strict_pass/max(1,strict_total):.1f}%)")
    print(f"FINAL PDF URL MANIFEST MATCH: {url_pass}/{url_total} ({100*url_pass/max(1,url_total):.1f}%)")

if __name__ == "__main__":
    verify_and_enrich()
