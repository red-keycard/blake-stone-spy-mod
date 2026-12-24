"""Sintesi procedurale degli effetti sonori del mod (44.1 kHz)."""
import os
import subprocess
import sys

import numpy as np
from scipy import signal

SR = 44100
OUT = sys.argv[1]
rng = np.random.default_rng(1234)


def t_axis(sec):
    return np.arange(int(SR * sec)) / SR


def env_exp(sec, tau, attack=0.001):
    t = t_axis(sec)
    e = np.exp(-t / tau)
    a = int(SR * attack)
    if a > 0:
        e[:a] *= np.linspace(0, 1, a)
    return e


def noise(sec):
    return rng.standard_normal(int(SR * sec))


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def lp(x, f, order=2):
    sos = signal.butter(order, f, btype="low", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def hp(x, f, order=2):
    sos = signal.butter(order, f, btype="high", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def pad(x, sec):
    n = int(SR * sec)
    if len(x) >= n:
        return x[:n]
    return np.concatenate([x, np.zeros(n - len(x))])


def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[: len(p)] += p
    return out


def reverb_ir(sec, tau, bright=6000, seed=0):
    r = np.random.default_rng(seed)
    t = t_axis(sec)
    ir = r.standard_normal(len(t)) * np.exp(-t / tau)
    ir = lp(ir, bright)
    ir[:int(SR * 0.008)] = 0
    return ir / np.sqrt(np.sum(ir ** 2))


def reverb(x, sec=1.2, tau=0.35, wet=0.3, bright=6000, seed=0):
    ir = reverb_ir(sec, tau, bright, seed)
    w = signal.fftconvolve(x, ir)
    d = np.concatenate([x, np.zeros(len(w) - len(x))])
    return d * (1 - wet) + w * wet


def to_stereo(x, width=0.0, seed=0):
    if width <= 0:
        return np.stack([x, x], axis=1)
    d = int(SR * 0.0007)
    r = np.concatenate([np.zeros(d), x])[: len(x)]
    return np.stack([x * (1 - width * 0.3) + r * width * 0.3, x], axis=1)


def save(name, x, peak=0.9, stereo_width=0.0):
    if x.ndim == 1:
        x = to_stereo(x, stereo_width)
    m = np.max(np.abs(x))
    if m > 0:
        x = x / m * peak
    # taglia la coda silenziosa del riverbero
    level = np.max(np.abs(x), axis=1)
    above = np.nonzero(level > 0.001)[0]
    if len(above):
        x = x[: above[-1] + 1].copy()
    # micro fade-out per evitare click
    f = min(len(x), int(SR * 0.01))
    x[-f:] *= np.linspace(1, 0, f)[:, None]
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    tmp = os.path.join(OUT, name + ".tmp.raw")
    pcm.tofile(tmp)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2",
         "-i", tmp, "-c:a", "libvorbis", "-q:a", "5", os.path.join(OUT, name + ".ogg")],
        check=True)
    os.remove(tmp)


# ---------------------------------------------------------------------------
# Armi
# ---------------------------------------------------------------------------

def mech_click(freq=3500, sec=0.03, tau=0.004):
    t = t_axis(sec)
    x = bp(noise(sec), freq * 0.6, min(freq * 1.6, 18000)) * np.exp(-t / tau)
    x += np.sin(2 * np.pi * freq * 1.3 * t) * np.exp(-t / (tau * 0.7)) * 0.4
    return x


def suppressed_shot(weight=1.0, seed=0):
    t = t_axis(0.5)
    body = lp(noise(0.5), 1400 + 600 * (1 - weight)) * np.exp(-t / (0.018 * weight))
    thump = np.sin(2 * np.pi * (110 / weight) * t * (1 - t * 2)) * np.exp(-t / 0.03) * 0.7
    hiss = bp(noise(0.5), 2500, 9000) * np.exp(-t / 0.012) * 0.35
    slide = pad(np.zeros(int(SR * 0.045)), 0.045)
    slide = np.concatenate([slide, mech_click(4200, 0.03), np.zeros(int(SR * 0.012)), mech_click(3000, 0.04) * 0.8])
    x = mix(body, thump, hiss, slide * 0.45)
    return reverb(x, 0.6, 0.12, 0.18, 5000, seed)


def rifle_shot(heavy=False, seed=0):
    sec = 1.4 if heavy else 1.1
    t = t_axis(sec)
    crack = hp(noise(sec), 1800) * np.exp(-t / 0.004) * 1.2
    blast = lp(noise(sec), 3500 if not heavy else 2200) * np.exp(-t / (0.05 if not heavy else 0.08))
    f0 = 95 if not heavy else 62
    boom = np.sin(2 * np.pi * f0 * t * (1 - 0.6 * t)) * np.exp(-t / (0.09 if not heavy else 0.15)) * (1.2 if heavy else 0.9)
    mech = np.concatenate([np.zeros(int(SR * 0.06)), mech_click(3800, 0.03) * 0.25])
    x = mix(crack, blast, boom, mech)
    x = np.tanh(x * 1.3)
    return reverb(x, 1.2, 0.12 if not heavy else 0.18, 0.16, 6000, seed)


# ---------------------------------------------------------------------------
# Ambiente
# ---------------------------------------------------------------------------

def footstep(variant):
    r = np.random.default_rng(100 + variant)
    sec = 0.32
    t = t_axis(sec)
    def hit(delay, gain, bright):
        n = r.standard_normal(len(t))
        x = bp(n, 120, bright) * np.exp(-t / (0.012 + r.random() * 0.006))
        # risonanza metallica del pavimento della stazione
        f = 380 + r.random() * 160
        x += np.sin(2 * np.pi * f * t) * np.exp(-t / 0.035) * 0.25
        x += np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.02) * 0.1
        d = int(SR * delay)
        return np.concatenate([np.zeros(d), x * gain])[: len(t)]
    heel = hit(0.0, 1.0, 2800 + r.random() * 800)
    toe = hit(0.045 + r.random() * 0.02, 0.55, 4200)
    scuff = bp(r.standard_normal(len(t)), 2000, 7000) * np.exp(-((t - 0.07) ** 2) / 0.0006) * 0.08
    x = heel + toe + scuff
    return reverb(x, 0.5, 0.08, 0.2, 5000, variant)


def casing(variant):
    r = np.random.default_rng(200 + variant)
    sec = 0.6
    t = t_axis(sec)
    out = np.zeros(len(t))
    partials = np.array([3150, 5230, 7480, 9900]) * (0.92 + r.random() * 0.16)
    bounce_t = 0.0
    gain = 1.0
    for b in range(3 + variant % 2):
        d = int(SR * bounce_t)
        seg = np.zeros(len(t) - d)
        tt = t_axis(len(seg) / SR)
        for i, p in enumerate(partials):
            seg += np.sin(2 * np.pi * p * tt + r.random() * 6) * np.exp(-tt / (0.06 / (1 + i * 0.5))) / (1 + i)
        seg += hp(r.standard_normal(len(seg)), 4000) * np.exp(-tt / 0.002) * 0.4
        out[d:] += seg * gain
        bounce_t += 0.07 + r.random() * 0.05 - b * 0.012
        gain *= 0.45 + r.random() * 0.1
    return reverb(out, 0.5, 0.1, 0.15, 9000, variant)


def door(opening=True, seed=0):
    sec = 1.1
    t = t_axis(sec)
    hiss_env = np.clip(np.sin(np.pi * np.clip(t / 0.65, 0, 1)), 0, 1) ** 1.5
    sweep = bp(noise(sec), 900, 5200) * hiss_env * 0.5
    servo_f = (180 if opening else 220) + (60 if opening else -60) * np.clip(t / 0.6, 0, 1)
    servo = np.sin(2 * np.pi * np.cumsum(servo_f) / SR) * hiss_env * 0.25
    servo += np.sin(2 * np.pi * np.cumsum(servo_f * 2.01) / SR) * hiss_env * 0.1
    clunk_t = 0.62
    d = int(SR * clunk_t)
    tt = t_axis(sec - clunk_t)
    clunk = lp(noise(sec - clunk_t), 900) * np.exp(-tt / 0.03) * 1.2
    clunk += np.sin(2 * np.pi * 70 * tt) * np.exp(-tt / 0.06)
    x = sweep + servo
    x[d:] += clunk
    return reverb(x, 0.9, 0.18, 0.25, 6000, seed)


# ---------------------------------------------------------------------------
# Interfaccia e raccolta oggetti
# ---------------------------------------------------------------------------

def ui_tone(freqs, durs, gain=1.0):
    parts = []
    for f, d in zip(freqs, durs):
        t = t_axis(d)
        tone = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 2 * t)) * np.exp(-t / (d * 0.45))
        tone[: int(SR * 0.002)] *= np.linspace(0, 1, int(SR * 0.002))
        parts.append(tone)
    x = np.concatenate(parts) * gain
    return reverb(x, 0.4, 0.07, 0.2, 9000, 5)


def ui_tick():
    t = t_axis(0.06)
    x = np.sin(2 * np.pi * 1800 * t) * np.exp(-t / 0.008)
    x += bp(noise(0.06), 3000, 8000) * np.exp(-t / 0.003) * 0.3
    return x


def mag_click():
    a = mech_click(2600, 0.05, 0.006)
    b = mech_click(3400, 0.05, 0.005)
    slide = bp(noise(0.12), 1500, 6000) * np.hanning(int(SR * 0.12)) * 0.15
    x = np.concatenate([slide, a, np.zeros(int(SR * 0.05)), b * 1.2])
    return reverb(x, 0.4, 0.08, 0.15, 6000, 7)


def weapon_rack():
    slide = bp(noise(0.16), 900, 5000) * np.hanning(int(SR * 0.16)) * 0.5
    back = mech_click(2200, 0.06, 0.008)
    fwd = mech_click(3000, 0.07, 0.01) * 1.3
    x = np.concatenate([back, slide, fwd, np.zeros(int(SR * 0.05))])
    return reverb(x, 0.5, 0.1, 0.2, 6000, 8)


def knife_swing():
    sec = 0.3
    t = t_axis(sec)
    env = np.sin(np.pi * np.clip(t / 0.22, 0, 1)) ** 2
    sweep = np.zeros(len(t))
    n = noise(sec)
    # fruscio che sale e scende di tono
    for lo, hi, g in ((800, 2500, 0.6), (2500, 6000, 0.4)):
        sweep += bp(n, lo, hi) * g
    return sweep * env


def knife_hit():
    sec = 0.25
    t = t_axis(sec)
    thud = lp(noise(sec), 500) * np.exp(-t / 0.03) * 1.2
    body = np.sin(2 * np.pi * 120 * t) * np.exp(-t / 0.04)
    cloth = bp(noise(sec), 1500, 4000) * np.exp(-t / 0.015) * 0.4
    return thud + body + cloth


def crossbow_fire():
    sec = 0.6
    t = t_axis(sec)
    # corda che scatta: tono basso che vibra e si smorza
    twang = np.sin(2 * np.pi * (180 + 60 * np.exp(-t / 0.02)) * t) * np.exp(-t / 0.12)
    twang += 0.4 * np.sin(2 * np.pi * 362 * t) * np.exp(-t / 0.08)
    snap = mech_click(2800, 0.04, 0.004) * 0.8
    whoosh = bp(noise(sec), 1500, 5000) * np.exp(-((t - 0.05) ** 2) / 0.002) * 0.3
    return mix(twang, snap, whoosh)


def crossbow_reload():
    sec = 0.9
    creak = np.zeros(int(SR * sec))
    t = t_axis(sec)
    # leva che tende la corda: cigolii + scatto finale
    for k in range(5):
        d = int(SR * (0.05 + k * 0.1))
        c = bp(noise(0.06), 600 + k * 80, 2200) * np.hanning(int(SR * 0.06))
        creak[d:d + len(c)] += c * 0.5
    lock = mech_click(3200, 0.05, 0.006)
    d = int(SR * 0.62)
    creak[d:d + len(lock)] += lock * 1.2
    return reverb(creak, 0.4, 0.08, 0.15, 6000, 9)


def crossbow_dry():
    return mech_click(2400, 0.06, 0.008)


def weapon_draw():
    cloth = bp(noise(0.25), 400, 3000) * np.hanning(int(SR * 0.25)) * 0.5
    clink = mech_click(3600, 0.05, 0.006) * 0.4
    return np.concatenate([cloth, clink])


def grenade_throw():
    pin = mech_click(4200, 0.04, 0.004) * 0.6
    gap = np.zeros(int(SR * 0.06))
    whoosh = knife_swing() * 0.8
    return np.concatenate([pin, gap, whoosh])


def coins(n=6, seed=0):
    r = np.random.default_rng(300 + seed)
    out = np.zeros(int(SR * 0.9))
    t0 = 0.0
    for i in range(n):
        d = int(SR * t0)
        sec = 0.35
        t = t_axis(sec)
        f = 2600 + r.random() * 2400
        x = np.zeros(len(t))
        for k, ratio in enumerate((1.0, 2.76, 5.4)):
            x += np.sin(2 * np.pi * f * ratio * t + r.random() * 6) * np.exp(-t / (0.08 / (1 + k))) / (1 + k)
        x += hp(r.standard_normal(len(t)), 5000) * np.exp(-t / 0.002) * 0.4
        out[d:d + len(t)] += x[: len(out) - d] * (0.6 + r.random() * 0.4)
        t0 += 0.03 + r.random() * 0.06
    return reverb(out, 0.4, 0.06, 0.15, 9000, seed)


def cash_register():
    ding = np.zeros(int(SR * 1.0))
    t = t_axis(1.0)
    for f, g in ((1568, 1.0), (2093, 0.6), (3136, 0.3)):
        ding += np.sin(2 * np.pi * f * t) * np.exp(-t / 0.35) * g
    drawer = np.concatenate([mech_click(1800, 0.05, 0.01), bp(noise(0.12), 300, 2500) * np.hanning(int(SR * 0.12)) * 0.6])
    return mix(drawer * 0.8, np.concatenate([np.zeros(int(SR * 0.08)), ding * 0.5]), np.concatenate([np.zeros(int(SR * 0.1)), coins(5, 9)]))


def bills():
    out = np.zeros(int(SR * 0.5))
    for i in range(5):
        d = int(SR * i * 0.07)
        x = bp(noise(0.06), 1500, 7000) * np.hanning(int(SR * 0.06))
        out[d:d + len(x)] += x * (0.7 + 0.1 * i)
    return mix(out, coins(3, 4) * 0.5)


def gold_bar():
    sec = 0.8
    t = t_axis(sec)
    thud = lp(noise(sec), 700) * np.exp(-t / 0.04)
    clang = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d in ((880, 0.3), (1320, 0.22), (2210, 0.12))) * 0.4
    return reverb(mix(thud, clang, coins(3, 7) * 0.4), 0.6, 0.12, 0.2, 7000, 3)


def door_locked():
    # maniglia che non cede + anta che sbatte contro la serratura
    rattle = np.zeros(int(SR * 0.6))
    for i, d in enumerate((0.0, 0.09, 0.17)):
        k = mech_click(1400 + i * 200, 0.06, 0.01)
        rattle[int(SR * d):int(SR * d) + len(k)] += k * (1.0 - i * 0.2)
    sec = 0.5
    t = t_axis(sec)
    bang = lp(noise(sec), 600) * np.exp(-t / 0.05) * 1.3 + np.sin(2 * np.pi * 85 * t) * np.exp(-t / 0.09)
    out = np.concatenate([rattle[: int(SR * 0.25)], bang])
    return reverb(out, 0.7, 0.15, 0.25, 5000, 4)


def flashlight(on=True):
    k = mech_click(3000 if on else 2400, 0.04, 0.004)
    hum = np.sin(2 * np.pi * 120 * t_axis(0.15)) * np.exp(-t_axis(0.15) / 0.05) * (0.15 if on else 0.0)
    return np.concatenate([k, hum])


def siren():
    sec = 2.4
    t = t_axis(sec)
    f = 620 + 180 * np.sin(2 * np.pi * 0.83 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.clip(np.minimum(t / 0.3, (sec - t) / 0.5), 0, 1)
    return reverb(lp(x, 2500), 1.5, 0.5, 0.45, 3000, 6)


def main():
    os.makedirs(OUT, exist_ok=True)
    # Armi: silenziate (stealth) e da fuoco
    save("023", suppressed_shot(0.8, 1), 0.42)   # Auto-Charge Pistol
    save("024", suppressed_shot(1.15, 2), 0.5)   # Slow Fire Protector
    save("026", rifle_shot(False, 3), 0.85)      # Rapid Assault Weapon
    save("011", rifle_shot(True, 4), 0.9)        # Dual Neutron Disruptor
    # Porte
    save("018", door(True, 1), 0.6)
    save("019", door(False, 2), 0.6)
    save("081", door(True, 3), 0.65)
    save("082", door(False, 4), 0.65)
    # Menu
    save("004", ui_tick(), 0.35)
    save("005", ui_tick(), 0.35)
    save("032", ui_tone([880, 1320], [0.06, 0.12]), 0.45)
    save("039", ui_tone([990, 660], [0.06, 0.12]), 0.45)
    # Raccolta munizioni e armi
    save("031", mag_click(), 0.6)
    for idx in ("002", "030", "038", "060"):
        save(idx, weapon_rack(), 0.65)
    # Passi e bossoli
    for i in range(6):
        save(f"footstep_{i + 1}", footstep(i), 0.7)
    for i in range(4):
        save(f"casing_{i + 1}", casing(i), 0.6)
    # armi stealth
    save("knife_swing", knife_swing(), 0.5)
    save("knife_hit", knife_hit(), 0.6)
    save("crossbow_fire", crossbow_fire(), 0.6)
    save("crossbow_reload", crossbow_reload(), 0.5)
    save("crossbow_dry", crossbow_dry(), 0.4)
    save("weapon_draw", weapon_draw(), 0.45)
    save("grenade_throw", grenade_throw(), 0.5)
    # soldi: sacco di soldi, bottino, lingotti d'oro, bonus
    save("035", bills(), 0.6)
    save("036", cash_register(), 0.6)
    save("037", gold_bar(), 0.65)
    save("045", coins(9, 2), 0.55)
    save("door_locked", door_locked(), 0.7)
    save("flashlight_on", flashlight(True), 0.5)
    save("flashlight_off", flashlight(False), 0.45)
    save("siren", siren(), 0.5)


if __name__ == "__main__":
    main()
