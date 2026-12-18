#!/usr/bin/env python3
"""Render the animated broadcast cold-open title card and the outro card (1280x720, 30fps)."""
import math, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, 'video_work')
F = '/usr/share/fonts/truetype/sand-box/google/'
def barlow(size, w='ExtraBold'):
    return ImageFont.truetype(F + 'Barlow Condensed/BarlowCondensed-%s.ttf' % w, size)
def mono(size, w=500):
    f = ImageFont.truetype(F + 'JetBrains Mono/JetBrainsMono-VariableFont_wght.ttf', size)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
def inter(size, w=500):
    f = ImageFont.truetype(F + 'Inter/Inter-VariableFont_opsz,wght.ttf', size)
    try: f.set_variation_by_axes([14, w])
    except Exception: pass
    return f

W, H, FPS = 1280, 720, 30
OBS = (7, 11, 18); CYAN = (0, 229, 255); YEL = (250, 204, 21); RED = (239, 68, 68)
CHALK = (248, 250, 252); SLATE = (148, 163, 184); EMR = (16, 185, 129)

def ease_out(t):
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def ease_io(t):
    t = max(0.0, min(1.0, t)); return 4*t*t*t if t < .5 else 1 - (-2*t + 2) ** 3 / 2

def background():
    img = Image.new('RGB', (W, H), OBS)
    glow = Image.new('RGB', (W, H), OBS)
    gd = ImageDraw.Draw(glow)
    # floodlight glows top-left and top-right
    for cx, col in ((250, (18, 60, 80)), (1030, (18, 60, 80)), (640, (14, 40, 62))):
        gd.ellipse([cx - 380, -330, cx + 380, 250], fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(90))
    img = Image.blend(img, glow, 0.9)
    d = ImageDraw.Draw(img, 'RGBA')
    # pitch lines: centre circle + halfway line, faint
    d.ellipse([W/2 - 250, H/2 - 250 + 40, W/2 + 250, H/2 + 250 + 40], outline=(255, 255, 255, 14), width=2)
    d.line([W/2, 0, W/2, H], fill=(255, 255, 255, 10), width=2)
    d.ellipse([W/2 - 5, H/2 + 35, W/2 + 5, H/2 + 45], fill=(255, 255, 255, 30))
    # scanlines
    for y in range(0, H, 4):
        d.line([0, y, W, y], fill=(0, 0, 0, 28))
    # vignette
    vg = Image.new('L', (W, H), 0)
    vd = ImageDraw.Draw(vg)
    vd.ellipse([-200, -160, W + 200, H + 160], fill=255)
    vg = vg.filter(ImageFilter.GaussianBlur(120))
    dark = Image.new('RGB', (W, H), (2, 4, 8))
    img = Image.composite(img, dark, vg)
    return img

BG = background()

def brackets(d, x0, y0, x1, y1, col, L=34, wdt=3, a=255):
    c = col + (a,)
    for (x, y, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line([x, y, x + sx * L, y], fill=c, width=wdt)
        d.line([x, y, x, y + sy * L], fill=c, width=wdt)

def card_icon(img, x, y, w, h, col, angle):
    c = Image.new('RGBA', (w + 20, h + 20), (0, 0, 0, 0))
    cd = ImageDraw.Draw(c)
    cd.rounded_rectangle([10, 10, 10 + w, 10 + h], radius=6, fill=col + (255,))
    c = c.rotate(angle, resample=Image.BICUBIC, expand=False)
    img.paste(c, (int(x), int(y)), c)

def text_w(d, s, f):
    return d.textlength(s, font=f)

def draw_center(d, y, s, f, fill, alpha=255, dx=0):
    w = text_w(d, s, f)
    d.text(((W - w) / 2 + dx, y), s, font=f, fill=fill + (alpha,))

def pill(d, cx, y, s, f, fg, border, alpha=255, pad_x=18, pad_y=8):
    w = text_w(d, s, f)
    asc, desc = f.getmetrics()
    h = asc + desc
    x0 = cx - w / 2 - pad_x; x1 = cx + w / 2 + pad_x
    d.rounded_rectangle([x0, y - pad_y, x1, y + h + pad_y], radius=(h + 2 * pad_y) / 2,
                        fill=(13, 21, 34, int(230 * alpha / 255)), outline=border + (alpha,), width=2)
    d.text((cx - w / 2, y), s, font=f, fill=fg + (alpha,))

def title_frame(t, dur):
    img = BG.copy().convert('RGBA')
    d = ImageDraw.Draw(img, 'RGBA')
    # VAR monitor frame draws in
    p = ease_out(t / 0.6)
    brackets(d, 48, 40, W - 48, H - 40, CYAN, L=int(10 + 44 * p), a=int(220 * p))
    # sweep line
    if 0.2 < t < 1.6:
        sx = -200 + (W + 400) * ease_io((t - 0.2) / 1.4)
        sw = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sw)
        sd.polygon([(sx, 0), (sx + 90, 0), (sx - 30, H), (sx - 120, H)], fill=CYAN + (38,))
        img.alpha_composite(sw)
    # top status
    a = int(255 * ease_out((t - 0.3) / 0.5))
    if a > 0:
        f = mono(17, 600)
        s = 'VAR REVIEW ROOM  ·  ENGLISH FA WRITTEN REASONS  ·  SEASONS 2021-22 TO 2026-27'
        w = text_w(d, s, f)
        x = (W - w) / 2
        blink = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 5))
        d.ellipse([x - 26, 92, x - 14, 104], fill=RED + (int(a * blink),))
        d.text((x, 84), s, font=f, fill=CYAN + (a,))
    # cards
    pc = ease_out((t - 0.5) / 0.7)
    if pc > 0:
        card_icon(img, 548 - 40 * (1 - pc), 132 - 30 * (1 - pc), 64, 96, YEL, -10)
        card_icon(img, 640 + 40 * (1 - pc), 140 - 30 * (1 - pc), 64, 96, RED, 9)
    # title lines slam in
    f1 = barlow(132); f2 = barlow(132)
    p1 = ease_out((t - 0.9) / 0.55)
    if p1 > 0:
        draw_center(d, 262 + 40 * (1 - p1), 'SAME OFFENCE.', f1, CHALK, int(255 * p1))
    p2 = ease_out((t - 1.35) / 0.55)
    if p2 > 0:
        draw_center(d, 392 + 40 * (1 - p2), 'DIFFERENT BAN.', f2, YEL, int(255 * p2))
    # divider
    p3 = ease_io((t - 2.0) / 0.6)
    if p3 > 0:
        half = 330 * p3
        d.line([W/2 - half, 548, W/2 + half, 548], fill=CYAN + (200,), width=2)
    p4 = ease_out((t - 2.3) / 0.6)
    if p4 > 0:
        draw_center(d, 566, '473 ENGLISH FA DISCIPLINARY RULINGS   ·   3,875 PAGES   ·   1,552,928 TOKENS IN ONE SUBQ SAVANT CALL',
                    mono(19, 600), CHALK, int(255 * p4), dx=0)
    p5 = ease_out((t - 3.0) / 0.6)
    if p5 > 0:
        pill(d, W / 2, 632, 'SUBQUADRATIC CONTEXTMAXXING  ·  LONG-CONTEXT DISCIPLINARY CONSISTENCY EXPLORER', mono(15, 500), SLATE, (40, 60, 86), int(255 * p5))
    # fade out at end
    fo = 1.0
    if t > dur - 0.35:
        fo = max(0.0, (dur - t) / 0.35)
    img = img.convert('RGB')
    if t < 0.25:
        img = Image.blend(Image.new('RGB', (W, H), (0, 0, 0)), img, t / 0.25)
    if fo < 1:
        img = Image.blend(Image.new('RGB', (W, H), (0, 0, 0)), img, fo)
    return img

def outro_frame(t, dur):
    img = BG.copy().convert('RGBA')
    d = ImageDraw.Draw(img, 'RGBA')
    p = ease_out(t / 0.5)
    brackets(d, 48, 40, W - 48, H - 40, CYAN, L=int(10 + 44 * p), a=int(220 * p))
    pc = ease_out((t - 0.2) / 0.6)
    if pc > 0:
        card_icon(img, 560, 92, 58, 88, YEL, -10)
        card_icon(img, 648, 100, 58, 88, RED, 9)
    p1 = ease_out((t - 0.4) / 0.5)
    if p1 > 0:
        draw_center(d, 214 + 30 * (1 - p1), 'SAME OFFENCE,', barlow(112), CHALK, int(255 * p1))
        draw_center(d, 322 + 30 * (1 - p1), 'DIFFERENT BAN', barlow(112), YEL, int(255 * p1))
    p2 = ease_io((t - 1.0) / 0.5)
    if p2 > 0:
        half = 330 * p2
        d.line([W/2 - half, 462, W/2 + half, 462], fill=CYAN + (200,), width=2)
    p3 = ease_out((t - 1.2) / 0.5)
    if p3 > 0:
        draw_center(d, 484, 'BUILT WITH SUBQ SAVANT 1.4   ·   100% VERIFIED FA PDF RECEIPTS', mono(21, 600), CHALK, int(255 * p3))
    # stat chips
    chips = [('473', 'FA RULINGS', CYAN), ('30/30', 'VERIFIED QUOTES', EMR), ('8/8 vs 0/8', 'SAVANT vs RAG', YEL)]
    p4 = ease_out((t - 1.7) / 0.5)
    if p4 > 0:
        cw, gap = 250, 26
        total = cw * 3 + gap * 2
        x = (W - total) / 2
        y = 540 + 20 * (1 - p4)
        a = int(255 * p4)
        for val, lab, col in chips:
            d.rounded_rectangle([x, y, x + cw, y + 92], radius=12, fill=(13, 21, 34, int(235 * p4)), outline=(40, 60, 86, a), width=2)
            fv = barlow(46); fl = mono(13, 600)
            wv = text_w(d, val, fv)
            d.text((x + (cw - wv) / 2, y + 6), val, font=fv, fill=col + (a,))
            wl = text_w(d, lab, fl)
            d.text((x + (cw - wl) / 2, y + 62), lab, font=fl, fill=SLATE + (a,))
            x += cw + gap
    img = img.convert('RGB')
    if t < 0.3:
        img = Image.blend(Image.new('RGB', (W, H), (0, 0, 0)), img, t / 0.3)
    if t > dur - 1.0:
        img = Image.blend(Image.new('RGB', (W, H), (0, 0, 0)), img, max(0.0, (dur - t) / 1.0))
    return img

def render(kind, dur, fn):
    out = os.path.join(WORK, kind)
    os.makedirs(out, exist_ok=True)
    n = int(round(dur * FPS))
    for i in range(n):
        fn(i / FPS, dur).save(os.path.join(out, 'f%04d.png' % i))
    print(kind, n, 'frames')

if __name__ == '__main__':
    render('title', 8.0, title_frame)
    render('outro', 6.0, outro_frame)
    title_frame(5.0, 8.0).save(os.path.join(WORK, 'title_preview.png'))
    outro_frame(3.5, 6.0).save(os.path.join(WORK, 'outro_preview.png'))
