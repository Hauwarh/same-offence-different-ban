import json, os, time, requests

API_URL = "https://api.subq.ai/v1/chat/completions"
MODEL = "subq-savant-1.4"
CACHE_KEY = "sodb-fa473-v1"

SYSTEM_PREFIX = (
    "You are an expert English football disciplinary analyst and legal researcher examining a complete "
    "multi-season archive of 473 official English FA Independent Regulatory Commission and Appeal Board "
    "Written Reasons PDFs (2021-22 through 2026-27 seasons).\n"
    "RULES:\n"
    "1. Ground every single claim, ban, fine, rule, and mitigating/aggravating factor ONLY in the provided documents.\n"
    "2. Always cite the exact case_id (e.g., FA-001) shown in === DOC [FA-xxx] | ... ===.\n"
    "3. Every verbatim quote MUST be copied word-for-word from the exact document text (no paraphrasing, no ellipses inventing text).\n"
    "4. Frame every comparison fairly and objectively: explain BOTH why the offences are genuinely comparable AND the mitigating/aggravating reasons the FA panel cited for the different sanction.\n"
    "5. Output ONLY valid JSON (no markdown fences, no extra prose outside the JSON).\n\n"
    "--- BEGIN FA WRITTEN REASONS ARCHIVE ---\n"
)

def load_corpus():
    return open("data/savant_corpus.txt", "r", encoding="utf-8").read()

def call_savant(user_prompt, corpus_text=None, max_tokens=32000, cache_key=CACHE_KEY, timeout_read=900, system_override=None):
    if system_override is not None:
        sys_content = system_override
    else:
        if corpus_text is None:
            corpus_text = load_corpus()
        sys_content = SYSTEM_PREFIX + corpus_text
    messages = [
        {"role": "system", "content": sys_content},
        {"role": "user", "content": user_prompt},
    ]
    payload = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 1,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    headers = {
        "Authorization": "Bearer " + os.environ["SUBQ_API_KEY"],
        "Content-Type": "application/json",
    }
    if cache_key:
        payload["prompt_cache_key"] = cache_key
        headers["x-session-id"] = cache_key
    t0 = time.time()
    first_tok_s = None
    out = []
    usage = None
    finish_reason = None
    resp = requests.post(API_URL, headers=headers, json=payload, timeout=(60, timeout_read), stream=True)
    status = resp.status_code
    if status != 200:
        return {"http_status": status, "error": resp.text[:1000], "seconds": round(time.time() - t0, 2)}
    for line in resp.iter_lines():
        if not line or not line.startswith(b"data:"):
            continue
        dd = line[5:].strip()
        if dd == b"[DONE]":
            break
        try:
            q = json.loads(dd)
        except Exception:
            continue
        if q.get("usage"):
            usage = q["usage"]
        for ch in q.get("choices", []):
            delta = ch.get("delta") or {}
            c = delta.get("content")
            if c:
                if first_tok_s is None:
                    first_tok_s = round(time.time() - t0, 2)
                out.append(c)
            if ch.get("finish_reason"):
                finish_reason = ch["finish_reason"]
    return {
        "http_status": status,
        "content": "".join(out),
        "usage": usage,
        "finish_reason": finish_reason,
        "seconds": round(time.time() - t0, 2),
        "first_content_s": first_tok_s,
    }

def extract_json(text):
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1]
        if t.endswith("```"):
            t = t[:-3].strip()
    for open_c, close_c in (("{", "}"), ("[", "]")):
        i = t.find(open_c)
        j = t.rfind(close_c)
        if i != -1 and j != -1 and j > i:
            try:
                return json.loads(t[i:j+1])
            except Exception:
                pass
    return json.loads(t)