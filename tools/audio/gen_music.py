"""Musica ambient di suspense, generata proceduralmente (loop senza stacchi)."""
import os
import subprocess
import sys

import numpy as np
from scipy import signal

SR = 44100
OUT = sys.argv[1]


def note(n):
    """Frequenza di una nota MIDI."""
    return 440.0 * 2 ** ((n - 69) / 12)


def lp(x, f, order=2):
    return signal.sosfilt(signal.butter(order, f, btype="low", fs=SR, output="sos"), x)


def bp(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def smooth_noise(rng, n, points):
    """Curva casuale lenta tra 0 e 1."""
    k = rng.random(points + 1)
    xs = np.linspace(0, n, points + 1)
    return np.interp(np.arange(n), xs, k)


def reverb(stereo, seconds=5.0, tau=1.6, wet=0.45, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(int(SR * seconds)) / SR
    out = np.zeros((stereo.shape[0] + len(t) - 1, 2))
    for c in range(2):
        ir = rng.standard_normal(len(t)) * np.exp(-t / tau)
        ir = lp(ir, 4500)
        ir[: int(SR * 0.02)] = 0
        ir /= np.sqrt(np.sum(ir ** 2))
        out[:, c] = signal.fftconvolve(stereo[:, c], ir)[: out.shape[0]]
    dry = np.zeros_like(out)
    dry[: stereo.shape[0]] = stereo
    return dry * (1 - wet) + out * wet * 2.5


def drone(rng, n, root, detune=0.15):
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for ch in range(2):
        x = np.zeros(n)
        for f, g in ((root, 1.0), (root * 1.5, 0.45), (root * 2, 0.35)):
            fd = f * (1 + (rng.random() - 0.5) * detune / 100)
            # forma "sega" morbida con poche armoniche, ognuna con un'evoluzione lenta
            for h in range(1, 9):
                mod = 0.35 + 0.65 * smooth_noise(rng, n, 12)
                x += g * np.sin(2 * np.pi * fd * h * t + rng.random() * 6) / h * mod * (0.9 ** h)
        out[:, ch] = x
    return out


def pad_chords(rng, n, chords, bar_sec):
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    bar = int(SR * bar_sec)
    for i, chord in enumerate(chords):
        start = i * bar
        if start >= n:
            break
        length = min(bar * 2, n - start)
        tt = np.arange(length) / SR
        env = np.sin(np.pi * np.clip(tt / (length / SR), 0, 1)) ** 2
        for m in chord:
            f = note(m)
            for ch, det in ((0, -0.08), (1, 0.08)):
                ff = f * 2 ** (det / 12)
                tone = np.sin(2 * np.pi * ff * tt) + 0.3 * np.sin(2 * np.pi * ff * 2 * tt + 1)
                trem = 0.85 + 0.15 * np.sin(2 * np.pi * (0.2 + rng.random() * 0.3) * tt)
                out[start:start + length, ch] += tone * env * trem * 0.12
    return out


def heartbeat(n, bpm, sections):
    out = np.zeros((n, 2))
    period = int(SR * 60 / bpm)
    t = np.arange(int(SR * 0.35)) / SR
    beat = np.sin(2 * np.pi * 52 * t * (1 - t)) * np.exp(-t / 0.07)
    beat2 = np.sin(2 * np.pi * 45 * t * (1 - t)) * np.exp(-t / 0.09) * 0.7
    for (a, b) in sections:
        pos = int(SR * a)
        end = int(SR * b)
        while pos + len(t) + int(SR * 0.28) < min(end, n):
            fade = min(1.0, (pos - SR * a) / (SR * 6), (end - pos) / (SR * 6))
            for ch in range(2):
                out[pos:pos + len(t), ch] += beat * fade * 0.5
                p2 = pos + int(SR * 0.26)
                out[p2:p2 + len(t), ch] += beat2 * fade * 0.5
            pos += period
    return out


def metal_hits(rng, n, count):
    out = np.zeros((n, 2))
    for _ in range(count):
        pos = int(rng.random() * (n - SR * 4))
        sec = 3.5
        t = np.arange(int(SR * sec)) / SR
        base = 90 + rng.random() * 220
        x = np.zeros(len(t))
        for r in (1.0, 2.31, 3.87, 5.12, 6.95):
            x += np.sin(2 * np.pi * base * r * t + rng.random() * 6) * np.exp(-t / (1.2 / r)) / r
        x += lp(rng.standard_normal(len(t)), 1200) * np.exp(-t / 0.02) * 0.5
        pan = rng.random()
        g = 0.08 + rng.random() * 0.07
        out[pos:pos + len(t), 0] += x * g * (1 - pan)
        out[pos:pos + len(t), 1] += x * g * pan
    return out


def tension_strings(rng, n, notes, sections):
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for (a, b) in sections:
        env = np.clip((t - a) / 10, 0, 1) * np.clip((b - t) / 6, 0, 1)
        env = env ** 2
        for m in notes:
            for ch in range(2):
                f = note(m) * (1 + (rng.random() - 0.5) * 0.004)
                vib = 1 + 0.003 * np.sin(2 * np.pi * 5.2 * t + rng.random() * 6)
                phase = 2 * np.pi * np.cumsum(f * vib) / SR
                x = np.sin(phase) + 0.4 * np.sin(2 * phase) + 0.2 * np.sin(3 * phase)
                trem = 0.7 + 0.3 * np.sin(2 * np.pi * 6.5 * t + rng.random() * 6)
                out[:, ch] += x * env * trem * 0.035
    return out


def wind(rng, n):
    out = np.zeros((n, 2))
    for ch in range(2):
        w = bp(rng.standard_normal(n), 250, 1400)
        out[:, ch] = w * (0.2 + 0.8 * smooth_noise(rng, n, 20)) * 0.06
    return out


def make_track(seed, root_midi, minutes, bpm):
    rng = np.random.default_rng(seed)
    sec = minutes * 60
    n = int(SR * sec)
    root = note(root_midi)

    mixbus = drone(rng, n, root) * 0.16
    mixbus += wind(rng, n)

    r = root_midi + 24
    # progressione minore con seconde minori (dissonanze da suspense)
    chords = [
        [r, r + 3, r + 7],
        [r - 1, r + 3, r + 6],
        [r, r + 3, r + 8],
        [r - 2, r + 1, r + 5],
    ]
    bar_sec = 8 + rng.random() * 4
    chords = chords * int(sec / bar_sec / len(chords) + 2)
    mixbus += pad_chords(rng, n, chords, bar_sec)

    mixbus += heartbeat(n, bpm, [(sec * 0.25, sec * 0.45), (sec * 0.7, sec * 0.88)])
    mixbus += metal_hits(rng, n, int(minutes * 6))
    mixbus += tension_strings(rng, n, [r + 12, r + 13, r + 19], [(sec * 0.35, sec * 0.55), (sec * 0.75, sec * 0.92)])

    wet = reverb(mixbus, 6.0, 1.8, 0.4, seed)
    # loop senza stacchi: la coda del riverbero torna sull'inizio
    tail = wet[n:]
    wet = wet[:n].copy()
    wet[: len(tail)] += tail
    fade = int(SR * 4)
    ramp = np.linspace(0, 1, fade)[:, None]
    wet[:fade] = wet[:fade] * ramp + wet[n - fade:] * (1 - ramp)
    wet = wet[: n - fade]

    wet = lp(wet.T, 9000).T
    wet /= np.max(np.abs(wet))
    return wet * 0.8


def save(name, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    tmp = os.path.join(OUT, name + ".raw")
    pcm.tofile(tmp)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2",
         "-i", tmp, "-c:a", "libvorbis", "-q:a", "3", os.path.join(OUT, name + ".ogg")],
        check=True)
    os.remove(tmp)


def main():
    os.makedirs(OUT, exist_ok=True)
    save("track_1", make_track(11, 38, 2.5, 52))   # Re
    save("track_2", make_track(22, 33, 2.5, 46))   # La
    save("track_3", make_track(33, 36, 2.5, 58))   # Do


if __name__ == "__main__":
    main()
