"""Battute di Blake Stone (TTS Kokoro)."""
import os, subprocess, sys
import numpy as np
from kokoro_onnx import Kokoro
OUT = sys.argv[1]
LINES = {
    'blake_spotted': "Damn! They've spotted me.",
    'blake_red': "Red access card. Now we're talking.",
    'blake_yellow': "Yellow card. That should open a few doors.",
    'blake_blue': "Blue card. Goldfire's getting sloppy.",
    'blake_secret': "A hidden passage... let's see what you're hiding.",
    'blake_hurt1': "I'm hit bad... I need a med kit.",
    'blake_hurt2': "Can't take much more of this!",
    'blake_camera': "One less eye watching me.",
}
k = Kokoro('kokoro-v1.0.onnx', 'voices-v1.0.bin')
for name, text in LINES.items():
    samples, sr = k.create(text, voice='am_echo', speed=1.0, lang='en-us')
    x = np.asarray(samples, dtype=np.float32)
    x = x / max(1e-6, np.abs(x).max()) * 0.9
    pad = np.zeros(int(sr * 0.05), np.float32)
    x = np.concatenate([pad, x, pad])
    raw = f'/tmp/{name}.raw'
    (np.clip(x, -1, 1) * 32767).astype(np.int16).tofile(raw)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(sr), '-ac', '1', '-i', raw,
                    '-af', 'highpass=f=100,lowpass=f=8500,acompressor=threshold=0.2:ratio=3:attack=5:release=80,volume=1.3',
                    '-ac', '2', '-c:a', 'libvorbis', '-q:a', '4', os.path.join(OUT, name + '.ogg')], check=True)
    os.remove(raw)
    print(name, text)
