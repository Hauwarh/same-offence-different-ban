import json, os, concurrent.futures
from savant_client import call_savant, extract_json, load_corpus

PROMPT_PANEL = """Using the FULL archive of 473 FA Written Reasons PDFs in your context, create EXACTLY 10 engaging "You Be the Panel" interactive disciplinary game cases for football fans.

REQUIREMENTS:
1. Pick 10 real, compelling, high-profile cases from the archive (spanning Premier League, EFL, WSL, and FA Cup/non-league where dramatic) — include recognizable names such as Cristiano Ronaldo, Virgil van Dijk, Rodrigo Bentancur, Jurgen Klopp, Ivan Toney, Aleksandar Mitrovic, Arne Slot / Liverpool, Nottingham Forest (social media/VAR), Mohammed Kudus, Sandro Tonali, Reece James, Matheus Cunha, or David Coote.
2. Cover diverse offence categories (E3 Improper Conduct, E3(2) Aggravated Breach, Violent Conduct, E20 Mass Confrontation, E3 Media/Social Media Comments, E8 Betting).
3. For each case:
   - Write a neutral, broadcast-style case_brief (2-3 plain-English sentences) describing the incident and key mitigating/aggravating context WITHOUT revealing the actual ban or fine!
   - Provide 4 plausible options (ban + fine combinations), where EXACTLY ONE option (at correct_index, 0-3) is the exact real FA sanction from the PDF text. Vary correct_index across 0, 1, 2, 3.
   - Provide exact_quote: ONE verbatim substring (15-45 words) copied WORD-FOR-WORD from the PDF text, with ref (e.g. "Para 24").
   - Provide why_panel_decided: 2 plain-language sentences explaining the panel's actual reasoning fairly.

Return ONLY valid JSON:
{
  "cases": [
    {
      "game_id": "G01",
      "case_id": "FA-xxx",
      "title": "Short broadcast-style case title",
      "player_or_club": "Exact name",
      "club": "Club name",
      "date": "Date from PDF",
      "rule": "Exact FA Rule",
      "category": "Category name",
      "case_brief": "Neutral 2-3 sentence brief without revealing the sanction.",
      "options": [
        "Option A (e.g. 1-match ban + £50,000 fine)",
        "Option B",
        "Option C",
        "Option D"
      ],
      "correct_index": 1,
      "actual_sanction": "Exact real FA sanction from the PDF text",
      "exact_quote": {"quote": "Exact verbatim substring from PDF text", "ref": "Para X"},
      "why_panel_decided": "2 plain-language sentences explaining why the panel chose that sanction."
    }
  ]
}
"""

PROMPT_INSIGHTS = """Using the FULL archive of 473 FA Written Reasons PDFs in your context, synthesize 5 concrete, evidence-backed Corpus-Wide Disciplinary Consistency Insights that can ONLY be discovered by reading all 473 cases together across seasons (2021-22 to 2026-27).

Cover themes such as:
1. Sanction ranges & disparity spread under the same FA Rule (e.g. E3.1, E3.2, E8, E20)
2. Early guilty plea / admission discount patterns vs contested charges
3. Repeat-offender / prior disciplinary record escalations (including clubs like Chelsea/Man United/Nottingham Forest or repeat individuals)
4. Premier League vs EFL / non-league fine scaling (how fines scale with wages/club tier while match bans stay similar — or diverge)
5. Appeal Board interventions & precedent citations across seasons

For each insight, cite 3-5 specific real case_ids (FA-xxx) from the archive with exact sanctions from the PDFs, plus a punchy headline metric/stat and a fair, balanced plain-English explanation.

Return ONLY valid JSON:
{
  "insights": [
    {
      "insight_id": "I01",
      "title": "Punchy insight title",
      "metric_badge": "Short stat badge (e.g. '1 to 25 matches' or 'Up to 33% reduction')",
      "summary": "2-3 plain-English sentences summarizing the cross-archive finding.",
      "evidence": [
        {"case_id": "FA-xxx", "label": "Short case name", "sanction": "Exact sanction from PDF", "note": "1-sentence evidence note"}
      ],
      "fair_takeaway": "1-2 sentences explaining the structural/guideline reason behind this pattern."
    }
  ]
}
"""

corpus = load_corpus()

def run_one(name, prompt, out_raw, out_json, key):
    print(f"[{name}] calling Savant...", flush=True)
    res = call_savant(prompt, corpus_text=corpus, max_tokens=28000)
    json.dump(res, open(out_raw, "w"), indent=1, ensure_ascii=False)
    u = res.get("usage") or {}
    cached = (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
    print(f"[{name}] HTTP {res.get('http_status')} | {res.get('seconds')}s | prompt={u.get('prompt_tokens')} cached={cached} compl={u.get('completion_tokens')} finish={res.get('finish_reason')}", flush=True)
    if res.get("http_status") == 200 and res.get("content"):
        parsed = extract_json(res["content"])
        json.dump(parsed, open(out_json, "w"), indent=1, ensure_ascii=False)
        print(f"[{name}] parsed {len(parsed.get(key, []))} items", flush=True)
    else:
        print(f"[{name}] ERROR: {res.get('error')}", flush=True)

with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
    f1 = ex.submit(run_one, "panel_game", PROMPT_PANEL, "data/savant_runs/panel_game_raw.json", "data/panel_game.json", "cases")
    f2 = ex.submit(run_one, "insights", PROMPT_INSIGHTS, "data/savant_runs/insights_raw.json", "data/insights.json", "insights")
    f1.result()
    f2.result()
