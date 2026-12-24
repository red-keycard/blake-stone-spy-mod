import struct, sys
import numpy as np
from PIL import Image
import os as _os; sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '../artgen'))
from sdf2 import palette
PAL = palette(); PAL = PAL * 255 if PAL.max() <= 1 else PAL
G = _os.environ['BSTONE_DATA_DIR'] + '/'
head = open(G + 'VGAHEAD.BS6', 'rb').read(); dic = open(G + 'VGADICT.BS6', 'rb').read(); gr = open(G + 'VGAGRAPH.BS6', 'rb').read()
offs = [int.from_bytes(head[i:i + 3], 'little') for i in range(0, len(head) - 2, 3)]
nodes = [struct.unpack('<2H', dic[i * 4:i * 4 + 4]) for i in range(255)]
def chunk(i):
    o = offs[i]
    if o == 0xFFFFFF: return None
    j = i + 1
    while offs[j] == 0xFFFFFF: j += 1
    src = gr[o:offs[j]]
    n = struct.unpack('<I', src[:4])[0]
    out = bytearray(); node = nodes[254]; bits = src[4:]
    bi = 0
    while len(out) < n:
        b = bits[bi >> 3] >> (bi & 7) & 1; bi += 1
        v = node[b]
        if v < 256: out.append(v); node = nodes[254]
        else: node = nodes[v - 256]
    return bytes(out)
t = chunk(0); npics = len(t) // 4
sizes = [struct.unpack('<2H', t[i * 4:i * 4 + 4]) for i in range(npics)]
print('pics', npics)
def pic(k):
    w, h = sizes[k]; d = chunk(6 + k)
    a = np.frombuffer(d[:w * h], np.uint8)
    img = np.zeros((h, w), np.uint8)
    q = w // 4 * h
    for p in range(4):
        img[:, p::4] = a[p * q:(p + 1) * q].reshape(h, w // 4)
    return Image.fromarray(PAL[img][..., :3].astype(np.uint8))
if __name__ == '__main__':
    import os; os.makedirs('/tmp/pics', exist_ok=True)
    for k in range(npics):
        try: pic(k).save(f'/tmp/pics/{k:03d}_{sizes[k][0]}x{sizes[k][1]}.png')
        except Exception as e: print(k, e)
