#!/usr/bin/env python3
"""Synthesize the demo soundtrack: a subtle broadcast pulse bed, a referee whistle
accent, VAR confirmation chimes and soft transition whooshes. 48 kHz stereo WAV."""
import sys, wave
import numpy as np

SR = 48000
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 70.0
OUT = sys.argv[2] if len(sys.argv) > 2 else 'soundtrack.wav'
# cue times (seconds) passed as key=value
cues = dict(a.split('=') for a in sys.argv[3:])
N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(7)

def env_ad(n, attack, decay):
    tt = np.arange(n) / SR
    a = np.minimum(1.0, tt / max(attack, 1e-4))
    return a * np.exp(-np.maximum(0, tt - attack) / decay)

def place(buf, sig, start, pan=0.0):
    i = int(start * SR)
    if i >= len(buf):
        return
    sig = sig[: len(buf) - i]
    l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
    buf[i:i + len(sig), 0] += sig * l
    buf[i:i + len(sig), 1] += sig * r

bed = np.zeros((N, 2))
# --- pulse bed: 112 BPM, soft kick + sub pulse + airy pad + ticking hats
bpm = 112.0
beat = 60.0 / bpm
# pad: slow minor-ish chord (A2, E3, C4) with gentle movement
pad = np.zeros(N)
for f, amp in ((110.0, 0.5), (164.81, 0.35), (261.63, 0.22), (220.0, 0.18)):
    lfo = 1 + 0.15 * np.sin(2 * np.pi * 0.08 * t + f)
    pad += amp * lfo * (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t))
pad *= 0.05
# fade pad in/out
fade = np.minimum(1, t / 2.0) * np.minimum(1, (DUR - t) / 2.5)
pad *= fade
bed[:, 0] += pad; bed[:, 1] += np.roll(pad, 300)

k = 0
while k * beat < DUR:
    st = k * beat
    n = int(0.28 * SR)
    tt = np.arange(n) / SR
    # kick: pitch drop 120 -> 45 Hz
    f = 45 + 75 * np.exp(-tt / 0.04)
    kick = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.11)
    accent = 1.0 if k % 4 == 0 else 0.7
    place(bed, kick * 0.16 * accent * (1 if st > 0.3 else 0), st)
    # off-beat hat tick
    nh = int(0.05 * SR)
    hat = rng.standard_normal(nh) * np.exp(-np.arange(nh) / SR / 0.012)
    hat = np.diff(np.concatenate([[0], hat]))  # crude high-pass
    place(bed, hat * 0.018, st + beat / 2, pan=0.3 if k % 2 else -0.3)
    k += 1
bed *= fade[:, None]

fx = np.zeros((N, 2))

def whistle(dur=0.55):
    n = int(dur * SR); tt = np.arange(n) / SR
    # pea whistle: ~2.6 kHz with fast trill from the pea
    trill = 1 + 0.012 * np.sin(2 * np.pi * 28 * tt)
    vib = 1 + 0.004 * np.sin(2 * np.pi * 6 * tt)
    ph = 2 * np.pi * np.cumsum(2600 * trill * vib) / SR
    tone = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
    breath = rng.standard_normal(n) * 0.05
    e = np.minimum(1, tt / 0.02) * np.minimum(1, (dur - tt) / 0.08)
    # short-short-long feel: two quick blasts
    gate = np.ones(n)
    gate[(tt > 0.16) & (tt < 0.22)] = 0.15
    return (tone + breath) * e * gate * 0.11

def chime():
    n = int(1.4 * SR); tt = np.arange(n) / SR
    sig = np.zeros(n)
    for i, f in enumerate((1318.5, 1760.0, 2637.0)):  # E6 A6 E7 rising confirm
        d = max(0, 0.0) + i * 0.09
        tt2 = np.maximum(0, tt - d)
        on = (tt >= d).astype(float)
        sig += on * (np.sin(2 * np.pi * f * tt2) + 0.3 * np.sin(2 * np.pi * 2.01 * f * tt2)) * np.exp(-tt2 / 0.45) * (0.9 ** i)
    sig *= np.minimum(1, tt / 0.004)
    return sig * 0.075

def whoosh(dur=0.45):
    n = int(dur * SR); tt = np.arange(n) / SR
    noise = rng.standard_normal(n)
    # band-pass-ish by smoothing with moving average that changes over time
    sm = np.convolve(noise, np.ones(6) / 6, mode='same')
    e = np.sin(np.pi * tt / dur) ** 2
    return sm * e * 0.09

def sting():
    n = int(2.2 * SR); tt = np.arange(n) / SR
    sig = np.zeros(n)
    for f, a in ((110, 0.5), (220, 0.35), (329.63, 0.25), (440, 0.2)):
        sig += a * np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.9)
    sig += 0.25 * np.sin(2 * np.pi * np.cumsum(55 + 40 * np.exp(-tt / 0.1)) / SR) * np.exp(-tt / 0.5)
    return sig * np.minimum(1, tt / 0.005) * 0.16

def cue_list(key):
    return [float(x) for x in cues.get(key, '').split(',') if x]

for c in cue_list('sting'):
    place(fx, sting(), c)
for c in cue_list('whistle'):
    place(fx, whistle(), c)
for c in cue_list('chime'):
    place(fx, chime(), c)
for c in cue_list('whoosh'):
    place(fx, whoosh(), c, pan=0.0)

mix = bed * 0.9 + fx
# gentle soft clip / limiter
peak = np.max(np.abs(mix))
mix = np.tanh(mix * 1.1) / 1.1
# normalise to about -3 dBFS peak, then the mux step measures loudness
peak = np.max(np.abs(mix))
mix = mix / peak * 0.7
pcm = (mix * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print('wrote', OUT, 'dur', DUR, 'peak', float(np.max(np.abs(mix))))
