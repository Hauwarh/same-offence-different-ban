import json, os
from savant_client import call_savant, extract_json, load_corpus

os.makedirs("data/savant_runs", exist_ok=True)

PROMPT = """Using the FULL archive of 473 FA Written Reasons PDFs in your context, identify and produce EXACTLY 10 rich, verified "Same Offence, Different Ban" Head-to-Head Matchups across diverse offence categories.

REQUIREMENTS FOR THE 10 MATCHUPS:
1. Cover at least 6 distinct offence categories across the 10 matchups:
   - E3 Match Official Abuse / Touchline & Tunnel Misconduct (2 matchups)
   - E3(2) Aggravated Breach (Discriminatory Language / Social Media) (2 matchups)
   - Violent Conduct / Physical Confrontation / Dismissals (2 matchups)
   - E20 Mass Confrontation / Failing to Control Players (1 matchup)
   - E3 Media / Social Media Comments on Officiating (1 matchup)
   - E8 Betting & Integrity Regulations (1 matchup)
   - E3 Fan / Pitch / Off-Pitch Incident or E21 Supporter Misconduct (1 matchup)
2. Feature recognizable high-profile Premier League / EFL / WSL cases where natural (for example: Cristiano Ronaldo, Virgil van Dijk, Rodrigo Bentancur, Jurgen Klopp, Ivan Toney, Sandro Tonali, Harry Toffolo, Aleksandar Mitrovic & Marco Silva, Nottingham Forest / Nuno Espirito Santo, Matheus Cunha, Mohammed Kudus, Reece James, Cristian Romero, Pedro Neto, Rodri, David Coote, Milutin Osmajic, Arne Slot, Arsenal/Chelsea/Man City/Man United E20 cases, etc.) paired with genuinely comparable cases from the archive that received notably different bans and/or fines.
3. Each matchup compares Case A vs Case B where BOTH cases involve a genuinely comparable FA Rule and type of conduct, yet received notably different sanctions (different match bans, months banned, or fine levels).
4. Use 20 distinct case_ids across the 10 matchups (do not repeat a case_id).
5. CRITICAL QUOTE RULE: For every case, provide 1-2 exact_quotes copied WORD-FOR-WORD (exact continuous substring, 15 to 45 words long) from the document's extracted text in your context, with paragraph/section reference. Do NOT paraphrase or alter wording.
6. Verify the EXACT ban and EXACT fine from the written reasons text itself (the FA index only shows a fine band like "£50,000-£69,999", whereas the PDF text gives the exact figure like "£50,000" or "£100,000" — ALWAYS extract the exact sanction from the PDF text!).

Return ONLY a JSON object with this exact schema:
{
  "matchups": [
    {
      "matchup_id": "M01",
      "headline": "Punchy broadcast-style title (6-10 words)",
      "category": "Category name (e.g. Match Official Abuse, Aggravated Breach E3(2), Violent Conduct, Mass Confrontation E20, Media Comments, Betting & Integrity E8, Fan / Pitch Incident)",
      "disparity_tag": "Short badge like '1-match vs 8-match ban' or '£50k vs £100k fine' or '2-month vs 8-month ban'",
      "what_was_the_same": "2 clear plain-English sentences explaining why both offences fall under the same FA rule and comparable conduct.",
      "why_the_ban_differed": "2-3 fair, balanced plain-English sentences grounded in the panels' written reasons explaining the mitigating/aggravating factors that drove the different outcome.",
      "case_a": {
        "case_id": "FA-xxx",
        "player_or_club": "Exact name",
        "club": "Club name",
        "date": "Hearing/decision date from PDF",
        "rule": "Exact FA Rule (e.g. FA Rule E3.1)",
        "offence_category": "Offence category",
        "ban": "Exact ban from PDF text (e.g. '1-match suspension' or 'None (fine only)' or '8-month ban')",
        "fine": "Exact fine from PDF text (e.g. '£100,000' or 'None')",
        "incident_summary": "2 plain-English sentences describing what happened.",
        "exact_quotes": [
          {"quote": "Exact verbatim substring from the PDF text", "ref": "Para X"}
        ],
        "panel_reasoning": {
          "aggravating": ["Factor 1 from PDF", "Factor 2 from PDF"],
          "mitigating": ["Factor 1 from PDF", "Factor 2 from PDF"]
        }
      },
      "case_b": {
        "case_id": "FA-yyy",
        "player_or_club": "Exact name",
        "club": "Club name",
        "date": "Hearing/decision date from PDF",
        "rule": "Exact FA Rule",
        "offence_category": "Offence category",
        "ban": "Exact ban from PDF text",
        "fine": "Exact fine from PDF text",
        "incident_summary": "2 plain-English sentences describing what happened.",
        "exact_quotes": [
          {"quote": "Exact verbatim substring from the PDF text", "ref": "Para X"}
        ],
        "panel_reasoning": {
          "aggravating": ["Factor 1 from PDF"],
          "mitigating": ["Factor 1 from PDF"]
        }
      }
    }
  ]
}
"""

print("Loading 473-PDF corpus...", flush=True)
corpus = load_corpus()
print(f"Calling subq-savant-1.4 ({len(corpus)} chars)...", flush=True)
res = call_savant(PROMPT, corpus_text=corpus, max_tokens=32000)
json.dump(res, open("data/savant_runs/matchups_raw.json", "w"), indent=1, ensure_ascii=False)
print("HTTP:", res.get("http_status"), "seconds:", res.get("seconds"), "first_content_s:", res.get("first_content_s"), "finish:", res.get("finish_reason"))
print("USAGE:", json.dumps(res.get("usage")))
if res.get("http_status") == 200 and res.get("content"):
    parsed = extract_json(res["content"])
    print("Parsed matchups count:", len(parsed.get("matchups", [])))
    for m in parsed.get("matchups", []):
        print(f"  {m['matchup_id']} | {m['category']} | {m['disparity_tag']} | {m['headline']} ({m['case_a']['case_id']} vs {m['case_b']['case_id']})")
    json.dump(parsed, open("data/matchups.json", "w"), indent=1, ensure_ascii=False)
else:
    print("ERROR:", res.get("error"))
