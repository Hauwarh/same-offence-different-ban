#!/usr/bin/env python3
"""Record real live interactions of the VAR Review Room app (docs/ served locally)
as four Playwright video clips, one per storyboard beat, and log event times
relative to each clip's start so captions and sound cues can be placed exactly."""
import json, os, sys, time, shutil
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8766/'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'video_work')
RAW = os.path.join(OUT, 'raw')
os.makedirs(RAW, exist_ok=True)

CURSOR_JS = r"""
(() => {
  if (window.__cur) return; window.__cur = true;
  const add = () => {
    if (document.getElementById('__demo_cursor')) return;
    const c = document.createElement('div');
    c.id = '__demo_cursor';
    c.style.cssText = 'position:fixed;left:0;top:0;width:22px;height:22px;z-index:99999;pointer-events:none;transform:translate(-100px,-100px);transition:none;filter:drop-shadow(0 2px 3px rgba(0,0,0,.7))';
    c.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22"><path d="M4 2 L4 19 L8.5 15 L11.5 21.5 L14.5 20 L11.5 13.8 L18 13.5 Z" fill="#fff" stroke="#070B12" stroke-width="1.4"/></svg>';
    document.documentElement.appendChild(c);
    const r = document.createElement('div');
    r.id = '__demo_ring';
    r.style.cssText = 'position:fixed;left:0;top:0;width:44px;height:44px;border-radius:50%;border:3px solid #00E5FF;z-index:99998;pointer-events:none;opacity:0;transform:translate(-100px,-100px)';
    document.documentElement.appendChild(r);
    document.addEventListener('mousemove', e => { c.style.transform = 'translate(' + e.clientX + 'px,' + e.clientY + 'px)'; }, true);
    document.addEventListener('mousedown', e => {
      r.style.transition = 'none'; r.style.opacity = '0.95';
      r.style.transform = 'translate(' + (e.clientX - 22) + 'px,' + (e.clientY - 22) + 'px) scale(.4)';
      requestAnimationFrame(() => { r.style.transition = 'transform .45s ease-out, opacity .45s ease-out'; r.style.opacity = '0';
        r.style.transform = 'translate(' + (e.clientX - 22) + 'px,' + (e.clientY - 22) + 'px) scale(1.25)'; });
    }, true);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', add); else add();
})();
"""

class Rec:
    def __init__(self, page, name):
        self.page, self.name, self.events = page, name, []
        self.t0 = time.monotonic()
    def mark(self, label):
        self.events.append({'t': round(time.monotonic() - self.t0, 3), 'event': label})
    def wait(self, s):
        self.page.wait_for_timeout(int(s * 1000))

def glide(page, x, y, steps=28):
    page.mouse.move(x, y, steps=steps)

def move_to(page, locator, dx=0.5, dy=0.5, steps=28):
    locator.scroll_into_view_if_needed()
    b = locator.bounding_box()
    glide(page, b['x'] + b['width'] * dx, b['y'] + b['height'] * dy, steps)

def click(page, locator, **kw):
    move_to(page, locator, **kw)
    page.wait_for_timeout(220)
    page.mouse.down(); page.wait_for_timeout(70); page.mouse.up()

def smooth_scroll_to(page, selector, offset=90, duration=1400):
    page.evaluate("""([sel, off, dur]) => new Promise(res => {
        const el = document.querySelector(sel);
        const start = window.scrollY;
        const end = Math.max(0, el.getBoundingClientRect().top + start - off);
        const t0 = performance.now();
        const ease = t => t < .5 ? 4*t*t*t : 1 - Math.pow(-2*t + 2, 3) / 2;
        function step(now) {
            const p = Math.min(1, (now - t0) / dur);
            window.scrollTo({ top: start + (end - start) * ease(p), behavior: 'instant' });
            if (p < 1) requestAnimationFrame(step); else res();
        }
        requestAnimationFrame(step);
    })""", [selector, offset, duration])

def smooth_scroll_by(page, dy, duration=1400):
    page.evaluate("""([dy, dur]) => new Promise(res => {
        const start = window.scrollY; const t0 = performance.now();
        const ease = t => t < .5 ? 4*t*t*t : 1 - Math.pow(-2*t + 2, 3) / 2;
        function step(now) {
            const p = Math.min(1, (now - t0) / dur);
            window.scrollTo({ top: start + dy * ease(p), behavior: 'instant' });
            if (p < 1) requestAnimationFrame(step); else res();
        }
        requestAnimationFrame(step);
    })""", [dy, duration])

def new_ctx(browser, name):
    ctx = browser.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1,
                              record_video_dir=RAW, record_video_size={'width': 1280, 'height': 720})
    ctx.add_init_script(CURSOR_JS)
    page = ctx.new_page()
    rec = Rec(page, name)
    return ctx, page, rec

def finish(ctx, page, rec, fname):
    vid = page.video
    ctx.close()
    src = vid.path()
    dst = os.path.join(RAW, fname)
    shutil.move(src, dst)
    return dst

log = {}

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--force-device-scale-factor=1', '--hide-scrollbars'])

    # ---------- Beat 2: Head-to-Head ----------
    ctx, page, rec = new_ctx(browser, 'matchups')
    page.goto(BASE + '#/matchups'); page.wait_for_selector('.mu')
    page.mouse.move(900, 420)
    rec.mark('loaded'); rec.wait(1.6)
    rec.mark('scroll_start')
    smooth_scroll_by(page, 520, 2200); rec.wait(0.8)
    # scroll so M02 card header sits under the nav
    page.evaluate("() => { const c = document.querySelector('[data-receipts=\"M02\"]').closest('.mu'); c.id = 'mu-M02'; }")
    smooth_scroll_to(page, '#mu-M02', 118, 2600)
    rec.mark('m02_in_view'); rec.wait(3.2)
    btn = page.locator('[data-receipts="M02"]')
    move_to(page, btn); rec.wait(0.3)
    rec.mark('m02_receipts_click'); click(page, btn)
    page.wait_for_selector('#rc-M02.open'); rec.wait(0.6)
    smooth_scroll_to(page, '#rc-M02', 150, 1200)
    rec.mark('m02_receipts_open'); rec.wait(3.4)
    link = page.locator('#rc-M02 a').first
    move_to(page, link); rec.mark('m02_hover_pdf_link'); rec.wait(1.6)
    page.evaluate("() => { const c = document.querySelector('[data-receipts=\"M09\"]').closest('.mu'); c.id = 'mu-M09'; }")
    rec.mark('scroll_to_m09')
    smooth_scroll_to(page, '#mu-M09', 118, 2800)
    rec.mark('m09_in_view'); rec.wait(3.6)
    rec.mark('end'); rec.wait(0.4)
    log['matchups'] = {'file': finish(ctx, page, rec, 'beat2_matchups.webm'), 'events': rec.events}

    # ---------- Beat 3: You Be the Panel ----------
    ctx, page, rec = new_ctx(browser, 'panel')
    page.goto(BASE + '#/matchups'); page.wait_for_selector('.mu')
    page.mouse.move(1000, 500)
    rec.mark('loaded'); rec.wait(0.8)
    rec.mark('nav_panel_click')
    click(page, page.locator('.nav-btn[data-view="panel"]'))
    page.wait_for_selector('#opts'); rec.wait(0.5)
    smooth_scroll_to(page, '#dossier', 110, 1200)
    rec.mark('dossier_in_view'); rec.wait(3.6)
    opt = page.locator('.opt[data-opt="0"]')
    move_to(page, opt); rec.wait(0.8)
    rec.mark('option_a_click'); click(page, opt)
    page.wait_for_selector('#reveal'); rec.wait(0.3)
    rec.mark('reveal_shown')
    smooth_scroll_by(page, 330, 1300)
    rec.mark('reveal_in_view'); rec.wait(5.5)
    rec.mark('end'); rec.wait(0.4)
    log['panel'] = {'file': finish(ctx, page, rec, 'beat3_panel.webm'), 'events': rec.events}

    # ---------- Beat 4: Precedent Explorer ----------
    ctx, page, rec = new_ctx(browser, 'precedents')
    page.goto(BASE + '#/panel'); page.wait_for_selector('#opts')
    page.mouse.move(1000, 500)
    rec.mark('loaded'); rec.wait(0.6)
    rec.mark('nav_precedents_click')
    click(page, page.locator('.nav-btn[data-view="precedents"]'))
    page.wait_for_selector('table.cases'); rec.wait(0.8)
    smooth_scroll_to(page, '.insight', 170, 1200)
    rec.mark('insights_in_view'); rec.wait(3.2)
    rec.mark('scroll_insights')
    smooth_scroll_by(page, 420, 2200); rec.wait(1.2)
    rec.mark('scroll_to_db')
    smooth_scroll_to(page, '#pxQ', 250, 2200); rec.wait(0.6)
    rec.mark('db_in_view')
    q = page.locator('#pxQ')
    click(page, q); rec.mark('search_typing')
    page.keyboard.type('betting', delay=150); rec.wait(1.8)
    rec.mark('search_done')
    sel = page.locator('#pxOff')
    click(page, sel); rec.wait(0.5)
    page.keyboard.press('Escape')
    sel.select_option(label='E8 Betting'); rec.mark('offence_filter_e8'); rec.wait(0.4)
    q2 = page.locator('#pxQ'); click(page, q2); page.keyboard.press('Control+A'); page.keyboard.press('Backspace')
    rec.mark('search_cleared'); rec.wait(1.0)
    smooth_scroll_by(page, 260, 1400)
    rec.mark('results_in_view'); rec.wait(2.6)
    rec.mark('end'); rec.wait(0.4)
    log['precedents'] = {'file': finish(ctx, page, rec, 'beat4_precedents.webm'), 'events': rec.events}

    # ---------- Beat 5: Scorecard ----------
    ctx, page, rec = new_ctx(browser, 'scorecard')
    page.goto(BASE + '#/precedents'); page.wait_for_selector('table.cases')
    page.mouse.move(1000, 500)
    rec.mark('loaded'); rec.wait(0.6)
    rec.mark('nav_scorecard_click')
    click(page, page.locator('.nav-btn[data-view="scorecard"]'))
    page.wait_for_selector('.qbtn'); rec.wait(1.2)
    rec.mark('scoreboard_in_view'); rec.wait(2.4)
    rec.mark('scroll_metrics')
    smooth_scroll_by(page, 520, 2400); rec.wait(2.6)
    rec.mark('scroll_questions')
    smooth_scroll_to(page, '.qbtn', 200, 1800); rec.wait(0.8)
    qb = page.locator('.qbtn[data-q="Q6"]')
    if qb.count() == 0: qb = page.locator('.qbtn').nth(5)
    move_to(page, qb); rec.wait(0.5)
    rec.mark('question_click'); click(page, qb); rec.wait(0.8)
    smooth_scroll_by(page, 380, 1400)
    rec.mark('inspector_in_view'); rec.wait(4.0)
    rec.mark('end'); rec.wait(0.4)
    log['scorecard'] = {'file': finish(ctx, page, rec, 'beat5_scorecard.webm'), 'events': rec.events}

    browser.close()

json.dump(log, open(os.path.join(OUT, 'record_log.json'), 'w'), indent=1)
print(json.dumps({k: v['events'] for k, v in log.items()}, indent=1))
