"""Shot of the heavy pistol (Slow Fire Protector): synthesised from scratch, no external samples.

Usage: cd tools/audio && python3 gen_heavy_pistol.py SFX_FOLDER
"""
from gen_sfx import *  # noqa: F401,F403


def heavy_pistol():
    s = 0.9; t = t_axis(s)
    snap = hp(noise(s), 3200) * np.exp(-t / 0.0035) * 1.7                       # dry crack of the bullet
    blast = lp(noise(s), 2600, 3) * np.exp(-t / 0.030) * 3.0                    # gas blast
    body = lp(noise(s), 520, 3) * np.exp(-t / 0.095) * 3.4                      # low body
    f = 48 + 125 * np.exp(-t / 0.022); punch = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.085) * 1.9
    x = np.tanh(mix(snap, blast, body, punch) * 1.5)
    slide = np.concatenate([np.zeros(int(SR * 0.085)), mech_click(2100, 0.05, 0.007), np.zeros(int(SR * 0.035)), mech_click(1500, 0.05, 0.009) * 1.2])
    return reverb(mix(x, slide * 0.30), 1.5, 0.34, 0.26, 4200, 11)              # wide tail: heard on the whole floor


if __name__ == "__main__":
    save("sfp_fire", heavy_pistol(), 0.97)
