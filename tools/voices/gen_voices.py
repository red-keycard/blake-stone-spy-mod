"""Voci per gli informatori e gli scienziati (TTS Kokoro, offline)."""
import json, os, re, subprocess, sys
import numpy as np
from kokoro_onnx import Kokoro

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
msgs = [m for m in json.load(open('msgs.json')) if re.search(r'[A-Za-z]', m['text'])]

def key(text):
    norm = re.sub(r'[^A-Z0-9]', '', text.upper())
    h = 0x811C9DC5
    for c in norm.encode():
        h ^= c; h = (h * 0x01000193) & 0xFFFFFFFF
    return f'{h:08x}'

NAMES = {'blake': 'Blake', 'stone': 'Stone', 'goldfire': 'Goldfire', 'star': 'STAR', "goldfire's": "Goldfire's",
         'i': 'I', "i'll": "I'll", "i'm": "I'm", "i've": "I've", "i'd": "I'd", 'dr.': 'Doctor', 'pda': 'P.D.A.'}

def speakable(text):
    t = ' '.join(l.strip() for l in text.replace('\r', '\n').split('\n') if l.strip())
    t = re.sub(r'\.\s*\.\s*\.\.?', '...', t)
    t = re.sub(r'\b(?:[A-Z] ){2,}[A-Z]\b', lambda m: m.group(0).replace(' ', ''), t)   # S T O N E
    t = t.replace('--', ',').replace("GONNA'", 'GONNA').replace("OUTTA'", 'OUGHTA').replace("SHOOTIN'", 'SHOOTING')
    t = t.replace("'EVER", 'EVER')
    words = []
    for w in t.lower().split(' '):
        core = w.strip('.,!?;:\'"')
        if core in NAMES:
            w = w.replace(core, NAMES[core])
        words.append(w)
    t = ' '.join(words)
    t = re.sub(r'(^|[.!?]\s+)([a-z])', lambda m: m.group(1) + m.group(2).upper(), t)
    return t

VOICES = {
    'informant': ['am_michael', 'af_sarah', 'bm_daniel', 'af_nicole', 'am_liam'],
    'nice': ['bm_george', 'am_eric', 'bf_emma', 'am_adam'],
    'mean': ['am_onyx', 'bm_lewis', 'am_fenrir'],
}
SPEED = {'informant': 1.02, 'nice': 1.0, 'mean': 1.05}

k = Kokoro('kokoro-v1.0.onnx', 'voices-v1.0.bin')
index = []
for i, m in enumerate(msgs):
    text = speakable(m['text'])
    voice = VOICES[m['kind']][i % len(VOICES[m['kind']])]
    samples, sr = k.create(text, voice=voice, speed=SPEED[m['kind']], lang='en-us' if voice[0] == 'a' else 'en-gb')
    x = np.asarray(samples, dtype=np.float32)
    x = x / max(1e-6, np.abs(x).max()) * 0.85
    pad = np.zeros(int(sr * 0.08), np.float32)
    x = np.concatenate([pad, x, pad])
    name = key(m['text'])
    raw = f'/tmp/{name}.raw'
    (np.clip(x, -1, 1) * 32767).astype(np.int16).tofile(raw)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(sr), '-ac', '1', '-i', raw,
                    '-af', 'highpass=f=90,lowpass=f=9000', '-c:a', 'libvorbis', '-q:a', '4', os.path.join(OUT, name + '.ogg')], check=True)
    os.remove(raw)
    index.append(f'{name}\t{m["kind"]}\t{voice}\t{text}')
    print(name, voice, text)
open(os.path.join(OUT, 'INDICE.txt'), 'w').write('\n'.join(index) + '\n')
