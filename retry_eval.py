import json, time
from run_eval import QUESTIONS, eval_full_context, score_response, agg, manifest, N_CHUNKS

sc = json.load(open("data/eval_scorecard.json"))
qmap = {q["qid"]: q for q in QUESTIONS}

full_results = []
rag_results = []
for row in sc["per_question"]:
    qid = row["qid"]
    fr = row["savant_full_context"]
    rr = row["chunked_rag_bm25_top8"]
    rag_results.append(rr)
    if fr.get("http_status") != 200:
        print(f"Retrying FULL {qid} (prev status={fr.get('http_status')})...", flush=True)
        for attempt in range(3):
            fr = eval_full_context(qmap[qid])
            if fr.get("http_status") == 200:
                break
            print(f"  retry {attempt+1} failed status={fr.get('http_status')}, sleeping 15s...", flush=True)
            time.sleep(15)
        time.sleep(3)
    full_results.append(fr)

sc["summary"] = {
    "savant_full_context": agg(full_results),
    "chunked_rag_bm25_top8": agg(rag_results),
}
sc["per_question"] = [
    {
        "qid": q["qid"],
        "title": q["title"],
        "question": q["question"],
        "savant_full_context": fr,
        "chunked_rag_bm25_top8": rr,
    }
    for q, fr, rr in zip(QUESTIONS, full_results, rag_results)
]
json.dump(sc, open("data/eval_scorecard.json", "w"), indent=1, ensure_ascii=False)
print("\n=== FINAL AGGREGATE SCORECARD ===")
print(json.dumps(sc["summary"], indent=1))
