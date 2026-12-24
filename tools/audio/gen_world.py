"""Suoni dei livelli e delle creature della mod: tutto sintetizzato qui, nessun campione esterno.

Uso: python3 tools/audio/gen_world.py [nome ...]
Scrive mod/bstone_mod/sfx/<nome>.ogg (22050 Hz mono). I suoni continui (LOOPS) si chiudono senza
click: la coda e' sovrapposta all'inizio (dissolvenza incrociata) e la giunzione viene misurata.
"""
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 22050
OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../mod/bstone_mod/sfx'))
rng = np.random.default_rng(1959)


def T(d): return np.arange(int(SR * d)) / SR
def noise(d): return rng.normal(0, 1, int(SR * d))
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, min(hi, SR / 2 - 50)], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def env(d, a=.005, k=6.0): t = T(d); return np.minimum(1, t / a) * np.exp(-k * t / d)
def norm(x, p=.85): return x / max(1e-9, np.abs(x).max()) * p


def at(total, *parts):
    """parti: (istante, segnale)"""
    y = np.zeros(int(SR * total) + 1)
    for s, x in parts:
        i = int(s * SR); n = min(len(x), len(y) - i)
        if n > 0: y[i:i + n] += x[:n]
    return y


def reverb(x, d=1.2, mix=.35, tone=2600):
    n = int(SR * d); ir = lp(rng.normal(0, 1, n), tone) * np.exp(-5.5 * np.arange(n) / n); ir /= np.sqrt((ir ** 2).sum())
    m = 1 << int(np.ceil(np.log2(len(x) + n))); w = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:len(x) + n]
    y = np.zeros(len(x) + n); y[:len(x)] = x * (1 - mix); return y + w * mix


def modes(d, fs, ds, amps=None):
    """corpo risonante (metallo, vetro, legno): somma di parziali che si smorzano"""
    t = T(d); amps = amps or [1 / (i + 1) ** .6 for i in range(len(fs))]
    return sum(a * np.sin(6.2832 * f * t + rng.random() * 6) * np.exp(-t / q) for f, q, a in zip(fs, ds, amps))


def sweep(d, f0, f1, shape='saw', curve=1.0):
    t = T(d); f = f0 + (f1 - f0) * (t / d) ** curve; ph = np.cumsum(f) / SR
    return 2 * (ph % 1) - 1 if shape == 'saw' else (np.sign(np.sin(6.2832 * ph)) if shape == 'sq' else np.sin(6.2832 * ph))


def loopify(x, fade=1.0):
    n = int(fade * SR); body = x[:-n].copy(); tail = x[-n:]; k = np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    body[:n] = body[:n] * np.sqrt(k) + tail * np.sqrt(1 - k)
    return body


# ---- passi ------------------------------------------------------------------
def step(kind, i):
    th = np.sin(6.2832 * np.cumsum(np.linspace(120, 60, int(SR * .09))) / SR) * np.exp(-np.linspace(0, 6, int(SR * .09)))
    sc = bp(noise(.07), 900 + i * 120, 4200) * env(.07, .002, 7)
    if kind == 'echo': return norm(reverb(at(.2, (0, th * .8), (.004, sc * .35), (.055, sc * .18)), 1.5, .42, 1900), .7)
    if kind == 'metal': return norm(at(.45, (0, th * .7), (0, sc * .2), (.002, modes(.4, [210 + i * 13, 467 + i * 21, 812, 1330 + i * 40], [.09, .07, .05, .03]) * .5)), .7)
    clank = modes(.35, [146 + i * 8, 391, 688 + i * 17, 1204], [.12, .08, .05, .03]) * .8
    suck = bp(noise(.12), 200, 700) * np.linspace(0, 1, int(SR * .12)) ** 2
    return norm(lp(at(.5, (0, clank), (0, th), (.27, suck * .25)), 1500), .7)


# ---- metro e scalo ----------------------------------------------------------
def metro_wind():
    d = 13.0; t = T(d); n = noise(d); a = .55 + .3 * np.sin(6.2832 * t / 5.3) + .15 * np.sin(6.2832 * t / 2.1 + 1)
    w = lp(n, 420) * 1.2 + bp(n, 520, 760, 3) * .55 * a + bp(noise(d), 300, 340, 2) * .5 * (1 - a)
    drip = [(s, reverb(np.sin(6.2832 * np.cumsum(np.linspace(900, 1700, int(SR * .035))) / SR) * env(.035, .002, 4) * .5, .9, .6)) for s in (1.7, 4.9, 6.1, 9.4)]
    return loopify(norm(w * a, .5) + at(d, *drip)[:len(w)] * .28, 1.6)
def metro_train_distant():
    d = 10.; t = T(d); e = np.exp(-((t - 4.8) / 2.3) ** 2); r = lp(noise(d), 170, 3) * 3 + bp(noise(d), 300, 900) * .25
    clack = at(d, *[(s, lp(noise(.06), 700) * env(.06, .002, 6) * 2) for b in np.arange(1.2, 8.6, .62) for s in (b, b + .13)])[:len(t)]
    sq = bp(noise(d), 2300, 2500, 3) * np.exp(-((t - 6.6) / .8) ** 2) * .5
    return norm(reverb((r + clack * 1.2) * e + sq, 1.8, .4, 1400), .8)
def door_rusty_open(): d = 1.0; q = sweep(d, 190, 340, 'saw', 2) * (1 + .6 * np.sin(6.2832 * 23 * T(d))); return norm(reverb(at(1.3, (0, modes(.3, [180, 430, 960], [.08, .05, .03])), (.08, bp(q, 500, 2600) * env(d, .1, 2) * .7), (.95, modes(.35, [95, 212, 530], [.12, .08, .05]))), .9, .3), .8)
def door_rusty_close(): return norm(reverb(at(1.1, (0, bp(sweep(.6, 330, 180) * (1 + .6 * np.sin(6.2832 * 21 * T(.6))), 500, 2400) * .5), (.6, modes(.5, [78, 171, 402, 890], [.16, .12, .07, .04]) * 1.4), (.6, lp(noise(.1), 900) * env(.1, .001, 6))), 1.0, .32), .85)
def door_wood_open(): d = .7; q = sweep(d, 260, 420, 'saw') * (.5 + .5 * np.sign(np.sin(6.2832 * (17 + 9 * T(d)) * T(d)))); return norm(at(.95, (0, modes(.08, [1400, 2600], [.02, .012]) * .6), (.07, bp(q, 500, 1900) * env(d, .1, 2) * .45), (.0, lp(noise(.05), 800) * env(.05))), .7)
def door_wood_close(): return norm(at(.7, (0, bp(sweep(.35, 400, 250), 500, 1700) * env(.35, .05, 2) * .3), (.35, modes(.3, [92, 168, 310, 520], [.06, .05, .03, .02]) * 1.2), (.36, lp(noise(.06), 1200) * env(.06)), (.40, modes(.05, [1800], [.01]) * .5)), .85)
def harbor_hum():
    d = 12.; t = T(d); h = sum(np.sin(6.2832 * f * t) * a for f, a in ((50, .5), (100, .35), (150, .16), (200, .08))) * (.8 + .2 * np.sin(6.2832 * t / 4)); return loopify(norm(h * .45 + lp(noise(d), 260) * .9 + bp(noise(d), 1200, 2200) * .05, .5), 1.5)
def container_clang(): return norm(reverb(at(1.4, (0, modes(1.2, [112, 247, 391, 655, 1040, 1610], [.5, .4, .3, .2, .12, .08])), (.0, lp(noise(.05), 2000) * env(.05)), (.42, modes(.7, [130, 281, 470, 800], [.25, .2, .14, .09]) * .4)), 1.8, .5, 1700), .8)
def forklift_engine(): d = 3.3; t = T(d); e = np.minimum(1, np.minimum(t / .5, (d - t) / .5)); return norm(lp(sweep(d, 52, 58) + sweep(d, 104, 117) * .5 + noise(d) * .15, 700) * e * (1 + .3 * np.sin(6.2832 * 26 * t)), .6)
def forklift_beep(): b = np.sin(6.2832 * 1240 * T(.28)) * np.minimum(1, np.minimum(T(.28) / .01, (.28 - T(.28)) / .01)); return norm(at(2.2, *[(k * .55, b) for k in range(4)]), .5)
def forklift_horn(): d = .6; return norm(lp(sweep(d, 392, 392, 'sq') + sweep(d, 494, 494, 'sq') * .8, 2400) * np.minimum(1, np.minimum(T(d) / .02, (d - T(d)) / .05)), .7)
def rat_squeak(): return norm(at(.5, *[(s, np.sin(6.2832 * np.cumsum(f + 900 * np.sin(np.linspace(0, 3.14, int(SR * .07)))) / SR) * np.sin(np.linspace(0, 3.14, int(SR * .07)))) for s, f in ((0, 3400), (.11, 3900), (.27, 3200))]), .5)


# ---- creature ---------------------------------------------------------------
def voice(d, f0, f1, form, rough=.4, breath=.2):
    s = sweep(d, f0, f1) * (1 + rough * noise(d) * .5) + noise(d) * breath
    return sum(bp(s, f * .82, f * 1.2) * a for f, a in form)
def dog_bark(): w = lambda k: voice(.17, 330 * k, 170 * k, ((640, 1), (1150, .8), (2500, .3)), .9, .5) * np.sin(np.linspace(0, 3.14, int(SR * .17))) ** .6; return norm(reverb(at(.95, (0, w(1.0)), (.27, w(.94)), (.62, w(1.03))), .4, .16), .9)
def dog_growl(): d = .9; return norm(voice(d, 78, 92, ((330, 1), (720, .8), (1500, .3)), .9, .5) * (1 + .7 * np.sin(6.2832 * 27 * T(d))) * np.sin(np.linspace(.2, 3.14, int(SR * d))), .8)
def dog_bite(): return norm(at(.4, (0, voice(.2, 150, 90, ((420, 1), (1100, .7)), .9, .6) * env(.2, .01, 3)), (.05, hp(noise(.03), 1800) * env(.03, .001, 5) * 1.4), (.16, lp(noise(.05), 1200) * env(.05) * 1.2)), .9)
def dog_yelp(): d = .34; return norm(voice(d, 900, 480, ((1000, 1), (1900, .7)), .2, .15) * np.sin(np.linspace(.1, 3.14, int(SR * d))), .8)
def drone_alert(): return norm(at(.6, (0, sweep(.12, 700, 1500, 'sq') * .5), (.15, sweep(.12, 700, 1500, 'sq') * .5), (.3, sweep(.22, 1900, 1500, 'sq') * .5)), .5)
def drone_shot(): d = .22; return norm(lp(sweep(d, 1900, 260, 'saw', .5), 3800) * env(d, .002, 5) + noise(d) * env(d, .001, 14) * .5, .8)
def officer_call(): return norm(at(1.0, *[(k * .16, np.sin(6.2832 * f * T(.13)) * .6 + np.sin(6.2832 * f * 2 * T(.13)) * .2) for k, f in enumerate((660, 880, 660, 990))]), .5)
def officer_shot(): d = .28; return norm(bp(noise(d), 200, 3600) * env(d, .001, 9) * 1.3 + np.sin(6.2832 * np.cumsum(np.linspace(240, 60, int(SR * d))) / SR) * env(d, .001, 7), .9)
def officer_down(): d = .8; return norm(voice(d, 190, 95, ((520, 1), (980, .8), (2300, .3)), .4, .3) * np.sin(np.linspace(.2, 3.14, int(SR * d))) ** .8, .85)
def goldfire_laugh(): h = lambda f: voice(.17, f, f * .86, ((620, 1), (1080, .9), (2500, .35)), .25, .3) * np.sin(np.linspace(0, 3.14, int(SR * .17))); return norm(reverb(at(1.9, *[(k * .23, h(150 - k * 7) * (1 - k * .1)) for k in range(6)]), .7, .25), .85)
def serum_drink(): g = lambda f: np.sin(6.2832 * np.cumsum(f + 170 * np.sin(np.linspace(0, 3.14, int(SR * .1)))) / SR) * np.sin(np.linspace(0, 3.14, int(SR * .1))); return norm(at(2.0, (0, modes(.5, [2900, 4300, 6100], [.14, .1, .06]) * .35), (.45, g(260)), (.72, g(240)), (1.0, g(230)), (1.35, modes(.5, [2700, 5200, 7100], [.05, .04, .03]) * .9), (1.36, hp(noise(.2), 3000) * env(.2) * .7)), .8)
def beast_roar(): d = 1.9; t = T(d); return norm(reverb(np.tanh(2.6 * voice(d, 92, 54, ((300, 1.2), (640, 1), (1250, .6), (2700, .3)), 1.2, .8) * (1 + .5 * np.sin(6.2832 * 19 * t)) * np.sin(np.linspace(.15, 3.14, int(SR * d))) ** .7), 1.0, .28), .95)
def beast_step(): return norm(at(.6, (0, np.sin(6.2832 * np.cumsum(np.linspace(85, 34, int(SR * .3))) / SR) * env(.3, .004, 5)), (.0, lp(noise(.12), 500) * env(.12) * .9), (.05, bp(noise(.3), 800, 2400) * env(.3) * .1)), .9)
def beast_claw(): d = .32; return norm(at(.5, (0, bp(noise(d), 700, 5200) * np.sin(np.linspace(0, 3.14, int(SR * d))) ** 2), (.17, lp(noise(.1), 900) * env(.1) * 1.4)), .85)
def acid_throw(): d = .7; b = sum(at(d, (rng.random() * .5, np.sin(6.2832 * np.cumsum(np.linspace(f, f * 2.2, int(SR * .05))) / SR) * env(.05, .004, 3)))[:int(SR * d)] for f in rng.uniform(200, 900, 16)); return norm(bp(noise(d), 300, 1600) * np.exp(-((T(d) - .16) / .12) ** 2) * 1.2 + b * .4, .85)


# ---- cargo e scafo ----------------------------------------------------------
def cargo_hum():
    d = 12.; t = T(d); h = sum(np.sin(6.2832 * f * t + p) * a for f, a, p in ((41, .6, 0), (82, .4, 1), (123, .2, 2), (61.5, .25, .4), (246, .05, 0))); return loopify(norm(h * (.85 + .15 * np.sin(6.2832 * t / 6)) + lp(noise(d), 300) * 1.1 + bp(noise(d), 2600, 3400) * .035, .5), 1.5)
def hull_creak(): d = 2.4; t = T(d); f = 118 + 34 * np.sin(6.2832 * t / 3.1) + 9 * lp(noise(d), 6) * 8; return norm(reverb(bp((2 * ((np.cumsum(f) / SR) % 1) - 1) * (.4 + .6 * np.abs(lp(noise(d), 14) * 12)), 170, 1500) * np.sin(np.linspace(0, 3.14, len(t))) ** 1.5, 1.6, .5, 1200), .75)
def console_ok(): return norm(at(1.0, *[(k * .12, np.sin(6.2832 * f * T(.3)) * env(.3, .004, 5)) for k, f in enumerate((523, 659, 784, 1047))]), .6)
def space_breath():
    d = 8.8; t = T(d); y = np.zeros(len(t))
    for s in (0.3, 4.4):
        for o, du, lo, hi, g in ((0, 1.5, 700, 2300, 1.0), (1.95, 1.75, 320, 1300, .8)):
            n = int(SR * du); i = int((s + o) * SR); y[i:i + n] += bp(noise(du), lo, hi)[:n] * np.sin(np.linspace(0, 3.14, n)) ** 1.6 * g
        y += at(d, (s + 1.72, modes(.06, [900, 1700], [.012, .008]) * .5))[:len(t)]
    return loopify(norm(y + np.sin(6.2832 * 58 * t) * .03, .6), .25)
def radio_chatter():
    d = 2.6; t = T(d); syl = np.clip(lp(np.repeat(rng.random(int(d * 7) + 1), int(SR / 7) + 1)[:len(t)] - .35, 22), 0, 1); y = bp(voice(d, 130, 118, ((520, 1), (1250, 1), (2300, .6)), .3, .3) * syl, 480, 2600); return norm(at(3.1, (0, hp(noise(.08), 1500) * .25), (.1, np.tanh(4 * norm(y))), (2.75, np.sin(6.2832 * 2100 * T(.12)) * .4), (2.7, hp(noise(.12), 1500) * .2)) + rng.normal(0, .012, int(SR * 3.1) + 1), .55)
def o2_alarm(): return norm(at(1.0, *[(k * .3, lp(sweep(.16, 940, 940, 'sq'), 2600)) for k in range(3)]), .5)
def o2_refill(): d = .9; return norm(at(1.1, (0, modes(.1, [1300, 2700], [.03, .02])), (.06, hp(noise(d), 1500) * np.exp(-3.4 * T(d)) * .8), (.98, modes(.08, [900, 1900], [.02, .012]))), .7)
def repeater_off(): return norm(at(1.7, (0, modes(.12, [300, 760], [.03, .02]) * 1.4), (.08, lp(sweep(1.3, 620, 42, 'saw', .5), 1800) * np.linspace(1, 0, int(SR * 1.3)) * .7), (1.4, modes(.2, [140, 330], [.05, .03]))), .8)
def hatch_open(): return norm(lp(at(2.4, (0, modes(.4, [88, 190, 420], [.14, .1, .06]) * 1.2), (.35, bp(noise(1.3), 900, 5000) * np.sin(np.linspace(0, 3.14, int(SR * 1.3))) * .5), (.4, lp(sweep(1.4, 60, 96), 500) * .5), (1.85, modes(.5, [70, 152, 340], [.2, .14, .08]) * 1.4)), 3000), .85)
def meteor_hit(): return norm(lp(at(.6, (0, modes(.5, [120, 318, 702, 1290], [.12, .08, .05, .03])), (0, lp(noise(.08), 1800) * env(.08, .001, 6) * 1.6), (0, np.sin(6.2832 * np.cumsum(np.linspace(150, 40, int(SR * .15))) / SR) * env(.15, .001, 4))), 2200), .9)


# ---- villa ------------------------------------------------------------------
def sea_waves():
    d = 15.; t = T(d); n = noise(d); a = .45 + .55 * np.clip(np.sin(6.2832 * t / 6.7), 0, 1) ** 1.6; b = .4 + .6 * np.clip(np.sin(6.2832 * t / 9.1 + 2), 0, 1) ** 2; cr = np.sin(6.2832 * 4300 * t) * (np.sin(6.2832 * 31 * t) > .3) * (np.sin(6.2832 * t / 1.3) > .1); return loopify(norm(lp(n, 520) * a * 1.4 + bp(noise(d), 700, 3200) * b * a * .5, .55) + lp(cr * .02, 6000), 2.0)
def owl(): h = lambda d, f: np.sin(6.2832 * np.cumsum(f + 14 * np.sin(np.linspace(0, 3.14, int(SR * d)))) / SR) * np.sin(np.linspace(0, 3.14, int(SR * d))) ** .8; return norm(reverb(at(2.1, (0, h(.38, 372)), (.55, h(.14, 380)), (.75, h(.14, 380)), (1.0, h(.75, 366))), 1.5, .4, 1500), .55)
def gramophone():
    """valzer originale in la minore, suonato da un vecchio grammofono"""
    bpm = 148; b = 60 / bpm; N = lambda m: 440 * 2 ** ((m - 69) / 12)
    ch = [(45, 60, 64), (45, 60, 64), (50, 62, 65), (50, 62, 65), (52, 62, 68), (52, 62, 68), (45, 60, 64), (45, 60, 64), (53, 60, 65), (48, 60, 64), (50, 62, 65), (45, 60, 64), (52, 62, 68), (52, 59, 68), (45, 60, 64), (45, 60, 64)]
    mel = [(76, 2), (74, 1), (72, 2), (71, 1), (69, 1), (72, 1), (77, 1), (77, 3), (76, 2), (74, 1), (71, 2), (68, 1), (69, 1), (71, 1), (72, 1), (69, 3), (81, 2), (79, 1), (77, 1), (76, 2), (79, 2), (76, 1), (72, 3), (77, 1), (76, 1), (74, 1), (72, 2), (76, 1), (74, 1), (71, 1), (68, 1), (71, 3), (69, 3), (69, 3)]
    d = 16 * 3 * b; y = np.zeros(int(SR * (d + 1.2)))
    def add(s, f, du, g, kind):
        t = T(du); 
        if kind == 'v': v = f * (1 + .006 * np.sin(6.2832 * 5.6 * t) * np.minimum(1, t / .2)); ph = 6.2832 * np.cumsum(v) / SR; x = sum(np.sin(ph * k) / k ** 1.25 for k in (1, 2, 3, 4, 5)) * np.minimum(1, t / .05) * np.minimum(1, (du - t) / .09)
        else: x = sum(np.sin(6.2832 * f * k * t) / k ** 1.6 for k in (1, 2, 3)) * np.exp(-t * (3.2 if kind == 'b' else 7)) * np.minimum(1, t / .004)
        i = int(s * SR); n = min(len(x), len(y) - i)
        if n > 0: y[i:i + n] += x[:n] * g
    for m, (r, c1, c2) in enumerate(ch):
        s = m * 3 * b; add(s, N(r), .9, .55, 'b')
        for q in (1, 2): add(s + q * b, N(c1), .35, .22, 'p'); add(s + q * b, N(c2), .35, .22, 'p')
    s = 0
    for m, l in mel: add(s, N(m), l * b * .97, .26, 'v'); add(s, N(m - 12), l * b * .97, .08, 'v'); s += l * b
    n0 = int(d * SR); y[:len(y) - n0] += y[n0:]; y = y[:n0]
    t = np.arange(n0) / SR; crack = np.where(rng.random(n0) < .0006, rng.normal(0, 1, n0), 0)
    return norm(np.tanh(1.6 * norm(np.concatenate([bp(np.tile(y, 2), 260, 3400)[n0:]]))) + bp(crack, 1200, 6000) * .5 + bp(rng.normal(0, 1, n0), 1500, 5000) * .012 * (1 + .5 * np.sin(6.2832 * round(1.3 * d) / d * t)), .6)
def villa_clock(): return norm(reverb(at(6.2, *[(k * 1.9, modes(1.8, [196, 392, 588, 931, 1310], [.9, .6, .4, .25, .15])) for k in range(3)]), 1.6, .35), .7)
def roof_wind(): d = 13.; t = T(d); n = noise(d); a = .5 + .35 * np.sin(6.2832 * t / 4.1) + .15 * np.sin(6.2832 * t / 1.7); return loopify(norm(lp(n, 600) * a * 1.3 + bp(n, 700, 1100, 3) * a ** 2 * .7, .5), 1.8)
def stairs(): return norm(reverb(at(1.5, *[(k * .24, step('echo', k % 4)[:int(SR * .3)] * (1 - k * .13)) for k in range(5)]), .9, .3), .7)


def rotary_spin(): d = .75; t = T(d); f = 60 + 330 * np.clip(t / .32, 0, 1) ** 1.4; ph = 6.2832 * np.cumsum(f) / SR; return norm((np.sin(ph) * .5 + np.sign(np.sin(ph * 2)) * .13 + hp(noise(d), 2500) * .1) * np.clip(t / .05, 0, 1) * np.clip((d - t) / .3, 0, 1), .7)
def rotary_shot(): d = .34; t = T(d); return norm(np.tanh((lp(noise(d), 3200) * np.exp(-t / .035) * 1.5 + hp(noise(d), 2200) * np.exp(-t / .006) + np.sin(6.2832 * 92 * t * (1 - .8 * t)) * np.exp(-t / .05) * 1.1) * 1.5), .85)
def elevator_go(): d = 1.6; t = T(d); return norm(at(d, (0, modes(.9, [880, 1320, 1760], [.8, .4, .2])), (.18, modes(.9, [1174, 1760], [.6, .3])))[:len(t)] * .7 + lp(noise(d), 260) * np.clip(t / .5, 0, 1) * np.clip((d - t) / .4, 0, 1) * .9 + np.sin(6.2832 * (54 + 14 * t) * t) * .25 * np.clip(t / .5, 0, 1) * np.clip((d - t) / .4, 0, 1), .75)


LOOPS = {'metro_wind', 'harbor_hum', 'cargo_hum', 'space_breath', 'sea_waves', 'gramophone', 'roof_wind'}
NAMES = ['metro_wind', 'metro_train_distant', 'door_rusty_open', 'door_rusty_close', 'door_wood_open', 'door_wood_close', 'harbor_hum', 'container_clang', 'forklift_engine', 'forklift_beep', 'forklift_horn', 'rat_squeak',
         'dog_bark', 'dog_growl', 'dog_bite', 'dog_yelp', 'drone_alert', 'drone_shot', 'officer_call', 'officer_shot', 'officer_down', 'goldfire_laugh', 'serum_drink', 'beast_roar', 'beast_step', 'beast_claw', 'acid_throw',
         'cargo_hum', 'hull_creak', 'console_ok', 'space_breath', 'radio_chatter', 'o2_alarm', 'o2_refill', 'repeater_off', 'hatch_open', 'meteor_hit', 'sea_waves', 'owl', 'gramophone', 'villa_clock', 'roof_wind', 'stairs', 'rotary_spin', 'rotary_shot', 'elevator_go']


def write(name, x):
    x = np.clip(x, -1, 1)
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f: tmp = f.name
    with wave.open(tmp, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32000).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-c:a', 'libvorbis', '-q:a', '3', os.path.join(OUT, name + '.ogg')], check=True); os.remove(tmp)


if __name__ == '__main__':
    want = sys.argv[1:]
    for n in NAMES:
        if want and n not in want: continue
        x = globals()[n](); assert np.isfinite(x).all(), n
        if n not in LOOPS: k = int(SR * .008); x[-k:] *= np.linspace(1, 0, k)
        write(n, x)
        if n in LOOPS: print(f'{n}: {len(x) / SR:.1f} s, salto alla giunzione {abs(x[0] - x[-1]):.4f}, passo tipico {np.abs(np.diff(x)).mean():.4f}, massimo {np.abs(np.diff(x)).max():.4f}')
    for kind, pre in (('echo', 'step_echo_'), ('metal', 'step_metal_'), ('mag', 'step_mag_')):
        for i in range(4):
            if not want or pre + str(i + 1) in want: write(pre + str(i + 1), step(kind, i))
    print('SUONI OK')
