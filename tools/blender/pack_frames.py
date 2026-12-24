import os, sys
from PIL import Image
src = '/tmp/hdg'; import os as _os; dst = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '../../mod/bstone_mod/hd/pistol')
os.makedirs(dst, exist_ok=True)
names = ['idle', 'fire1', 'fire2', 'fire3', 'rl_half', 'rl_tilt', 'rl_out1', 'rl_out2', 'rl_empty', 'rl_in1', 'rl_in2', 'rl_in3', 'rl_rack', 'rl_back']
lines = []
for n in names:
    im = Image.open(f'{src}/{n}.png').convert('RGBA')
    a = im.split()[3].point(lambda p: 255 if p > 3 else 0)
    x0, y0, x1, y1 = a.getbbox()
    x0 = max(0, x0 - 2); y0 = max(0, y0 - 2); x1 = min(im.width, x1 + 2); y1 = im.height  # fino al bordo in basso
    c = im.crop((x0, y0, x1, y1))
    c.save(f'{dst}/{n}.png', optimize=True)
    lines.append(f'{n} {x0} {y0} {x1 - x0} {y1 - y0}')
open(f'{dst}/frames.txt', 'w').write('\n'.join(lines) + '\n')
print('\n'.join(lines))
