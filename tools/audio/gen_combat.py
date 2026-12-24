"""Tracce di combattimento (stesse tonalita' delle musiche d'esplorazione)."""
import sys, os, subprocess
import numpy as np
from scipy import signal
SR = 44100
OUT = sys.argv[1]

def t_axis(s): return np.arange(int(SR * s)) / SR
def lp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return signal.sosfilt(signal.butter(o, f, 'high', fs=SR, output='sos'), x)
def bp(x, lo, hi, o=2): return signal.sosfilt(signal.butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def hz(m): return 440.0 * 2 ** ((m - 69) / 12)

def track(seed, root, bpm=124, bars=16):
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    n = int(SR * beat * 4 * bars)
    L = np.zeros(n); R = np.zeros(n)
    def add(x, st, pan=0.0, g=1.0):
        st = int(st)
        if st >= n: return
        x = x[:n - st] * g
        L[st:st + len(x)] += x * (1 - max(0, pan)); R[st:st + len(x)] += x * (1 + min(0, pan))
    # progressione minore: i - VI - VII - i  /  i - iv - V - i
    prog = [0, -4, -2, 0, 0, 5, 7, 0]
    for b in range(bars):
        r = root + prog[b % 8]
        # basso in ottavi, accento sui tempi
        for k in range(8):
            tt = t_axis(beat / 2 * 0.95)
            note = hz(r + (12 if k in (3, 7) else 0))
            x = signal.sawtooth(2 * np.pi * note * tt) * np.exp(-tt / 0.18)
            x = lp(x, 900)
            add(x, (b * 4 + k / 2) * beat * SR, 0.0, 0.42 if k % 2 == 0 else 0.3)
        # archi staccato (quinte) in sedicesimi sul 2 e sul 4
        for k in (1, 3):
            for s in range(4):
                tt = t_axis(beat / 4 * 0.8)
                x = sum(signal.sawtooth(2 * np.pi * hz(r + 24 + iv) * tt * (1 + 0.002 * j)) for j, iv in enumerate((0, 7, 12)))
                x = lp(x, 3200) * np.exp(-tt / 0.07) * 0.08
                add(x, (b * 4 + k + s / 4) * beat * SR, -0.5 if s % 2 else 0.5)
        # pad tenuto
        tt = t_axis(beat * 4)
        pad = sum(np.sin(2 * np.pi * hz(r + 12 + iv) * tt + iv) for iv in (0, 3, 7)) * 0.05
        pad *= np.minimum(1, tt / 0.3) * np.minimum(1, (beat * 4 - tt) / 0.3)
        add(pad, b * 4 * beat * SR, 0.0)
        # batteria: cassa, rullante, tom, charleston
        for k in range(4):
            st = (b * 4 + k) * beat * SR
            tt = t_axis(0.3)
            kick = np.sin(2 * np.pi * 55 * tt * (1 - tt * 1.2)) * np.exp(-tt / 0.1)
            add(kick, st, 0.0, 0.9)
            if k in (1, 3):
                sn = bp(rng.standard_normal(int(SR * 0.22)), 900, 7000) * np.exp(-t_axis(0.22) / 0.06)
                add(sn, st, 0.1, 0.45)
            if k == 3 and b % 2 == 1:
                for j in range(3):
                    tt2 = t_axis(0.2)
                    tom = np.sin(2 * np.pi * (140 - j * 25) * tt2) * np.exp(-tt2 / 0.12)
                    add(tom, st + (j + 1) * beat / 4 * SR, -0.3 + j * 0.3, 0.45)
            for h in (0, 0.5):
                hh = hp(rng.standard_normal(int(SR * 0.04)), 7000) * np.exp(-t_axis(0.04) / 0.01)
                add(hh, st + h * beat * SR, 0.3, 0.12)
    x = np.stack([L, R], axis=1)
    x = x / np.abs(x).max() * 0.85
    return x

def save(name, x):
    raw = f'/tmp/{name}.raw'
    (np.clip(x, -1, 1) * 32767).astype(np.int16).tofile(raw)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', raw,
                    '-c:a', 'libvorbis', '-q:a', '4', os.path.join(OUT, name + '.ogg')], check=True)
    os.remove(raw)

save('combat_1', track(1, 38))
save('combat_2', track(2, 33))
save('combat_3', track(3, 36))
print('ok')
