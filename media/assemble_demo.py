#!/usr/bin/env python3
"""Assemble the 70 s broadcast demo: title card + 4 recorded app beats + outro,
broadcast lower-third captions, dip-to-black cuts, and the synthesized soundtrack."""
import json, os, subprocess
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, 'video_work')
RAW = os.path.join(WORK, 'raw')
BAND = 92
LT = os.path.join(WORK, 'lowerthirds')
SEG = os.path.join(WORK, 'segments')
os.makedirs(LT, exist_ok=True); os.makedirs(SEG, exist_ok=True)
F = '/usr/share/fonts/truetype/sand-box/google/'
FPS = 30
CYAN = (0, 229, 255); YEL = (250, 204, 21); CHALK = (248, 250, 252); SLATE = (148, 163, 184); EMR = (16, 185, 129)

def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

def barlow(sz): return ImageFont.truetype(F + 'Barlow Condensed/BarlowCondensed-Bold.ttf', sz)
def mono(sz):
    f = ImageFont.truetype(F + 'JetBrains Mono/JetBrainsMono-VariableFont_wght.ttf', sz)
    try: f.set_variation_by_axes([600])
    except Exception: pass
    return f

def lower_third(name, kicker, headline, accent=CYAN):
    """1280x92 caption BAND (bottom strip only). It is vstacked strictly BELOW the app footage."""
    img = Image.new('RGBA', (1280, BAND), (7, 11, 18, 255))
    d = ImageDraw.Draw(img)
    # thin divider line separating the caption band from the app footage above
    d.line([(0, 0), (1280, 0)], fill=(40, 60, 86, 255), width=1)
    fk, fh = mono(15), barlow(34)
    wk = d.textlength(kicker, font=fk); wh = d.textlength(headline, font=fh)
    w = int(max(wk, wh) + 64)
    x0, y0, h = 28, 10, BAND - 20
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=8, fill=(12, 18, 28, 255), outline=(40, 60, 86, 255), width=1)
    d.rounded_rectangle([x0, y0, x0 + 8, y0 + h], radius=3, fill=accent + (255,))
    d.text((x0 + 26, y0 + 10), kicker, font=fk, fill=accent + (255,))
    d.text((x0 + 26, y0 + 34), headline, font=fh, fill=CHALK + (255,))
    p = os.path.join(LT, name + '.png')
    img.save(p)
    return p

# ---- timeline ---------------------------------------------------------------------------
# Each segment: (source, start, duration). Recorded clips are 25 fps; converted to 30 fps.
TITLE = 8.0; OUTRO = 6.0
beats = {
 'beat2': ('beat2_matchups.webm', [(0.45, 2.2), (7.0, 4.9), (14.3, 5.6), (22.4, 3.3)]),
 'beat3': ('beat3_panel.webm', [(1.3, 15.0)]),
 'beat4': ('beat4_precedents.webm', [(3.5, 4.2), (12.8, 7.8)]),
 'beat5': ('beat5_scorecard.webm', [(2.3, 6.5), (14.2, 6.5)]),
}
order = ['title', 'beat2', 'beat3', 'beat4', 'beat5', 'outro']

def seg_from_clip(src, start, dur, out):
    run(['ffmpeg', '-y', '-v', 'error', '-ss', '%.3f' % start, '-i', os.path.join(RAW, src), '-t', '%.3f' % dur,
         '-vf', 'fps=%d,scale=1280:%d:force_original_aspect_ratio=decrease:flags=lanczos,pad=1280:%d:(ow-iw)/2:(oh-ih)/2:color=0x070B12,setsar=1,format=yuv420p' % (FPS, 720 - BAND, 720 - BAND), '-an',
         '-c:v', 'libx264', '-preset', 'fast', '-crf', '14', out])

def seg_from_frames(folder, dur, out):
    run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(FPS), '-i', os.path.join(WORK, folder, 'f%04d.png'),
         '-t', '%.3f' % dur, '-vf', 'setsar=1,format=yuv420p', '-c:v', 'libx264', '-preset', 'fast', '-crf', '14', out])

# Build each beat as one file (cuts inside a beat are straight cuts), with lower thirds.
segments = []   # (name, path, duration)
seg_from_frames('title', TITLE, os.path.join(SEG, 'title.mp4')); segments.append(('title', os.path.join(SEG, 'title.mp4'), TITLE))

captions = {
 'beat2': [
   (0.3, 6.6, 'lt_b2a', '01  ·  HEAD-TO-HEAD  ·  TALE OF THE TAPE', '10 VERIFIED MATCHUPS FROM 473 FA WRITTEN REASONS', CYAN),
   (7.4, 12.4, 'lt_b2b', 'M02  ·  SAME OFFENCE, SAME BAN', 'ROMERO £50,000  vs  VAN DIJK £100,000', YEL),
   (12.9, 15.8, 'lt_b2c', 'M09  ·  BETTING RULE BREACHES', 'TONEY 8-MONTH BAN  vs  TONALI 2-MONTH SUSPENDED BAN', YEL),
 ],
 'beat3': [
   (0.3, 7.0, 'lt_b3a', '02  ·  YOU BE THE PANEL', 'RONALDO AT GOODISON PARK: WHAT BAN WOULD YOU GIVE?', CYAN),
   (7.6, 14.8, 'lt_b3b', 'VAR CHECK  ·  RULING CONFIRMED', 'REAL FA SANCTION: 2-MATCH BAN + £50,000 FINE', EMR),
 ],
 'beat4': [
   (0.3, 4.0, 'lt_b4a', '03  ·  PRECEDENT EXPLORER', '5 CROSS-ARCHIVE PATTERNS SAVANT FOUND ACROSS ALL 473 RULINGS', CYAN),
   (4.5, 11.8, 'lt_b4b', 'SEARCH & FILTER ALL 473 RULINGS', 'EVERY RULING LINKS TO ITS OFFICIAL FA PDF', CYAN),
 ],
 'beat5': [
   (0.3, 6.3, 'lt_b5a', '04  ·  SAVANT vs RETRIEVAL', 'FULL CONTEXT 8/8 COMPLETE  vs  BM25 TOP-8 RAG 0/8', YEL),
   (6.8, 12.8, 'lt_b5b', '8-QUESTION INSPECTOR', 'RECALL 100% vs 46.9%   ·   SANCTION ACCURACY 100% vs 19.8%', YEL),
 ],
}

for b in ['beat2', 'beat3', 'beat4', 'beat5']:
    src, cuts = beats[b]
    parts = []
    for i, (st, du) in enumerate(cuts):
        p = os.path.join(SEG, '%s_%d.mp4' % (b, i))
        seg_from_clip(src, st, du, p); parts.append(p)
    lst = os.path.join(SEG, b + '.txt')
    with open(lst, 'w') as f:
        for p in parts: f.write("file '%s'\n" % p)
    joined = os.path.join(SEG, b + '_joined.mp4')
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', joined])
    dur = sum(du for _, du in cuts)
    # Caption band: build a 1280x92 strip (dark base + animated captions), then vstack it
    # strictly BELOW the 1280x628 app footage, so the band occupies y=628..720 and never covers the app.
    inputs = ['-f', 'lavfi', '-t', '%.3f' % dur, '-i', 'color=c=0x070B12:s=1280x%d:r=%d' % (BAND, FPS)]
    fc = []
    last = '0:v'
    for j, (a, z, nm, kick, head, acc) in enumerate(captions[b]):
        png = lower_third(nm, kick, head, acc)
        inputs += ['-loop', '1', '-framerate', str(FPS), '-t', '%.3f' % dur, '-i', png]
        idx = j + 1
        fc.append("[%d:v]format=rgba,fade=t=in:st=%.2f:d=0.35:alpha=1,fade=t=out:st=%.2f:d=0.3:alpha=1[l%d]" % (idx, a, z - 0.3, j))
        # slide in from left: x offset from -60 to 0 during fade-in
        fc.append("[%s][l%d]overlay=x='if(lt(t,%.2f),-60*pow(1-min(1,max(0,(t-%.2f)/0.35)),3),0)':y=0:eof_action=pass:format=auto[v%d]" % (last, j, a + 0.35, a, j))
        last = 'v%d' % j
    fc.append('[%s]format=yuv420p,setsar=1[band]' % last)
    inputs += ['-i', joined]
    jidx = len(captions[b]) + 1
    fc.append('[%d:v]scale=1280:%d,setsar=1,format=yuv420p[app]' % (jidx, 720 - BAND))
    fc.append('[app][band]vstack=inputs=2,format=yuv420p[outv]')
    out = os.path.join(SEG, b + '.mp4')
    run(['ffmpeg', '-y', '-v', 'error'] + inputs + ['-filter_complex', ';'.join(fc), '-map', '[outv]',
         '-t', '%.3f' % dur, '-r', str(FPS), '-c:v', 'libx264', '-preset', 'fast', '-crf', '14', '-pix_fmt', 'yuv420p', out])
    segments.append((b, out, dur))

seg_from_frames('outro', OUTRO, os.path.join(SEG, 'outro.mp4')); segments.append(('outro', os.path.join(SEG, 'outro.mp4'), OUTRO))

# ---- join with short dip-to-black at each boundary -----------------------------------------
inputs = []
fc = []
starts = {}
tcur = 0.0
for i, (nm, p, du) in enumerate(segments):
    starts[nm] = tcur
    inputs += ['-i', p]
    fin = 0.0 if i == 0 else 0.22
    fout_st = du - 0.22 if i < len(segments) - 1 else du
    f = '[%d:v]fps=%d,trim=duration=%.3f,setpts=PTS-STARTPTS' % (i, FPS, du)
    if fin: f += ',fade=t=in:st=0:d=%.2f' % fin
    if i < len(segments) - 1: f += ',fade=t=out:st=%.3f:d=0.22' % fout_st
    fc.append(f + '[s%d]' % i)
    tcur += du
fc.append(''.join('[s%d]' % i for i in range(len(segments))) + 'concat=n=%d:v=1:a=0[v]' % len(segments))
total = tcur
silent = os.path.join(WORK, 'video_silent.mp4')
run(['ffmpeg', '-y', '-v', 'error'] + inputs + ['-filter_complex', ';'.join(fc), '-map', '[v]',
     '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(FPS), silent])

# ---- soundtrack ---------------------------------------------------------------------------
b2, b3, b4, b5, ou = (starts[k] for k in ['beat2', 'beat3', 'beat4', 'beat5', 'outro'])
reveal = b3 + (8.531 - 1.3)          # option A click -> reveal
receipts = b2 + (11.647 - 7.0) + 2.2  # receipts click inside 2nd cut of beat2
cues = {
 'sting': '0.15,%.2f' % (ou + 0.1),
 'whistle': '7.75,%.2f' % (b3 + 0.2),
 'chime': '%.2f,%.2f' % (receipts, reveal + 0.25),
 'whoosh': ','.join('%.2f' % (starts[k] - 0.2) for k in ['beat2', 'beat4', 'beat5', 'outro']),
}
wav = os.path.join(WORK, 'soundtrack.wav')
subprocess.run(['python3', os.path.join(HERE, 'make_audio.py'), '%.3f' % total, wav] + ['%s=%s' % kv for kv in cues.items()], check=True)

final = os.path.join(HERE, 'demo_broadcast.mp4')
# loudness-normalise to about -17 LUFS, true peak -2 dB
run(['ffmpeg', '-y', '-v', 'error', '-i', silent, '-i', wav,
     '-filter_complex', '[1:a]loudnorm=I=-17:TP=-2:LRA=9,afade=t=in:st=0:d=0.4,afade=t=out:st=%.2f:d=1.6,aresample=48000[a]' % (total - 1.6),
     '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-ac', '2',
     '-movflags', '+faststart', '-shortest', final])
json.dump({'starts': starts, 'total': total, 'cues': cues, 'reveal': reveal, 'receipts': receipts}, open(os.path.join(WORK, 'timeline.json'), 'w'), indent=1)
print(json.dumps({'starts': starts, 'total': total, 'cues': cues}, indent=1))
print('final', final)
