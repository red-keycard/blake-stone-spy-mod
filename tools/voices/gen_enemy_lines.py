"""Battute delle guardie (TTS Kokoro, voci 'cattive')."""
import os, subprocess, sys
import numpy as np
from kokoro_onnx import Kokoro
OUT = sys.argv[1]
A, B = 'am_onyx', 'bm_lewis'
LINES = {
    'en_radio_1': (A, "Requesting backup, now!"),
    'en_radio_2': (B, "I'm hit! Need support in here!"),
    'en_radio_3': ('am_fenrir', "Intruder in the sector! Send everyone!"),
    'en_down_1': (B, "Man down! Man down!"),
    'en_down_2': (A, "We've got a body here!"),
    'en_down_3': ('am_fenrir', "Someone took out Jenkins!"),
    'en_chat_1a': (A, "Quiet shift tonight."),
    'en_chat_1b': (B, "Too quiet. I don't like it."),
    'en_chat_2a': (B, "Heard Goldfire's got new toys in the lab."),
    'en_chat_2b': (A, "Don't ask questions. Just collect the pay."),
    'en_chat_3a': (A, "Did you hear something?"),
    'en_chat_3b': (B, "Just the ventilation. Relax."),
    'en_chat_4a': (B, "When's our relief?"),
    'en_chat_4b': (A, "Not soon enough."),
    'en_mutter_1': (A, "Another double shift..."),
    'en_mutter_2': (B, "These aliens give me the creeps."),
}
k = Kokoro('kokoro-v1.0.onnx', 'voices-v1.0.bin')
for name, (voice, text) in LINES.items():
    samples, sr = k.create(text, voice=voice, speed=1.05, lang='en-us' if voice[0] == 'a' else 'en-gb')
    x = np.asarray(samples, dtype=np.float32)
    x = x / max(1e-6, np.abs(x).max()) * 0.9
    x = np.concatenate([np.zeros(int(sr * 0.04), np.float32), x, np.zeros(int(sr * 0.04), np.float32)])
    raw = f'/tmp/{name}.raw'
    (np.clip(x, -1, 1) * 32767).astype(np.int16).tofile(raw)
    radio = name.startswith('en_radio')
    af = 'highpass=f=400,lowpass=f=3400,acrusher=bits=10:mix=0.3,volume=1.4' if radio else 'highpass=f=110,lowpass=f=8000,volume=1.2'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(sr), '-ac', '1', '-i', raw, '-af', af,
                    '-ac', '2', '-c:a', 'libvorbis', '-q:a', '4', os.path.join(OUT, name + '.ogg')], check=True)
    os.remove(raw)
print('ok')
