import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/tmp/fpsarms/assets/fps_arms.glb')
me = bpy.data.objects['arms'].data
for a in me.attributes: print(a.name, a.domain, a.data_type)
ca = me.color_attributes
print('color attrs', [c.name for c in ca], ca.active_color_name if hasattr(ca,'active_color_name') else '')
c = ca[0]
arr = np.zeros(len(c.data)*4); c.data.foreach_get('color', arr); arr = arr.reshape(-1,4)
print('max', arr.max(0), 'mean', arr.mean(0), 'R>0.5 frac', (arr[:,0]>0.5).mean(), 'G>0.5', (arr[:,1]>0.5).mean(), 'B>0.5', (arr[:,2]>0.5).mean())
o = bpy.data.objects['arms']
names = {g.index: g.name for g in o.vertex_groups}
from collections import Counter
cnt = Counter(); cntall = Counter()
# colori per corner -> per vertice
loops = me.loops
dom = c.domain
print('domain', dom)
vcol = np.zeros((len(me.vertices),4))
if dom == 'CORNER':
    for li, l in enumerate(loops): vcol[l.vertex_index] = arr[li]
else: vcol = arr
for v in me.vertices:
    if not v.groups: continue
    g = max(v.groups, key=lambda g: g.weight)
    nm = names[g.group].split('.')[0].replace('DEF-','')
    cntall[nm] += 1
    if vcol[v.index,0] > 0.5: cnt[nm] += 1
for k in cntall: print(k, cnt[k], cntall[k])
