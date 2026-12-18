/* Same Offence, Different Ban — VAR Review Room (static, zero backend) */
(function () {
  'use strict';
  var DATA = null;
  var CASES = {};
  var app = document.getElementById('app');

  // ---------- helpers ----------
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function fmt(n) { return Number(n || 0).toLocaleString('en-GB'); }
  function pct(x) { return (Number(x || 0) * 100).toFixed(1) + '%'; }
  function noneish(s) { return !s || /^none/i.test(String(s).trim()); }
  function caseOf(id) { return CASES[id] || null; }
  function pdfOf(id, fallback) { var c = caseOf(id); return (c && c.pdf_url) || fallback || '#'; }
  function pdfLink(url, label) {
    return '<a class="pdf-link" href="' + esc(url) + '" target="_blank" rel="noopener">' + esc(label || 'Open official FA PDF') + ' ↗</a>';
  }
  var toastT;
  function toast(msg) {
    var t = document.getElementById('toast');
    t.textContent = msg; t.classList.add('show');
    clearTimeout(toastT); toastT = setTimeout(function () { t.classList.remove('show'); }, 2200);
  }
  function copyText(txt, okMsg) {
    function fallback() {
      var ta = document.createElement('textarea'); ta.value = txt; document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); toast(okMsg); } catch (e) { toast('Copy failed'); }
      document.body.removeChild(ta);
    }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(txt).then(function () { toast(okMsg); }, fallback);
    } else fallback();
  }
  function seasonLabel(s) { return s ? s.replace('-20', '-') : '—'; }

  // ---------- routing ----------
  var VIEWS = ['matchups', 'panel', 'precedents', 'scorecard'];
  function currentView() {
    var h = (location.hash || '').replace(/^#\/?/, '').split('?')[0];
    return VIEWS.indexOf(h) >= 0 ? h : 'matchups';
  }
  function render() {
    var v = currentView();
    Array.prototype.forEach.call(document.querySelectorAll('.nav-btn'), function (b) {
      b.classList.toggle('is-active', b.dataset.view === v);
    });
    if (v === 'matchups') renderMatchups();
    else if (v === 'panel') renderPanel();
    else if (v === 'precedents') renderPrecedents();
    else renderScorecard();
    window.scrollTo(0, 0);
  }

  // =====================================================================
  // 1. HEAD-TO-HEAD MATCHUPS
  // =====================================================================
  var muState = { cat: 'ALL', q: '' };
  function shortCat(c) {
    if (/Match Official Abuse/i.test(c)) return 'Match Official Abuse';
    if (/Aggravated/i.test(c)) return 'Aggravated Breach E3(2)';
    if (/Violent/i.test(c)) return 'Violent Conduct';
    if (/Mass Confrontation/i.test(c)) return 'Mass Confrontation E20';
    if (/Media/i.test(c)) return 'Media Comments';
    if (/Betting/i.test(c)) return 'Betting & Integrity';
    if (/Fan|Pitch|Supporter/i.test(c)) return 'Fan / Pitch Incidents';
    return c;
  }
  function hero() {
    var s = DATA.stats, e = DATA.eval.summary;
    return '<section class="hero bracket">' +
      '<div class="kicker">VAR Review Room · English FA Written Reasons · Seasons ' + esc(s.seasons) + '</div>' +
      '<h1>Same Offence.<br><span class="hl">Different Ban.</span></h1>' +
      '<p class="lead">Ten head-to-head reviews of FA disciplinary cases that fall under the same rule but ended with different bans or fines. Each side shows the exact sanction, the panel’s own aggravating and mitigating reasons, and a word-for-word quote from the official PDF.</p>' +
      '<div class="ticker">' +
        '<div class="tick c"><b>' + fmt(s.pdf_count) + '</b><span>FA PDFs read together</span></div>' +
        '<div class="tick"><b>' + fmt(s.total_pages) + '</b><span>Pages</span></div>' +
        '<div class="tick y"><b>' + fmt(s.savant_prompt_tokens) + '</b><span>Savant prompt tokens</span></div>' +
        '<div class="tick g"><b>' + s.quotes_verified + '/' + s.quotes_total + '</b><span>Verified quotes</span></div>' +
        '<div class="tick r"><b>' + e.savant_full_context.cross_case_complete_count + '/8 vs ' + e.chunked_rag_bm25_top8.cross_case_complete_count + '/8</b><span>Savant vs RAG complete</span></div>' +
      '</div></section>';
  }
  function sideHtml(c, label) {
    var idx = caseOf(c.case_id);
    var pr = c.panel_reasoning || {};
    var tags = function (arr, cls) { return (arr || []).map(function (t) { return '<span class="tag ' + cls + '">' + esc(t) + '</span>'; }).join(''); };
    var banNone = noneish(c.ban), fineNone = noneish(c.fine);
    return '<div class="side ' + label.toLowerCase() + '">' +
      '<div class="side-top"><span class="side-label">CASE ' + label + (idx && idx.season ? ' · ' + esc(seasonLabel(idx.season)) : '') + '</span><span class="case-chip">' + esc(c.case_id) + '</span></div>' +
      '<h3>' + esc(c.player_or_club) + '</h3>' +
      '<div class="club">' + esc(c.club && c.club !== c.player_or_club ? c.club : (c.offence_category || '')) + '</div>' +
      '<div class="meta"><span class="badge rule">' + esc(c.rule) + '</span><span class="badge">' + esc(c.date) + '</span></div>' +
      '<div class="sanctions">' +
        '<div class="sbox ban' + (banNone ? ' none' : '') + '"><div class="lbl">Ban</div><div class="val">' + esc(banNone ? 'No ban' : c.ban) + '</div></div>' +
        '<div class="sbox fine' + (fineNone ? ' none' : '') + '"><div class="lbl">Fine</div><div class="val">' + esc(fineNone ? 'No fine' : c.fine) + '</div></div>' +
      '</div>' +
      '<p class="summary">' + esc(c.incident_summary) + '</p>' +
      '<div class="reasons">' +
        ((pr.aggravating || []).length ? '<div class="r-title agg">Aggravating · panel cited</div><div class="tags">' + tags(pr.aggravating, 'agg') + '</div>' : '') +
        ((pr.mitigating || []).length ? '<div class="r-title mit">Mitigating · panel cited</div><div class="tags">' + tags(pr.mitigating, 'mit') + '</div>' : '') +
      '</div></div>';
  }
  function receiptHtml(c, label) {
    var qs = (c.exact_quotes || []).map(function (q) {
      return '<blockquote class="quote">“' + esc(q.quote) + '”<footer>' + esc(q.ref || '') + ' · ' + (q.verified ? 'verbatim match in extracted PDF text' : 'unverified') + '</footer></blockquote>';
    }).join('');
    var allOk = (c.exact_quotes || []).every(function (q) { return q.verified; });
    return '<div class="receipt"><header><span class="who">Case ' + label + ' · ' + esc(c.player_or_club) + '</span>' + (allOk ? '<span class="verified">✓ VERIFIED RECEIPT</span>' : '') + '</header>' +
      qs + pdfLink(c.pdf_url || pdfOf(c.case_id), 'Open official FA PDF (' + c.case_id + ')') +
      '<div style="font-family:var(--mono);font-size:10.5px;color:var(--slate);margin-top:6px;word-break:break-all">' + esc(c.pdf_filename || '') + '</div></div>';
  }
  function matchupHtml(m) {
    var mild = /£300k vs £260k/i.test(m.disparity_tag);
    return '<article class="mu bracket" data-mu="' + esc(m.matchup_id) + '">' +
      '<div class="mu-head"><div class="mu-id">' + esc(m.matchup_id) + '</div>' +
        '<div><div class="mu-cat">' + esc(m.category) + '</div><h2>' + esc(m.headline) + '</h2></div>' +
        '<div class="disparity' + (mild ? ' y' : '') + '"><i class="card ' + (mild ? 'card-y' : 'card-r') + '"></i>' + esc(m.disparity_tag) + '</div></div>' +
      '<div class="tape">' + sideHtml(m.case_a, 'A') + '<div class="vs"><span>VS</span></div>' + sideHtml(m.case_b, 'B') + '</div>' +
      '<div class="fair"><div class="same"><h4>What was the same</h4><p>' + esc(m.what_was_the_same) + '</p></div>' +
        '<div class="diff"><h4>Why the panel differed</h4><p>' + esc(m.why_the_ban_differed) + '</p></div></div>' +
      '<div class="mu-actions"><button class="btn" data-receipts="' + esc(m.matchup_id) + '" aria-expanded="false">▸ View official FA PDF receipts</button>' +
        '<button class="btn" data-copy="' + esc(m.matchup_id) + '">⧉ Copy receipt</button></div>' +
      '<div class="receipts" id="rc-' + esc(m.matchup_id) + '"><div class="receipt-grid">' + receiptHtml(m.case_a, 'A') + receiptHtml(m.case_b, 'B') + '</div></div>' +
    '</article>';
  }
  function matchupText(m) {
    function side(c, l) {
      return 'CASE ' + l + ': ' + c.player_or_club + ' (' + c.club + ') · ' + c.date + ' · ' + c.rule + '\n  Ban: ' + c.ban + ' | Fine: ' + c.fine + '\n' +
        (c.exact_quotes || []).map(function (q) { return '  "' + q.quote + '" (' + q.ref + ')'; }).join('\n') + '\n  PDF: ' + c.pdf_url;
    }
    return 'SAME OFFENCE, DIFFERENT BAN — ' + m.matchup_id + ': ' + m.headline + '\n' + m.category + ' · ' + m.disparity_tag + '\n\n' +
      side(m.case_a, 'A') + '\n\n' + side(m.case_b, 'B') + '\n\nWHAT WAS THE SAME: ' + m.what_was_the_same + '\nWHY THE PANEL DIFFERED: ' + m.why_the_ban_differed +
      '\n\nSource: The FA Written Reasons. Quotes are verbatim from the PDFs.';
  }
  function renderMatchups() {
    var all = DATA.matchups;
    var cats = [];
    all.forEach(function (m) { var c = shortCat(m.category); if (cats.indexOf(c) < 0) cats.push(c); });
    var pills = ['ALL'].concat(cats).map(function (c) {
      var n = c === 'ALL' ? all.length : all.filter(function (m) { return shortCat(m.category) === c; }).length;
      return '<button class="pill' + (muState.cat === c ? ' is-active' : '') + '" data-cat="' + esc(c) + '">' + esc(c) + '<span class="cnt">' + n + '</span></button>';
    }).join('');
    app.innerHTML = '<div class="view">' + hero() +
      '<div class="controls"><div class="pills" id="muPills">' + pills + '</div>' +
      '<label class="search"><input id="muSearch" type="search" placeholder="Search player, club, rule, offence…" value="' + esc(muState.q) + '" aria-label="Search matchups"></label></div>' +
      '<p class="result-count" id="muCount"></p><div class="matchups" id="muList"></div></div>';
    drawMatchups();
    document.getElementById('muPills').addEventListener('click', function (e) {
      var b = e.target.closest('.pill'); if (!b) return;
      muState.cat = b.dataset.cat;
      Array.prototype.forEach.call(this.querySelectorAll('.pill'), function (p) { p.classList.toggle('is-active', p === b); });
      drawMatchups();
    });
    document.getElementById('muSearch').addEventListener('input', function () { muState.q = this.value; drawMatchups(); });
    document.getElementById('muList').addEventListener('click', function (e) {
      var rb = e.target.closest('[data-receipts]');
      if (rb) {
        var box = document.getElementById('rc-' + rb.dataset.receipts);
        var open = box.classList.toggle('open');
        rb.setAttribute('aria-expanded', open ? 'true' : 'false');
        rb.textContent = (open ? '▾ Hide' : '▸ View') + ' official FA PDF receipts';
        return;
      }
      var cb = e.target.closest('[data-copy]');
      if (cb) {
        var m = all.filter(function (x) { return x.matchup_id === cb.dataset.copy; })[0];
        if (m) copyText(matchupText(m), 'Receipt copied with FA PDF links');
      }
    });
  }
  function drawMatchups() {
    var q = muState.q.trim().toLowerCase();
    var list = DATA.matchups.filter(function (m) {
      if (muState.cat !== 'ALL' && shortCat(m.category) !== muState.cat) return false;
      if (!q) return true;
      var hay = [m.headline, m.category, m.disparity_tag, m.what_was_the_same, m.why_the_ban_differed];
      ['case_a', 'case_b'].forEach(function (s) { var c = m[s]; hay.push(c.player_or_club, c.club, c.rule, c.offence_category, c.incident_summary, c.case_id); });
      return hay.join(' ').toLowerCase().indexOf(q) >= 0;
    });
    document.getElementById('muCount').textContent = 'SHOWING ' + list.length + ' OF ' + DATA.matchups.length + ' VERIFIED MATCHUPS';
    document.getElementById('muList').innerHTML = list.length ? list.map(matchupHtml).join('') : '<div class="empty">No matchups match that filter. Try another player, club or rule.</div>';
  }

  // =====================================================================
  // 2. YOU BE THE PANEL
  // =====================================================================
  var game = { i: 0, answers: [], streak: 0, best: 0, picked: null };
  function resetGame() { game = { i: 0, answers: [], streak: 0, best: 0, picked: null }; }
  function score() { return game.answers.filter(function (a) { return a.correct; }).length; }
  function ladderHtml(cases) {
    return '<ol class="ladder">' + cases.map(function (c, k) {
      var a = game.answers[k];
      var cls = a ? (a.correct ? 'ok' : 'no') : (k === game.i ? 'cur' : '');
      return '<li class="' + cls + '"><span class="dot"></span><span class="n">' + String(k + 1).padStart(2, '0') + '</span><span>' + esc(c.player_or_club) + '</span></li>';
    }).join('') + '</ol>';
  }
  function archetype(sc, n) {
    if (sc >= 9) return ['By-the-Book Chair', 'You read the panels almost exactly as they wrote their reasons.'];
    if (sc >= 7) return ['Steady Regulatory Commissioner', 'Most of your rulings landed on the FA’s own sanction.'];
    if (sc >= 4) return ['Split-Decision Panelist', 'You matched the FA on some cases and diverged on others, just like real panels weighing mitigation.'];
    return ['Lenient Appeal Board', 'Your rulings often differed from the Commission. Review the receipts to see what the panels weighed.'];
  }
  function renderPanel() {
    var cases = DATA.panel;
    var s = DATA.stats;
    var head = '<section class="hero bracket"><div class="kicker">Interactive hearing · ' + cases.length + ' real FA cases</div>' +
      '<h1 style="font-size:clamp(40px,6vw,76px)">You Be <span class="hl">the Panel</span></h1>' +
      '<p class="lead">Sit in the FA Regulatory Commission chair. Read the VAR case dossier, hand down your ruling, then watch the VAR verdict reveal the sanction the panel actually imposed, with the verbatim PDF receipt.</p></section>';
    if (game.i >= cases.length) { app.innerHTML = '<div class="view">' + head + reportHtml(cases) + '</div>'; bindReport(); return; }
    var c = cases[game.i];
    var revealed = game.picked !== null;
    var opts = c.options.map(function (o, k) {
      var cls = '';
      if (revealed) { if (k === c.correct_index) cls = ' correct'; else if (k === game.picked) cls = ' wrong'; }
      return '<button class="opt' + cls + '" data-opt="' + k + '"' + (revealed ? ' disabled' : '') + '><span class="k">' + 'ABCD'[k] + '</span><span class="t">' + esc(o) + '</span></button>';
    }).join('');
    var reveal = '';
    if (revealed) {
      var ok = game.picked === c.correct_index;
      reveal = '<div class="reveal" id="reveal"><div class="verdict ' + (ok ? 'ok' : 'no') + '"><div><div class="vt">' + (ok ? '✓ VAR check: ruling confirmed' : '✗ VAR check: ruling overturned') + '</div>' +
        '<div class="vs2">' + (ok ? 'You matched the FA Regulatory Commission.' : 'You chose “' + esc(c.options[game.picked]) + '”.') + '</div></div><span class="monitor">VAR REVIEW</span></div>' +
        '<div class="reveal-body"><div class="actual"><span>ACTUAL FA SANCTION</span><b>' + esc(c.actual_sanction) + '</b></div>' +
        '<div class="receipt"><header><span class="who">Official FA receipt · ' + esc(c.case_id) + '</span>' + (c.exact_quote.verified ? '<span class="verified">✓ VERIFIED RECEIPT</span>' : '') + '</header>' +
        '<blockquote class="quote">“' + esc(c.exact_quote.quote) + '”<footer>' + esc(c.exact_quote.ref || '') + '</footer></blockquote>' + pdfLink(c.pdf_url || pdfOf(c.case_id)) + '</div>' +
        '<p class="summary"><b style="color:var(--cyan)">Why the panel decided:</b> ' + esc(c.why_panel_decided) + '</p>' +
        '<div><button class="btn primary" id="nextCase">' + (game.i + 1 < cases.length ? 'Next case ▸' : 'See final commission report ▸') + '</button></div></div></div>';
    }
    app.innerHTML = '<div class="view">' + head +
      '<div class="hud"><div class="stat"><b>CASE ' + (game.i + 1) + ' OF ' + cases.length + '</b><span>Progress</span></div>' +
        '<div class="progress" aria-hidden="true"><i style="width:' + ((game.i + (revealed ? 1 : 0)) / cases.length * 100) + '%"></i></div>' +
        '<div class="stat"><b>' + score() + '</b><span>Score</span></div><div class="stat"><b>' + game.streak + ' 🔥</b><span>Streak</span></div></div>' +
      '<div class="game-shell"><section class="dossier bracket" id="dossier">' +
        '<div class="dossier-head"><div class="kicker">VAR Case Dossier · ' + esc(c.case_id) + '</div><h2>' + esc(c.title) + '</h2>' +
          '<div class="who"><b>' + esc(c.player_or_club) + '</b>' + (c.club && c.club !== c.player_or_club ? ' · ' + esc(c.club) : '') + '</div>' +
          '<div class="meta" style="margin-top:8px"><span class="badge rule">' + esc(c.rule) + '</span><span class="badge">' + esc(c.category) + '</span><span class="badge">' + esc(c.date) + '</span></div></div>' +
        '<div class="dossier-body"><p class="brief">' + esc(c.case_brief) + '</p>' +
          '<div class="choose-lbl">Hand down your ruling</div><div class="options" id="opts">' + opts + '</div>' + reveal + '</div></section>' +
        '<aside class="side-panel"><div class="sidebox"><h3>Hearing list</h3>' + ladderHtml(cases) + '</div>' +
          '<div class="sidebox"><h3>How scoring works</h3><p class="summary">One point for each ruling that exactly matches the sanction in the FA written reasons. The brief leaves out the real ban and fine on purpose.</p></div></aside></div></div>';
    document.getElementById('opts').addEventListener('click', function (e) {
      var b = e.target.closest('.opt'); if (!b || game.picked !== null) return;
      game.picked = Number(b.dataset.opt);
      var correct = game.picked === c.correct_index;
      game.answers[game.i] = { picked: game.picked, correct: correct };
      game.streak = correct ? game.streak + 1 : 0;
      game.best = Math.max(game.best, game.streak);
      renderPanel();
      var dz = document.getElementById('dossier'); if (dz) dz.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    var nb = document.getElementById('nextCase');
    if (nb) nb.addEventListener('click', function () {
        game.i += 1; game.picked = null; renderPanel();
        var dz = document.getElementById('dossier') || document.getElementById('report');
        if (dz) dz.scrollIntoView({ behavior: 'smooth', block: 'start' });
      });
  }
  function reportHtml(cases) {
    var sc = score();
    var ar = archetype(sc, cases.length);
    var rows = cases.map(function (c, k) {
      var a = game.answers[k] || {};
      return '<tr><td class="mono">' + String(k + 1).padStart(2, '0') + '</td><td><b>' + esc(c.player_or_club) + '</b><div class="sub" style="color:var(--slate);font-size:12px">' + esc(c.title) + '</div></td>' +
        '<td>' + esc(c.options[a.picked] != null ? c.options[a.picked] : '—') + '</td><td>' + esc(c.actual_sanction) + '</td>' +
        '<td><span class="mark ' + (a.correct ? 'ok' : 'no') + '">' + (a.correct ? '✓' : '✗') + '</span></td>' +
        '<td>' + pdfLink(c.pdf_url, 'PDF') + '</td></tr>';
    }).join('');
    return '<div class="report" id="report" style="margin-top:18px"><div class="report-hero"><div class="score-ring" style="--p:' + (sc / cases.length * 100) + '"><b>' + sc + '<small>/' + cases.length + '</small></b></div>' +
      '<div><div class="kicker">Final Commission Report</div><h2>Your verdict is in</h2><div>Panelist archetype</div><div class="archetype">' + esc(ar[0]) + '</div><p class="summary" style="margin-top:10px">' + esc(ar[1]) + ' Best streak: ' + game.best + '.</p>' +
      '<div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:12px"><button class="btn yellow" id="playAgain">↻ Play again</button><button class="btn" id="copyScore">⧉ Copy my score card</button><a class="btn" href="#/matchups">Compare head-to-head ▸</a></div></div></div>' +
      '<div style="overflow-x:auto"><table class="recap"><thead><tr><th>#</th><th>Case</th><th>Your ruling</th><th>FA sanction</th><th>Result</th><th>Receipt</th></tr></thead><tbody>' + rows + '</tbody></table></div></div>';
  }
  function bindReport() {
    var p = document.getElementById('playAgain'); if (p) p.addEventListener('click', function () { resetGame(); renderPanel(); });
    var c = document.getElementById('copyScore'); if (c) c.addEventListener('click', function () {
      var sc = score(), n = DATA.panel.length, ar = archetype(sc, n);
      var lines = DATA.panel.map(function (g, k) { var a = game.answers[k] || {}; return (a.correct ? '✓' : '✗') + ' ' + g.player_or_club + ' — FA: ' + g.actual_sanction; });
      copyText('YOU BE THE PANEL — Same Offence, Different Ban\nScore: ' + sc + '/' + n + ' · ' + ar[0] + '\n' + lines.join('\n') + '\nSource: The FA Written Reasons', 'Score card copied');
    });
  }

  // =====================================================================
  // 3. PRECEDENT EXPLORER
  // =====================================================================
  var px = { q: '', offence: '', susp: '', fine: '', season: '', shown: 40, focus: null };
  function offenceGroup(ot) {
    ot = ot || 'Unknown';
    if (/^E3 \(2\)/.test(ot)) return 'E3(2) Aggravated breach';
    if (/^E3 - Violent|^Violent Conduct/.test(ot)) return 'Violent conduct';
    if (/^E3/.test(ot)) return 'E3 Improper conduct (incl. abusive, media, deception)';
    if (/^E20/.test(ot)) return 'E20 Players & officials (mass confrontation)';
    if (/^E21/.test(ot)) return 'E21 Supporters';
    if (/^E8/.test(ot)) return 'E8 Betting';
    if (/Serious Foul Play/.test(ot)) return 'Serious foul play';
    return 'Other (' + ot + ')';
  }
  function suspGroup(s) {
    if (!s) return 'No suspension listed';
    if (/match/i.test(s) && !/stadium/i.test(s)) return s.replace(/^1 match$/, '1 match');
    return s;
  }
  function uniqSorted(arr) { var u = []; arr.forEach(function (x) { if (x && u.indexOf(x) < 0) u.push(x); }); return u.sort(); }
  function insightsHtml() {
    return '<div class="insights">' + DATA.insights.map(function (ins) {
      return '<article class="insight bracket"><span class="iid">' + esc(ins.insight_id) + ' · SAVANT CROSS-ARCHIVE FINDING</span>' +
        '<h3>' + esc(ins.title) + '</h3><span class="metric">' + esc(ins.metric_badge) + '</span>' +
        '<p>' + esc(ins.summary) + '</p>' +
        '<div class="evi">' + ins.evidence.map(function (e) {
          return '<details><summary><span class="cid">' + esc(e.case_id) + '</span><span><b>' + esc(e.label) + '</b> · ' + esc(e.sanction) + '</span></summary>' +
            '<div class="ev-body">' + esc(e.note) + '<br>' + pdfLink(e.pdf_url || pdfOf(e.case_id), 'Open official FA PDF') + ' · <a href="#/precedents" data-focus="' + esc(e.case_id) + '">show in database</a></div></details>';
        }).join('') + '</div>' +
        '<p class="take"><b>Fair takeaway:</b> ' + esc(ins.fair_takeaway) + '</p></article>';
    }).join('') + '</div>';
  }
  function opt(v, label, cur) { return '<option value="' + esc(v) + '"' + (v === cur ? ' selected' : '') + '>' + esc(label) + '</option>'; }
  function renderPrecedents() {
    var cs = DATA.cases;
    var groups = uniqSorted(cs.map(function (c) { return offenceGroup(c.offence_type); }));
    var susps = uniqSorted(cs.map(function (c) { return c.suspension || ''; }));
    var fines = uniqSorted(cs.map(function (c) { return c.fine_band && c.fine_band !== 'None' ? c.fine_band.replace(/\s+/g, ' ') : ''; }));
    var seasons = uniqSorted(cs.map(function (c) { return c.season; }));
    app.innerHTML = '<div class="view"><section class="hero bracket"><div class="kicker">Precedent explorer · all ' + cs.length + ' rulings in the Savant corpus</div>' +
      '<h1 style="font-size:clamp(40px,6vw,76px)">The FA case <span class="hl">archive</span></h1>' +
      '<p class="lead">Five patterns SubQ Savant found by reading all ' + cs.length + ' written reasons together, followed by a searchable database of every ruling with its official FA PDF link. Useful for journalists, fans and clubs checking how similar cases were sanctioned.</p></section>' +
      '<div class="section-title"><h2>Cross-archive insights</h2><span>' + DATA.insights.length + ' FINDINGS · CLICK A CASE TO EXPAND</span></div>' + insightsHtml() +
      '<div class="section-title" id="dbTitle"><h2>Precedent database</h2><span>INDEX DATA AS LISTED BY THE FA · EXACT SANCTIONS ARE IN EACH PDF</span></div>' +
      '<div class="filters"><input class="f-search" id="pxQ" type="search" placeholder="Search player, club, title, case ID…" value="' + esc(px.q) + '" aria-label="Search cases">' +
        '<select id="pxOff" aria-label="Offence category">' + opt('', 'All offence categories', px.offence) + groups.map(function (g) { return opt(g, g, px.offence); }).join('') + '</select>' +
        '<select id="pxSusp" aria-label="Suspension">' + opt('', 'Any suspension', px.susp) + '<option value="__none"' + (px.susp === '__none' ? ' selected' : '') + '>No suspension listed</option>' + susps.map(function (s) { return opt(s, s, px.susp); }).join('') + '</select>' +
        '<select id="pxFine" aria-label="Fine band">' + opt('', 'Any fine band', px.fine) + '<option value="__none"' + (px.fine === '__none' ? ' selected' : '') + '>No fine listed</option>' + fines.map(function (f) { return opt(f, f, px.fine); }).join('') + '</select>' +
        '<select id="pxSeason" aria-label="Season">' + opt('', 'All seasons', px.season) + seasons.map(function (s) { return opt(s, s, px.season); }).join('') + '</select>' +
        '<button class="btn sm" id="pxReset">Reset</button></div>' +
      '<p class="result-count" id="pxCount"></p><div class="db"><div id="pxBody"></div><div class="more" id="pxMore"></div></div></div>';
    drawPrecedents();
    var on = function (id, ev, fn) { document.getElementById(id).addEventListener(ev, fn); };
    on('pxQ', 'input', function () { px.q = this.value; px.shown = 40; drawPrecedents(); });
    on('pxOff', 'change', function () { px.offence = this.value; px.shown = 40; drawPrecedents(); });
    on('pxSusp', 'change', function () { px.susp = this.value; px.shown = 40; drawPrecedents(); });
    on('pxFine', 'change', function () { px.fine = this.value; px.shown = 40; drawPrecedents(); });
    on('pxSeason', 'change', function () { px.season = this.value; px.shown = 40; drawPrecedents(); });
    on('pxReset', 'click', function () { px = { q: '', offence: '', susp: '', fine: '', season: '', shown: 40, focus: null }; renderPrecedents(); });
    on('pxMore', 'click', function (e) { if (e.target.closest('button')) { px.shown += 60; drawPrecedents(); } });
    app.addEventListener('click', function (e) {
      var f = e.target.closest('[data-focus]'); if (!f) return;
      e.preventDefault();
      px = { q: '', offence: '', susp: '', fine: '', season: '', shown: DATA.cases.length, focus: f.dataset.focus };
      renderPrecedents();
      var row = document.querySelector('[data-case="' + px.focus + '"]');
      if (row) row.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
    if (px.focus) { var row = document.querySelector('[data-case="' + px.focus + '"]'); if (row) setTimeout(function () { row.scrollIntoView({ block: 'center' }); }, 50); }
  }
  function fineNorm(f) { return (f || '').replace(/\s+/g, ' '); }
  function filteredCases() {
    var q = px.q.trim().toLowerCase();
    return DATA.cases.filter(function (c) {
      if (px.offence && offenceGroup(c.offence_type) !== px.offence) return false;
      if (px.susp === '__none') { if (c.suspension) return false; } else if (px.susp && c.suspension !== px.susp) return false;
      var fb = fineNorm(c.fine_band);
      if (px.fine === '__none') { if (fb && fb !== 'None') return false; } else if (px.fine && fb !== px.fine) return false;
      if (px.season && c.season !== px.season) return false;
      if (!q) return true;
      return [c.case_id, c.participant, c.club, c.title, c.offence_type, c.filename].join(' ').toLowerCase().indexOf(q) >= 0;
    });
  }
  function kindLabel(k) { return k === 'appeal_board' ? 'Appeal Board' : k === 'arbitration' ? 'Arbitration' : 'Regulatory Commission'; }
  function drawPrecedents() {
    var list = filteredCases();
    var shown = list.slice(0, px.shown);
    document.getElementById('pxCount').textContent = 'SHOWING ' + shown.length + ' OF ' + list.length + ' MATCHING RULINGS (' + DATA.cases.length + ' TOTAL)';
    var rows = shown.map(function (c) {
      var fb = fineNorm(c.fine_band);
      return '<tr data-case="' + esc(c.case_id) + '"' + (px.focus === c.case_id ? ' class="hl-row"' : '') + '><td class="cid">' + esc(c.case_id) + '</td>' +
        '<td><div class="pt">' + esc(c.participant || c.title) + '</div><div class="sub">' + esc(c.club || '') + (c.kind !== 'regulatory_commission' ? ' · ' + kindLabel(c.kind) : '') + '</div></td>' +
        '<td>' + esc(c.offence_type || '—') + '</td><td class="mono">' + esc(c.season || '—') + '</td><td class="mono">' + esc(c.date || '—') + '</td>' +
        '<td class="mono">' + esc(c.suspension || '—') + '</td><td class="mono">' + esc(fb && fb !== 'None' ? fb : '—') + '</td>' +
        '<td>' + pdfLink(c.pdf_url, 'Open PDF') + '</td></tr>';
    }).join('');
    var cards = shown.map(function (c) {
      var fb = fineNorm(c.fine_band);
      return '<div class="ccard" data-case="' + esc(c.case_id) + '"' + (px.focus === c.case_id ? ' style="outline:2px solid var(--yellow);outline-offset:-2px"' : '') + '><div class="row1"><b>' + esc(c.participant || c.title) + '</b><span class="cid" style="font-family:var(--mono);color:var(--cyan);font-size:12px">' + esc(c.case_id) + '</span></div>' +
        '<div class="sub" style="color:var(--slate);font-size:12px">' + esc(c.club || '') + ' · ' + esc(c.season || '') + (c.date ? ' · ' + esc(c.date) : '') + '</div>' +
        '<div style="font-size:13px">' + esc(c.offence_type || '') + '</div>' +
        '<div style="font-family:var(--mono);font-size:12px">Ban: ' + esc(c.suspension || '—') + ' · Fine band: ' + esc(fb && fb !== 'None' ? fb : '—') + '</div>' +
        pdfLink(c.pdf_url, 'Open official FA PDF') + '</div>';
    }).join('');
    document.getElementById('pxBody').innerHTML = list.length ?
      '<table class="cases"><thead><tr><th>ID</th><th>Participant / club</th><th>FA offence type</th><th>Season</th><th>Date</th><th>Suspension (index)</th><th>Fine band (index)</th><th>Receipt</th></tr></thead><tbody>' + rows + '</tbody></table>' +
      '<div class="case-cards">' + cards + '</div>' : '<div class="empty">No rulings match these filters.</div>';
    document.getElementById('pxMore').innerHTML = list.length > shown.length ? '<button class="btn">Show more rulings (' + (list.length - shown.length) + ' remaining)</button>' : '';
  }

  // =====================================================================
  // 4. SAVANT vs RAG SCORECARD
  // =====================================================================
  var scSel = 'Q1';
  function metricBlock(title, sv, rv, svLabel, rvLabel) {
    return '<div class="metric-row"><h3>' + esc(title) + '</h3>' +
      '<div class="bar-line"><span class="nm">SAVANT FULL-CONTEXT</span><div class="bar"><i class="sav" data-w="' + (sv * 100) + '"></i></div><span class="vv" style="color:var(--cyan)">' + esc(svLabel) + '</span></div>' +
      '<div class="bar-line"><span class="nm">BM25 RAG TOP-8</span><div class="bar"><i class="rag" data-w="' + (rv * 100) + '"></i></div><span class="vv">' + esc(rvLabel) + '</span></div></div>';
  }
  function miniFor(side) {
    var s = side.scores;
    var cls = s.cross_case_complete ? 'ok' : (s.case_recall > 0 ? 'mid' : 'no');
    return '<span class="mini ' + cls + '">' + Math.round(s.case_recall * s.targets.length) + '/' + s.targets.length + ' cases</span>';
  }
  function citedHtml(out) {
    var cited = (out && out.cited_cases) || [];
    var html = cited.map(function (c) {
      return '<div class="cited"><div class="ch"><b>' + esc(c.player_or_club) + '</b><span class="case-chip">' + esc(c.case_id) + '</span></div>' +
        '<div class="san">Ban: ' + esc(c.ban || '—') + '<br>Fine: ' + esc(c.fine || '—') + '</div>' +
        (c.verbatim_quote ? '<blockquote>“' + esc(c.verbatim_quote) + '” ' + (c.quote_verified ? '<span class="verified">✓ VERBATIM</span>' : '<span class="mini no">NOT VERBATIM</span>') + '</blockquote>' : '') +
        (c.pdf_url ? '<div style="margin-top:6px">' + pdfLink(c.pdf_url, 'FA PDF') + '</div>' : '') + '</div>';
    }).join('');
    if (!cited.length) html = '<div class="empty" style="padding:18px">No cases cited.</div>';
    if (out && out.comparison_summary) html += '<p class="summary" style="margin-top:8px"><b>Model summary:</b> ' + esc(out.comparison_summary) + '</p>';
    return html;
  }
  function targetsHtml(side) {
    return '<ul class="tgt">' + side.scores.targets.map(function (t) {
      return '<li><span class="mark ' + (t.found && t.sanction_ok ? 'ok' : 'no') + '">' + (t.found && t.sanction_ok ? '✓' : '✗') + '</span><span>' + esc(t.label) + (t.matched_id ? ' · ' + esc(t.matched_id) : ' · not cited') + (t.found && !t.sanction_ok ? ' · sanction not matched' : '') + '</span></li>';
    }).join('') + '</ul>';
  }
  function inspectorHtml() {
    var q = DATA.eval.per_question.filter(function (x) { return x.qid === scSel; })[0] || DATA.eval.per_question[0];
    var sv = q.savant_full_context, rg = q.chunked_rag_bm25_top8;
    var gt = q.savant_full_context.scores.targets.map(function (t) { return '<span class="badge">' + esc(t.label) + '</span>'; }).join('');
    function col(side, cls, name) {
      var s = side.scores;
      return '<div class="icol ' + cls + '"><h4>' + name + '</h4><div class="scorechips">' +
        '<span class="mini ' + (s.case_recall === 1 ? 'ok' : 'mid') + '">Recall ' + pct(s.case_recall) + '</span>' +
        '<span class="mini ' + (s.sanction_accuracy === 1 ? 'ok' : (s.sanction_accuracy ? 'mid' : 'no')) + '">Sanctions ' + pct(s.sanction_accuracy) + '</span>' +
        '<span class="mini ' + (s.verbatim_quote_accuracy >= 0.9 ? 'ok' : 'mid') + '">Quotes ' + s.quotes_passed + '/' + s.quotes_total + '</span>' +
        '<span class="mini">Prompt ' + fmt(side.prompt_tokens) + ' tok</span><span class="mini">' + esc(side.latency_s) + ' s</span></div>' +
        citedHtml(side.output) + '<div class="choose-lbl" style="margin-top:10px">Ground-truth check</div>' + targetsHtml(side) +
        (side.retrieved_case_ids ? '<div class="retrieved">BM25 retrieved chunks from: ' + esc(side.retrieved_case_ids.join(', ')) + '</div>' : '') + '</div>';
    }
    return '<div class="inspector" id="inspector"><div class="ih"><div class="kicker">' + esc(q.qid) + ' · ' + esc(q.title) + '</div><h3>' + esc(q.title) + '</h3><p>' + esc(q.question) + '</p><div class="gt">' + gt + '</div></div>' +
      '<div class="icols">' + col(sv, 'sav', 'SubQ Savant · full context') + col(rg, 'rag', 'BM25 top-8 · chunked RAG') + '</div></div>';
  }
  function renderScorecard() {
    var ev = DATA.eval, S = ev.summary.savant_full_context, R = ev.summary.chunked_rag_bm25_top8, C = ev.corpus;
    app.innerHTML = '<div class="view"><section class="hero bracket"><div class="kicker">Contextmaxxing benchmark · ' + esc(ev.model) + ' · ' + ev.per_question.length + ' cross-case questions</div>' +
      '<h1 style="font-size:clamp(40px,6vw,76px)">Savant <span class="hl">vs</span> retrieval</h1>' +
      '<p class="lead">Both systems use the same model and the same questions over the same ' + C.pdf_count + ' FA PDFs. The only difference: Savant reads the whole archive in one call, while the retrieval baseline gets only the 8 chunks a BM25 keyword search ranks highest.</p></section>' +
      '<div class="scoreboard"><div class="team sav bracket"><div class="tn">SubQ Savant · full context</div><div class="ts">' + fmt(S.avg_prompt_tokens) + ' avg prompt tokens · ' + esc(S.avg_latency_s) + ' s avg latency</div><div class="big">' + S.cross_case_complete_count + '<small>/8 complete</small></div></div>' +
        '<div class="sb-vs">VS</div>' +
        '<div class="team rag bracket"><div class="tn">BM25 top-8 · chunked RAG</div><div class="ts">' + fmt(R.avg_prompt_tokens) + ' avg prompt tokens · ' + esc(R.avg_latency_s) + ' s avg latency</div><div class="big">' + R.cross_case_complete_count + '<small>/8 complete</small></div></div></div>' +
      '<div class="metrics">' +
        metricBlock('Multi-case recall', S.avg_case_recall, R.avg_case_recall, pct(S.avg_case_recall), pct(R.avg_case_recall)) +
        metricBlock('Exact sanction accuracy', S.avg_sanction_accuracy, R.avg_sanction_accuracy, pct(S.avg_sanction_accuracy), pct(R.avg_sanction_accuracy)) +
        metricBlock('Verbatim quote accuracy', S.avg_verbatim_quote_accuracy, R.avg_verbatim_quote_accuracy, pct(S.avg_verbatim_quote_accuracy), pct(R.avg_verbatim_quote_accuracy)) +
        metricBlock('Cross-case complete questions', S.cross_case_complete_rate, R.cross_case_complete_rate, S.cross_case_complete_count + '/8 (' + Math.round(S.cross_case_complete_rate * 100) + '%)', R.cross_case_complete_count + '/8 (' + Math.round(R.cross_case_complete_rate * 100) + '%)') +
      '</div>' +
      '<div class="why"><div><h3>Why chunked search struggles with consistency</h3>' +
        '<p>A consistency question asks which other cases are comparable and how each one was sanctioned. The answer is spread across many PDFs, and a sanction is often written only in the closing paragraphs of a decision.</p>' +
        '<p>Keyword search returns the 8 chunks that best match the question’s words. If the passage with the final ban or fine sits in a different chunk, or a comparable case uses different wording, the model never sees it. In this benchmark the RAG baseline often answered honestly that the retrieved chunks did not contain the sanctions, and it never completed all the required cases for any of the 8 questions.</p>' +
        '<p>Reading everything at once lets the model find the 2nd, 3rd and 4th precedent and check whether a case is missing. The trade-off is cost and time: each full-context call sends about ' + fmt(S.avg_prompt_tokens) + ' prompt tokens, though ' + Math.round(S.total_cached_tokens / S.total_prompt_tokens * 100) + '% of those were served from cache across the benchmark.</p></div>' +
        '<div><h3>Cost & speed</h3><div class="cost">' +
          '<div><b style="color:var(--cyan)">' + fmt(S.avg_prompt_tokens) + '</b><span>Savant avg prompt tokens</span></div><div><b>' + fmt(R.avg_prompt_tokens) + '</b><span>RAG avg prompt tokens</span></div>' +
          '<div><b style="color:var(--cyan)">' + esc(S.avg_latency_s) + ' s</b><span>Savant avg latency</span></div><div><b>' + esc(R.avg_latency_s) + ' s</b><span>RAG avg latency</span></div>' +
          '<div><b style="color:var(--cyan)">' + fmt(C.bm25_chunks) + '</b><span>Chunks in BM25 index</span></div><div><b>' + C.chunk_size_words + ' / ' + C.chunk_overlap_words + '</b><span>Chunk words / overlap</span></div>' +
        '</div></div></div>' +
      '<div class="section-title"><h2>Question inspector</h2><span>CLICK A QUESTION TO COMPARE BOTH ANSWERS</span></div>' +
      '<div class="qgrid" id="qgrid">' + ev.per_question.map(function (q) {
        return '<button class="qbtn' + (q.qid === scSel ? ' is-active' : '') + '" data-q="' + esc(q.qid) + '"><span class="qn">' + esc(q.qid) + '</span><span class="qt">' + esc(q.title) + '</span>' +
          '<span class="qs"><span class="mini">Savant</span>' + miniFor(q.savant_full_context) + '<span class="mini">RAG</span>' + miniFor(q.chunked_rag_bm25_top8) + '</span></button>';
      }).join('') + '</div><div id="inspWrap">' + inspectorHtml() + '</div></div>';
    requestAnimationFrame(function () { setTimeout(function () {
      Array.prototype.forEach.call(app.querySelectorAll('.bar i'), function (b) { b.style.width = b.dataset.w + '%'; });
    }, 60); });
    document.getElementById('qgrid').addEventListener('click', function (e) {
      var b = e.target.closest('.qbtn'); if (!b) return;
      scSel = b.dataset.q;
      Array.prototype.forEach.call(this.querySelectorAll('.qbtn'), function (x) { x.classList.toggle('is-active', x === b); });
      document.getElementById('inspWrap').innerHTML = inspectorHtml();
    });
  }

  // ---------- boot ----------
  document.getElementById('nav').addEventListener('click', function (e) {
    var b = e.target.closest('.nav-btn'); if (!b) return;
    location.hash = '#/' + b.dataset.view;
  });
  window.addEventListener('hashchange', render);
  fetch('./data/site_data.json').then(function (r) {
    if (!r.ok) throw new Error('HTTP ' + r.status);
    return r.json();
  }).then(function (d) {
    DATA = d;
    d.cases.forEach(function (c) { CASES[c.case_id] = c; });
    var s = d.stats;
    document.getElementById('statusText').textContent = 'VAR REVIEW ROOM · ' + s.pdf_count + ' FA RULINGS · ' + (s.savant_prompt_tokens / 1e6).toFixed(2) + 'M TOKENS · ' +
      (s.quotes_verified === s.quotes_total ? '100% VERIFIED RECEIPTS' : s.quotes_verified + '/' + s.quotes_total + ' VERIFIED RECEIPTS');
    render();
  }).catch(function (e) {
    app.innerHTML = '<div class="empty">Could not load data/site_data.json (' + esc(e.message) + ').</div>';
  });
})();
