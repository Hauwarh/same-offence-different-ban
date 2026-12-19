# Same Offence, Different Ban

**A VAR Review Room for English football discipline.** When two players or clubs commit what looks like the same offence, do they get the same ban? This project reads **473 English FA Written Reasons PDFs together in one SubQ Savant long-context call** and finds real cases that fall under the same FA rule but ended with different bans or fines. Every comparison is shown side by side with the FA panel's own aggravating and mitigating reasons and a word-for-word quote from the official PDF.

Built by **Hauwa Ibrahim** for the Subquadratic Contextmaxxing Competition.

## Live demo

The VAR Review Room is a static site: every tab runs in the browser from pre-computed, verified SubQ Savant results, so no API key is needed to explore it.

- **Live site (GitHub Pages):** https://hauwarh.github.io/same-offence-different-ban/

![Head-to-Head hero](media/screenshots/01_matchups_hero.png)

---

## Why this needs long context

Disciplinary consistency is a *cross-document* question. To judge whether two bans are fair to compare, you have to find every similar case in the archive, read what each panel said about intent, remorse, provocation and previous record, and check the exact sanction wording. A keyword search that returns a handful of chunks can find one or two similar cases, but it cannot reliably find the second, third and fourth precedent, or confirm that no comparable case was missed.

SubQ Savant (`subq-savant-1.4`, 4M-token context window) read the whole archive in a single prompt, so it could compare cases across seasons and tiers directly.

## The numbers

| Item | Value |
|---|---|
| FA Written Reasons PDFs read together | **473** |
| Pages | **3,875** |
| Characters | 7,219,696 |
| Exact `subq-savant-1.4` prompt tokens (API `usage.prompt_tokens`, first call) | **1,552,928** |
| Prompt cache hit rate on later calls | **99.96–99.98%** |
| Seasons covered | 2021–22 to 2026–27 (the full public FA archive) |
| Head-to-Head matchups | 10 |
| "You Be the Panel" game cases | 10 |
| Cross-archive insights | 5 |
| Quotes verified word-for-word against the PDF text | **30/30 (100%)** |
| PDF links matched to the FA source manifest | **30/30 (100%)** |

Source: The FA's published [Written Reasons](https://www.thefa.com/football-rules-governance/discipline/written-reasons). The FA lists 911 PDFs in total; the 473-document corpus starts with 142 curated high-profile cases, adds the remaining cases of the main misconduct, violent conduct and mass-confrontation offence types, then adds further aggravated-breach, betting and serious-foul-play cases, so similar offences with different sanctions can be compared across seasons and tiers.

## Savant full context vs. chunked retrieval (BM25 RAG)

Both systems used the **same model** (`subq-savant-1.4`) and the **same 8 cross-case questions** over the same 473 PDFs. The only difference is what each one got to read: Savant read the whole archive; the baseline got the 8 highest-ranked chunks from a BM25 keyword search over 2,775 overlapping 500-word chunks.

| Metric | SubQ Savant full context | BM25 Top-8 chunked RAG |
|---|---|---|
| Multi-case recall | **100.0%** | 46.9% |
| Exact sanction accuracy | **100.0%** | 19.8% |
| Verbatim quote accuracy | **93.8%** | 75.0% |
| Cross-case complete questions | **8/8 (100%)** | **0/8 (0%)** |
| Average prompt tokens | 1,551,946 | 5,642 |
| Average latency | 89.48 s | 21.33 s |

**What this means in plain language:** the retrieval baseline is faster and cheaper, but on questions that need several precedents it found fewer than half of the relevant cases and reported the exact sanction correctly about one time in five. It never answered a cross-case question completely (0 of 8). Reading everything at once costs more tokens, but it is what makes a consistency check trustworthy.

Full results: [`data/eval_scorecard.json`](data/eval_scorecard.json). Raw model outputs: [`data/savant_runs/eval/`](data/savant_runs/eval/).

## The web app: VAR Review Room // Matchday Broadcast

A zero-backend static site (plain HTML, CSS and JavaScript) in [`docs/`](docs/), ready for GitHub Pages or Vercel. Dark stadium-broadcast design, works on desktop and phone.

| 01 Head-to-Head | 02 You Be the Panel |
|---|---|
| ![Matchup card](media/screenshots/01b_matchup_card.png) | ![Panel game](media/screenshots/02_panel_game.png) |
| **03 Precedent Explorer** | **04 Savant vs RAG** |
| ![Precedent Explorer](media/screenshots/03_precedent_explorer.png) | ![Scorecard](media/screenshots/04_savant_scorecard.png) |

1. **Head-to-Head ("Tale of the Tape")**: 10 split-screen matchup cards. Each shows both sanctions, the incident summaries, the panel's aggravating and mitigating factors, a "What was the same" / "Why the panel differed" strip, and an expandable drawer with the verbatim PDF quotes and links to the official `thefa.com` PDFs. Filter by category or search by player, club or rule.
2. **You Be the Panel**: sit in the FA Regulatory Commission chair for 10 real cases. Read the neutral case dossier, pick one of four sanctions, then watch the VAR verdict reveal the real sanction, the verbatim PDF quote and why the panel decided it. Ends with a commission report, a panelist archetype, and a shareable score card.
3. **Precedent Explorer**: 5 cross-archive patterns Savant found across all 473 rulings, plus a searchable database of every ruling (filter by offence, suspension, fine band or season), each with its official FA PDF link.
4. **Savant vs RAG Scorecard**: the benchmark above, with an inspector for each of the 8 questions showing the ground truth and both systems' answers side by side.

| VAR verdict reveal | Final commission report | Mobile |
|---|---|---|
| ![Reveal](media/screenshots/02b_panel_reveal.png) | ![Report](media/screenshots/02c_panel_report.png) | ![Mobile](media/screenshots/05_mobile_matchups.png) |

More screenshots: [`media/screenshots/`](media/screenshots/).

## The 10 Head-to-Head matchups

| # | Matchup | Case A | Case B | Difference |
|---|---|---|---|---|
| M01 | Tunnel abuse | James Beadle: 1-match ban, £12,500 | Ryan Ledson: 3-match suspension, £7,000 | 1 vs 3 matches |
| M02 | Same offence, same ban, double the fine | Cristian Romero: 1-match suspension, £50,000 | Virgil van Dijk: 1-match suspension, £100,000 | £50k vs £100k |
| M03 | Discriminatory abuse | Milutin Osmajić: 9-match suspension, £21,000 | Stanley Ashbee: 6-match suspension, £650 | 9 vs 6 matches |
| M04 | Aggravated breach | Rodrigo Bentancur: 7-match suspension, £100,000 | Aaron Amadi-Holloway: 8-match suspension, £600 | 7 vs 8 matches |
| M05 | Ball thrown at referee | Luke Edgar: 25-match suspension, £100 | Paul Dawson: 4-match ban, £250 | 25 vs 4 matches |
| M06 | Unseen violence | Kyle O'Connor-Ajayi: 8-match suspension, £350 | Liam Noble: 4-match suspension, £220 | 8 vs 4 matches |
| M07 | E20 mass confrontation | Manchester City: £120,000 fine | Manchester United: £37,000 fine | £120k vs £37k |
| M08 | Touchline conduct | Jürgen Klopp: 2-match touchline ban, £75,000 | Marco Silva: no ban, £80,000 | ban vs fine only |
| M09 | Betting | Ivan Toney: 8-month ban, £50,000 | Sandro Tonali: 2-month suspended ban, £20,000 | 8 months vs 2 months suspended |
| M10 | Pitch invasions | Everton: £300,000 fine | Manchester City: £260,000 fine | £300k vs £260k |

Data: [`data/matchups.json`](data/matchups.json).

### Fair framing

A different ban is **not**, by itself, evidence of unfairness. FA panels weigh things like intent, remorse, provocation, previous record, the level of the game and cooperation with the investigation. So every matchup in this project shows:

- **What was the same** between the two cases,
- **Why the panel differed**, using the aggravating and mitigating reasons the FA Commissions themselves wrote, and
- the **exact quoted paragraph** from each official PDF, with its paragraph reference and a link to the PDF on `thefa.com`.

## Demo video

[`media/demo_final_narrated_v2.mp4`](media/demo_final_narrated_v2.mp4): an 85-second narrated 1080p sports-broadcast walkthrough (1920×1080, 30 fps, H.264 + AAC stereo) recorded from the live app. It opens cold on a real stadium crowd roar and a referee's whistle, then a calm British narrator talks through five beats, with lower-third captions so it also works on muted autoplay.

| Time | Beat |
|---|---|
| 0:00–0:06 | Cold open: stadium crowd roar, referee whistle and title card |
| 0:06–0:30 | The problem and the archive: two similar cases side by side, then all 473 FA Written Reasons PDFs (3,875 pages, 1,552,928 tokens) read together in one Savant call |
| 0:30–0:46 | Head-to-Head: matchup cards with PDF receipts, Romero vs van Dijk and Toney vs Tonali |
| 0:46–0:56 | You Be the Panel: Ronaldo at Goodison Park, then the VAR verdict reveal |
| 0:56–1:14 | Precedent Explorer across all 473 rulings, then the Savant vs RAG scorecard |
| 1:14–1:25 | Broadcast outro |

## Reproducing the project

Requirements: Python 3, `curl`, `poppler-utils` (`pdftotext`, `pdfinfo`), `ffmpeg`, and a SubQ API key in `SUBQ_API_KEY` for the Savant calls. Run everything from the repository root.

The large source files are **not** stored in git: `data/pdfs/` (226 MB), `data/extracted/` and `data/savant_corpus.txt` (7 MB). Steps 1–3 rebuild them. The FA case index (`data/index/`) and all manifests and verified results are included.

```bash
# 1. Download every FA Written Reasons PDF listed in data/index/fa_cases_index.json (911 PDFs)
python3 download.py

# 2. Extract text from each PDF (layout mode, as used for verification)
mkdir -p data/extracted
for f in data/pdfs/*.pdf; do pdftotext -layout "$f" "data/extracted/$(basename "$f" .pdf).txt"; done

# 3. Build the manifests and the single long-context corpus
python3 select_corpus.py          # curated selection -> data/index/corpus_selection.json
python3 build_manifest.py         # -> data/full_library_manifest.json, data/corpus_manifest.json
python3 build_savant_corpus.py    # -> data/savant_corpus.txt (473 docs), data/savant_corpus_manifest.json

# 4. Ask SubQ Savant (needs SUBQ_API_KEY)
python3 run_matchups.py           # 10 Head-to-Head matchups -> data/matchups.json
python3 run_panel_and_insights.py # 10 panel game cases + 5 insights -> data/panel_game.json, data/insights.json
python3 run_eval.py               # Savant full context vs BM25 top-8 RAG -> data/eval_scorecard.json
python3 finish_eval.py            # completes/repairs any eval calls that hit rate limits, rewrites the scorecard

# 5. Verify every quote word-for-word against the extracted PDF text, and every PDF link
python3 verify_receipts.py        # expect 30/30 quotes and 30/30 URLs

# 6. Build the static site into docs/
./webapp/build_site.sh

# 7. View it locally
python3 -m http.server 8000 --directory docs   # open http://localhost:8000/
```

Notes:
- `savant_client.py` handles the Savant API calls (streaming, `prompt_cache_key`, `x-session-id`). `retry_eval.py` retries individual failed eval questions.
- Savant re-runs will not reproduce the exact same wording, because the model's temperature is fixed; the verified JSON files in `data/` are the checked results used by the app.
- `webapp/build_data.py` bundles the verified JSON into `docs/data/site_data.json`. `webapp/verify_site.py` runs the Playwright browser checks (needs Playwright and Chrome).
- The demo video is rebuilt with `media/record_demo.py` (records the live app; needs `docs/` served locally), `media/make_cards.py` (title and outro cards), `media/make_audio.py` (synthesized soundtrack) and `media/assemble_demo.py` (captions, cuts and final mux).

## Repository layout

```
data/
  index/                      FA case index and PDF URL map
  *_manifest.json             library, curated and Savant corpus manifests
  matchups.json               10 verified Head-to-Head matchups
  panel_game.json             10 verified "You Be the Panel" cases
  insights.json               5 cross-archive insights
  eval_scorecard.json         Savant vs BM25 RAG benchmark
  savant_runs/                raw Savant outputs
webapp/                       app source and build/verification scripts
docs/                         deployable static site (GitHub Pages / Vercel)
media/screenshots/            app screenshots
media/demo_final_narrated_v2.mp4  85-second narrated demo video
```

## Data and fairness note

All sanctions and quotes come from the FA's own published written reasons. Quotes are checked as whitespace-normalized substrings of the extracted PDF text. This project compares published decisions; it does not allege bias by the FA or by any panel.
