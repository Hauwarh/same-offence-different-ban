import json, os, sys
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8765/'
OUT = '/workspace/same-offence-different-ban/media/screenshots'
os.makedirs(OUT, exist_ok=True)
errors, bad, checks = [], [], []
def ok(name, cond, info=''):
    checks.append((name, bool(cond), info)); print(('PASS ' if cond else 'FAIL ') + name + (' :: ' + str(info) if info else ''))

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome')
    ctx = b.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1)
    pg = ctx.new_page()
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    pg.on('response', lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    pg.on('requestfailed', lambda r: bad.append(('failed', r.url, r.failure)))
    pg.goto(BASE, wait_until='networkidle')
    pg.wait_for_selector('.mu')
    ok('matchups rendered', pg.locator('.mu').count() == 10, pg.locator('.mu').count())
    ok('status pill', '473 FA RULINGS' in pg.locator('#statusText').inner_text(), pg.locator('#statusText').inner_text())
    body = pg.inner_text('body')
    ok('no undefined/null text', 'undefined' not in body and 'null' not in body.lower().split())
    pg.wait_for_timeout(600)
    pg.screenshot(path=OUT + '/01_matchups_hero.png')
    pg.locator('.mu').first.evaluate("e => window.scrollTo(0, e.getBoundingClientRect().top + scrollY - 96)"); pg.wait_for_timeout(300)
    pg.screenshot(path=OUT + '/01b_matchup_card.png')
    pg.click('[data-receipts="M01"]'); pg.wait_for_timeout(300)
    pg.locator('#rc-M01').evaluate("e => window.scrollTo(0, e.getBoundingClientRect().top + scrollY - 300)"); pg.wait_for_timeout(300)
    pg.screenshot(path=OUT + '/01c_matchup_receipts.png')
    pg.click('[data-receipts="M01"]'); pg.evaluate('window.scrollTo(0,0)')

    # filter + search
    pg.click('.pill[data-cat="Betting & Integrity"]')
    n = pg.locator('.mu').count(); ok('category filter Betting', n == 1, n)
    pg.click('.pill[data-cat="ALL"]')
    pg.fill('#muSearch', 'van dijk'); n = pg.locator('.mu').count(); ok('search van dijk', n == 1, n)
    pg.fill('#muSearch', 'zzzz'); n = pg.locator('.mu').count(); ok('search empty state', n == 0 and pg.locator('.empty').count() == 1, n)
    pg.fill('#muSearch', '')
    pg.click('[data-receipts="M02"]')
    ok('receipts drawer opens', pg.locator('#rc-M02.open').count() == 1)
    hrefs = pg.eval_on_selector_all('#rc-M02 a', 'els => els.map(e => [e.href, e.target])')
    ok('receipt links to thefa.com', len(hrefs) == 2 and all('thefa.com' in h[0] and h[1] == '_blank' for h in hrefs), hrefs)
    pg.click('[data-receipts="M02"]')
    # all matchups text check
    txt = pg.inner_text('#muList')
    ok('matchups no undefined', 'undefined' not in txt)

    # panel game
    pg.click('.nav-btn[data-view="panel"]')
    pg.wait_for_selector('#dossier')
    pg.locator('#dossier').scroll_into_view_if_needed(); pg.wait_for_timeout(500)
    ok('panel case 1 of 10', 'CASE 1 OF 10' in pg.inner_text('.hud'))
    pg.screenshot(path=OUT + '/02_panel_game.png')
    pg.click('.opt[data-opt="0"]')
    pg.wait_for_selector('#reveal')
    vt = pg.inner_text('.verdict'); ok('VAR verdict reveal', 'var check' in vt.lower(), vt.replace('\n', ' | '))
    ok('reveal shows actual sanction', 'ACTUAL FA SANCTION' in pg.inner_text('#reveal').upper())
    pg.wait_for_timeout(900)
    pg.screenshot(path=OUT + '/02b_panel_reveal.png')
    # play through remaining cases, choosing the correct option each time
    correct_seen = 1 if 'confirmed' in vt.lower() else 0
    for k in range(9):
        pg.click('#nextCase'); pg.wait_for_selector('#opts')
        ci = pg.evaluate("""() => { const t = document.querySelector('.dossier .kicker').textContent; return t; }""")
        # choose option index by trying: pick correct via data attribute not exposed; instead pick from known answers through JS data
        idx = pg.evaluate("""async () => { const d = await (await fetch('./data/site_data.json')).json(); const k = document.querySelectorAll('.ladder li.cur').length; const cur = [...document.querySelectorAll('.ladder li')].findIndex(li => li.classList.contains('cur')); return d.panel[cur].correct_index; }""")
        pg.click('.opt[data-opt="%d"]' % idx)
        pg.wait_for_selector('#reveal')
    pg.click('#nextCase')
    pg.wait_for_selector('#report')
    rep = pg.inner_text('#report')
    ok('final report shown', 'Final Commission Report' in rep or 'FINAL COMMISSION REPORT' in rep.upper(), rep[:120].replace('\n', ' | '))
    pg.wait_for_timeout(900)
    pg.evaluate('window.scrollTo(0,0)'); pg.wait_for_timeout(300)
    pg.screenshot(path=OUT + '/02c_panel_report.png', full_page=False)
    pg.click('#playAgain'); pg.wait_for_selector('#opts')
    ok('play again resets', 'CASE 1 OF 10' in pg.inner_text('.hud'))

    # precedents
    pg.click('.nav-btn[data-view="precedents"]')
    pg.wait_for_selector('table.cases')
    ok('insights rendered', pg.locator('.insight').count() == 5, pg.locator('.insight').count())
    total_txt = pg.inner_text('#pxCount')
    pg.fill('#pxQ', 'ronaldo'); pg.wait_for_timeout(150)
    c1 = pg.inner_text('#pxCount'); ok('precedent search ronaldo', 'OF 1 ' in c1 or 'OF 1' in c1, c1)
    pg.fill('#pxQ', '')
    pg.select_option('#pxOff', 'E8 Betting'); c2 = pg.inner_text('#pxCount'); ok('offence filter E8', c2 != total_txt, c2)
    pg.select_option('#pxSeason', '2023-2024'); c3 = pg.inner_text('#pxCount')
    pg.click('#pxReset'); pg.wait_for_selector('#pxCount')
    ok('reset restores', pg.inner_text('#pxCount') == total_txt, pg.inner_text('#pxCount'))
    links = pg.eval_on_selector_all('table.cases a', 'els => els.map(e => e.href)')
    ok('pdf links present', len(links) > 0 and all('thefa.com' in h for h in links), len(links))
    pg.evaluate("(function(){var e=document.querySelector('.section-title'); window.scrollTo(0, e.getBoundingClientRect().top + scrollY - 100);})()")
    pg.wait_for_timeout(300)
    pg.screenshot(path=OUT + '/03_precedent_explorer.png')
    # focus via insight link
    pg.locator('.evi details').first.evaluate('d => d.open = true')
    pg.locator('.evi [data-focus]').first.click()
    pg.wait_for_timeout(400)
    ok('insight -> database focus', pg.locator('.hl-row').count() == 1, pg.locator('.hl-row').count())
    pg.click('#pxReset')

    # scorecard
    pg.click('.nav-btn[data-view="scorecard"]')
    pg.wait_for_selector('.scoreboard')
    pg.wait_for_timeout(1300)
    st = pg.inner_text('.metrics')
    ok('metrics text', '100.0%' in st and '46.9%' in st and '19.8%' in st and '93.8%' in st, st.replace('\n', ' | ')[:300])
    pg.screenshot(path=OUT + '/04_savant_scorecard.png')
    pg.click('.qbtn[data-q="Q6"]')
    ih = pg.inner_text('#inspector')
    ok('question inspector Q6', ih.startswith('Q6') or 'Q6 ·' in ih[:40], ih[:60].replace('\n', ' | '))
    ok('inspector has both outputs', 'SUBQ SAVANT' in ih.upper() and 'BM25' in ih.upper())
    pg.locator('#inspector').scroll_into_view_if_needed()
    pg.screenshot(path=OUT + '/04b_scorecard_inspector.png')
    for q in ['Q1','Q2','Q3','Q4','Q5','Q7','Q8']:
        pg.click('.qbtn[data-q="%s"]' % q)
        t = pg.inner_text('#inspector')
        if 'undefined' in t: ok('inspector ' + q + ' undefined', False)
    ok('all views no undefined anywhere', 'undefined' not in pg.inner_text('body'))

    # mobile
    m = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    mp = m.new_page()
    mp.on('console', lambda mm: errors.append('mobile: ' + mm.text) if mm.type == 'error' else None)
    mp.on('pageerror', lambda e: errors.append('mobile pageerror: ' + str(e)))
    mp.on('response', lambda r: bad.append((r.status, r.url)) if r.status >= 400 else None)
    mp.goto(BASE, wait_until='networkidle'); mp.wait_for_selector('.mu'); mp.wait_for_timeout(600)
    mp.screenshot(path=OUT + '/05_mobile_matchups.png')
    sw = mp.evaluate('document.documentElement.scrollWidth'); ok('mobile no horizontal overflow (matchups)', sw <= 390, sw)
    for v, sel in [('panel', '#dossier'), ('precedents', '#pxBody'), ('scorecard', '.scoreboard')]:
        mp.click('.nav-btn[data-view="%s"]' % v); mp.wait_for_selector(sel); mp.wait_for_timeout(500)
        sw = mp.evaluate('document.documentElement.scrollWidth'); ok('mobile no horizontal overflow (%s)' % v, sw <= 390, sw)
        mp.screenshot(path=OUT + '/05_mobile_%s.png' % v)
    mp.click('.nav-btn[data-view="panel"]'); mp.wait_for_selector('.opt'); mp.click('.opt[data-opt="1"]'); mp.wait_for_selector('#reveal')
    ok('mobile VAR reveal', 'var check' in mp.inner_text('.verdict').lower())
    b.close()

print('\nCONSOLE ERRORS:', len(errors)); [print('  ', e) for e in errors]
print('BAD RESPONSES:', len(bad)); [print('  ', e) for e in bad]
print('FAILED CHECKS:', [c[0] for c in checks if not c[1]])
