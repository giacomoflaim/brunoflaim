# Piano interrato: superfici + luce cotta -> assets/realism/{b-scena.glb, b-lightmap.webp, b.json}
# Uso: Blender --background --factory-startup --python tools/realism/bake_b.py [-- campioni]
# Coordinate locali del piano (in index.html x è spostato di OX = 40 m). Blender: (x, -z, y).
# Pannelli e opere sono letti da index.html; muri, archi e pilastro ripetono le misure di BS/ARCHES.
import bpy, numpy as np, json, math, os, re, sys
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'realism')
SAMPLES = int(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else 512
ATLAS, PAD = 2048, 8
TARGET = .36                      # radianza lineare voluta sul fronte dei pannelli (tarata sulle foto)
H, CY, SPRING = 3.2, 3.8, 2.2

def P(x, y, z): return Vector((x, -z, y))
def lin(h): return tuple(((c / 255 + .055) / 1.055) ** 2.4 for c in bytes.fromhex(h))
BEIGE, WHITE, DARK = lin('c6bba8'), lin('e4e2dc'), lin('45433f')
# albedo medio per gruppo (solo per i rimbalzi: in scena il colore viene dalle texture)
ALBEDO = {'pietra': lin('766c60'), 'cemento': lin('928c82'), 'soffitto': lin('c4c1ba'), 'tinta': None,
          'lino': lin('5b7db3'), 'ghiaia': lin('968e82')}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
SURF = []                          # (gruppo, larghezza, altezza, nu, nv, f(s,t)->(pos, uv in metri), verso stanza, colore)

def surf(g, w, h, f, inward, nu=1, nv=1, color=(1, 1, 1)):
    SURF.append((g, w, h, nu, nv, f, inward, color))

def face(g, axis, c, u0, u1, v0, v1, n, color=(1, 1, 1)):
    """rettangolo: axis 'z' (u=x, v=y), 'x' (u=z, v=y), 'y' (u=x, v=z); n = verso della stanza"""
    pos = {'z': lambda u, v: (u, v, c), 'x': lambda u, v: (c, v, u), 'y': lambda u, v: (u, c, v)}[axis]
    inward = {'z': (0, 0, n), 'x': (n, 0, 0), 'y': (0, n, 0)}[axis]
    def f(s, t):
        u, v = u0 + (u1 - u0) * s, v0 + (v1 - v0) * t
        return pos(u, v), (u, v)
    surf(g, u1 - u0, v1 - v0, f, lambda p: inward, color=color)

# muri perimetrali in pietra
face('pietra', 'x', 0, 0, 7.2, 0, H, 1); face('pietra', 'z', 0, 0, 11, 0, H, 1)
face('pietra', 'z', 7.2, 0, 7, 0, H, -1); face('pietra', 'z', 6.9, 7, 11, 0, H, -1)
face('pietra', 'x', 7, 6.9, 7.2, 0, H, 1); face('pietra', 'x', 11, 0, 1.3, 0, H, -1)
face('pietra', 'z', 1.3, 11, 12.3, 0, H, 1); face('pietra', 'x', 12.3, 1.3, 6.9, 0, CY, -1)
face('pietra', 'z', 6.9, 11, 12.3, 0, CY, -1)
face('cemento', 'x', 11.05, 2.65, 6.9, H, CY, 1)
face('cemento', 'z', 2.65, 11, 12.3, H, CY, 1)      # chiude il vano aperto sopra l'imbocco della scala

# arcata centrale: spalle, intradossi e due archi
for z0, z1 in ((0, .3), (1.9, 4.5), (6.2, 7.2)):
    face('cemento', 'x', 5.4, z0, z1, 0, H, -1); face('cemento', 'x', 7.0, z0, z1, 0, H, 1)
for z, n in ((.3, 1), (1.9, -1), (4.5, 1), (6.2, -1)):
    face('cemento', 'z', z, 5.4, 7.0, 0, SPRING, n)
for z0, z1 in ((.3, 1.9), (4.5, 6.2)):
    r = (z1 - z0) / 2; cz = z0 + r
    for x, n in ((5.4, -1), (7.0, 1)):
        def front(s, t, x=x, r=r, cz=cz):
            a = math.pi * s; z = cz - r * math.cos(a); y0 = SPRING + r * math.sin(a); y = y0 + (H - y0) * t
            return (x, y, z), (z, y)
        surf('cemento', 2 * r, H - SPRING, front, lambda p, n=n: (n, 0, 0), nu=32)
    def under(s, t, r=r, cz=cz):
        a = math.pi * s; x = 5.4 + 1.6 * t
        return (x, SPRING + r * math.sin(a), cz - r * math.cos(a)), (x, r * a)
    surf('cemento', math.pi * r, 1.6, under, lambda c, cz=cz: (0, SPRING - c.z, cz - (-c.y)), nu=32)

# pilastro ovest: dritto fino a 1,35 m, poi si allarga come imposta delle volte
def pier(v):
    if v <= .42: return v / .42 * 1.35, 0
    t = (v - .42) / .58
    return 1.35 * (1 - t) ** 2 + H * (1 - (1 - t) ** 2), .75 * t * t
def pier_front(s, t):
    y, off = pier(t); z = 3.25 - off + (1.3 + 2 * off) * s
    return (.5, y, z), (z, y)
surf('cemento', 1.9, 3.3, pier_front, lambda p: (1, 0, 0), nu=8, nv=24)
for z0, sign in ((3.25, -1), (4.55, 1)):
    def side(s, t, z0=z0, sign=sign):
        y, off = pier(t); x = .5 * s
        return (x, y, z0 + sign * off), (x + z0, y)
    surf('cemento', .5, 3.4, side, lambda p, sign=sign: (0, 0, sign), nv=24)

# soffitti in cemento e travi bianche
face('soffitto', 'y', H, 0, 11, 0, 7.2, -1); face('soffitto', 'y', H, 11, 12.3, 1.3, 2.65, -1)
face('soffitto', 'y', CY, 11, 12.3, 2.65, 6.9, -1)
for x in (1.3, 2.9, 4.4, 8.4, 9.9):
    face('tinta', 'y', H - .26, x - .09, x + .09, 0, 7.2, -1, WHITE)
    face('tinta', 'x', x - .09, 0, 7.2, H - .26, H, -1, WHITE); face('tinta', 'x', x + .09, 0, 7.2, H - .26, H, 1, WHITE)

# pannelli (posizioni da BPANELS)
html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
block = re.search(r'const BPANELS = \{(.*?)\n\};', html, re.S).group(1)
PANELS = {m[1]: (float(m[2]), float(m[3]), eval(m[4].replace('Math.PI', 'math.pi')))
          for m in re.finditer(r'(\w+): \{ x: ([\d.]+), z: ([\d.]+), r: ([-\w. /]+?) \}', block)}
assert len(PANELS) == 8, f'pannelli letti: {len(PANELS)}'
def local(pid, lx, y, lz):
    x, z, r = PANELS[pid]
    return (x + math.cos(r) * lx + math.sin(r) * lz, y, z - math.sin(r) * lx + math.cos(r) * lz)
FRONTS = []
for pid, (_, _, r) in PANELS.items():
    n, side = (math.sin(r), 0, math.cos(r)), (math.cos(r), 0, -math.sin(r))
    for sign in (1, -1):
        f = lambda s, t, pid=pid, sign=sign: (local(pid, -.9 + 1.8 * s, .2 + 2 * t, .015 * sign), (1.8 * s, 2 * t))
        if sign == 1: FRONTS.append(len(SURF))
        surf('tinta', 1.8, 2.0, f, lambda p, sign=sign, n=n: (n[0] * sign, 0, n[2] * sign), color=BEIGE)
        g = lambda s, t, pid=pid, sign=sign: (local(pid, .9 * sign, .2 + 2 * t, -.015 + .03 * s), (0, 2 * t))
        surf('tinta', .03, 2.0, g, lambda p, sign=sign, side=side: (side[0] * sign, 0, side[2] * sign), color=DARK)
    surf('tinta', 1.8, .03, lambda s, t, pid=pid: (local(pid, -.9 + 1.8 * s, 2.2, -.015 + .03 * t), (0, 0)), lambda p: (0, 1, 0), color=DARK)

# plinto degli Acquerellini
face('tinta', 'x', 1.1, 3.45, 4.35, 0, .92, 1, WHITE); face('tinta', 'z', 3.45, .5, 1.1, 0, .92, -1, WHITE)
face('tinta', 'z', 4.35, .5, 1.1, 0, .92, 1, WHITE); face('tinta', 'y', .92, .5, 1.1, 3.45, 4.35, 1, WHITE)

# scala: pedate, alzate, fianco e pianerottolo
run, rise = (4.9 - 2.65) / 9, .19
for i in range(9):
    z0 = 2.65 + i * run
    face('tinta', 'y', rise * (i + 1), 11, 12.3, z0, z0 + run, 1, DARK)
    face('tinta', 'z', z0, 11, 12.3, rise * i, rise * (i + 1), -1, DARK)
    face('tinta', 'x', 11, z0, z0 + run, 0, rise * (i + 1), -1, DARK)
face('tinta', 'y', rise * 9, 11, 12.3, 4.9, 6.9, 1, DARK); face('tinta', 'x', 11, 4.9, 6.9, 0, rise * 9, -1, DARK)

# pavimento in linoleum e fasce di ciottoli
face('lino', 'y', 0, 0, 11, 0, 7.2, 1); face('lino', 'y', 0, 11, 12.3, 1.3, 2.65, 1)
for x0, x1, z0, z1 in ((0, 11, 0, .2), (0, .2, .2, 3.25), (0, .2, 4.55, 7.2), (.2, 5.4, 7.0, 7.2),
                       (7, 11, 6.7, 6.9), (10.8, 11, .2, 1.3), (10.8, 11, 3.15, 6.7)):
    face('ghiaia', 'y', .004, x0, x1, z0, z1, 1)

# ---------- atlante ----------
def pack(ppm):
    x = y = row = 0; rects = {}
    for i in sorted(range(len(SURF)), key=lambda i: -SURF[i][2]):
        w, h = max(4, round(SURF[i][1] * ppm)), max(4, round(SURF[i][2] * ppm))
        if x + w + PAD > ATLAS: x, y, row = 0, y + row, 0
        if y + h + PAD > ATLAS or w + PAD > ATLAS: return None
        rects[i] = (x + PAD // 2, y + PAD // 2, w, h); x += w + PAD; row = max(row, h + PAD)
    return rects
ppm = 100
while pack(ppm) is None: ppm -= 2
RECTS = pack(ppm)

img = bpy.data.images.new('lm', ATLAS, ATLAS, alpha=True, float_buffer=True)
def material(name, color):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out, d = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeBsdfDiffuse')
    nt.links.new(d.outputs[0], out.inputs[0])
    if color: d.inputs[0].default_value = (*color, 1)
    else:
        att = nt.nodes.new('ShaderNodeAttribute'); att.attribute_name = 'Color'
        nt.links.new(att.outputs['Color'], d.inputs[0])
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; nt.nodes.active = tx
    return m

baked = []
for group in ALBEDO:
    verts, faces, luv, duv, cols = [], [], [], [], []
    for i, (g, w, h, nu, nv, f, inward, color) in enumerate(SURF):
        if g != group: continue
        rx, ry, rw, rh = RECTS[i]; base = len(verts)
        for j in range(nv + 1):
            for k in range(nu + 1):
                p, uv = f(k / nu, j / nv)
                verts.append(P(*p)); duv.append(uv); cols.append(color)
                luv.append(((rx + rw * k / nu) / ATLAS, 1 - (ry + rh * (1 - j / nv)) / ATLAS))
        for j in range(nv):
            for k in range(nu):
                q = [base + j * (nu + 1) + k, base + j * (nu + 1) + k + 1, base + (j + 1) * (nu + 1) + k + 1, base + (j + 1) * (nu + 1) + k]
                a, b, c, d = (verts[v] for v in q)
                n = (c - a).cross(d - b)
                if n.length < 1e-9: continue
                if n.dot(P(*inward(sum((a, b, c, d), Vector()) / 4))) < 0: q.reverse()
                faces.append(q)
    me = bpy.data.meshes.new(group)
    me.from_pydata(verts, [], faces)
    for uvn, data in (('lm', luv), ('det', duv)):
        layer = me.uv_layers.new(name=uvn)
        for loop in me.loops: layer.data[loop.index].uv = data[loop.vertex_index]
    col = me.color_attributes.new('Color', 'BYTE_COLOR', 'POINT')
    for i, c in enumerate(cols): col.data[i].color = (*c, 1)
    me.color_attributes.active_color = col
    me.uv_layers.active = me.uv_layers['lm']
    o = bpy.data.objects.new(group, me); scene.collection.objects.link(o)
    me.materials.append(material(group, ALBEDO[group]))
    baked.append(o)

# ---------- solo per ombre (non esportati) ----------
def box(cx, cy, cz, sx, sy, sz, color=DARK, rot=(0, 0)):
    m = bpy.data.meshes.new('b')
    pts = [(a * sx / 2, b * sy / 2, c * sz / 2) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    m.from_pydata([P(*p) for p in pts], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    mt = bpy.data.materials.new('o'); mt.use_nodes = True
    mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*color, 1)
    m.materials.append(mt)
    o = bpy.data.objects.new('b', m); scene.collection.objects.link(o); o.location = P(cx, cy, cz)
    o.rotation_mode = 'ZYX'; o.rotation_euler = (rot[0], 0, rot[1])
box(5.5, 2.85, .14, 11, .11, .11); box(.14, 2.75, 1.6, .09, .09, 3.2)                       # tubazioni
for pid, (_, _, r) in PANELS.items():
    box(*local(pid, 0, .006, .22), 1.85, .012, .45, rot=(0, r))                              # piastre a terra
for x, z, r, base, h, w in ((6.55, 1.1, math.pi / 2, .62, 1.02, .72), (10.5, 2.95, -math.pi / 2 - .3, .58, .8, 1.1),
                            (10.5, 4.6, -math.pi / 2 - .3, .58, .8, 1.1)):                    # tele sui cavalletti
    box(x, base + h / 2, z, w, h, .03, WHITE, rot=(-.14, r))
ASPECT = json.loads(re.search(r'const ASPECT = (\{.*?\});', html).group(1).replace(':.', ':0.'))
works = [(m[1], m[2], float(m[3]), 1.48) for m in re.finditer(r"as\('([^']+)', '(\w+)', (-?[\d.]+)", html)]
works += [(m[1], m[2], 0, float(m[3])) for m in re.finditer(r"sn\('([^']+)', '(\w+)', ([\d.]+)", html)]
assert len(works) == 16, f'opere sui pannelli lette: {len(works)}'
for k, pid, a, y in works:
    box(*local(pid, a, y, .03), .7 * ASPECT[k] + .036, .736, .028, WHITE, rot=(0, PANELS[pid][2]))

# ---------- luci ----------
def light(kind, pos, power, color=(1, .9, .78), target=None, **kw):
    l = bpy.data.lights.new('l', kind); l.energy, l.color = power, color
    for key, v in kw.items(): setattr(l, key, v)
    o = bpy.data.objects.new('l', l); scene.collection.objects.link(o); o.location = P(*pos)
    if target: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (P(*target) - P(*pos)).to_track_quat('-Z', 'Y')
def spot(pos, target, power, deg=85):
    light('SPOT', pos, power, target=target, spot_size=math.radians(deg), spot_blend=.9, shadow_soft_size=.04)
for pid in PANELS:
    spot(local(pid, 0, 2.82, 1.15), local(pid, 0, 1.3, 0), 38)
# luce radente sui muri, come nelle foto
for pos, tgt, pw in (((.9, 2.85, 1.7), (0, 1.6, 1.0), 26), ((.9, 2.85, 5.6), (0, 1.6, 6.1), 26),
                     ((3.6, 2.85, .8), (3.9, 1.5, 0), 28), ((3.6, 2.85, 6.4), (3.6, 1.5, 7.2), 28),
                     ((9.0, 2.85, .9), (10.2, 1.4, 0), 28), ((9.0, 2.85, 5.9), (9.8, 1.4, 6.9), 28),
                     ((1.5, 2.85, 3.3), (.5, 1.2, 3.9), 30), ((4.4, 2.85, 3.2), (5.4, 1.6, 3.2), 34),
                     ((8.0, 2.85, 3.2), (7.0, 1.6, 3.4), 34), ((3.6, 2.85, 1.1), (5.4, 1.8, 1.1), 18),
                     ((3.6, 2.85, 5.4), (5.4, 1.8, 5.4), 18), ((7.9, 2.7, 1.1), (6.55, 1.1, 1.1), 16),
                     ((9.2, 2.8, 2.95), (10.5, 1.0, 2.95), 20), ((9.2, 2.8, 4.6), (10.5, 1.0, 4.6), 20),
                     ((11.6, 3.5, 3.0), (11.9, .8, 5.2), 30)):
    spot(pos, tgt, pw, 100)
for x, z in ((1.0, 3.7), (3.6, 3.7), (9.0, 2.0), (9.0, 5.2)):                               # riflessi verso il soffitto
    light('POINT', (x, 2.62, z), 5, shadow_soft_size=.25)
wd = bpy.data.worlds.new('w'); scene.world = wd; wd.use_nodes = True
wd.node_tree.nodes['Background'].inputs[0].default_value = (.02, .02, .022, 1)

# ---------- bake ----------
scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type = 'METAL'; prefs.get_devices()
    for d in prefs.devices: d.use = True
    scene.cycles.device = 'GPU'
except Exception as e: print('GPU non disponibile, uso la CPU:', e)
scene.cycles.samples = SAMPLES
scene.cycles.max_bounces = 6
for o in scene.collection.objects: o.select_set(o in baked)
bpy.context.view_layer.objects.active = baked[0]
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=12, use_clear=True)

a = np.empty(ATLAS * ATLAS * 4, np.float32); img.pixels.foreach_get(a)
rgb = a.reshape(ATLAS, ATLAS, 4)[..., :3].copy()
fy, fx = np.fft.fftfreq(ATLAS)[:, None], np.fft.rfftfreq(ATLAS)[None, :]
gs = np.exp(-2 * (np.pi * 1.1) ** 2 * (fx * fx + fy * fy))
for c in range(3): rgb[..., c] = np.fft.irfft2(np.fft.rfft2(rgb[..., c]) * gs, s=(ATLAS, ATLAS))
rgb = rgb.clip(0)

lit = []
for i in FRONTS:
    rx, ry, rw, rh = RECTS[i]
    lit.append(rgb[ATLAS - ry - int(rh * .8):ATLAS - ry - int(rh * .2), rx + rw // 5:rx + rw * 4 // 5].reshape(-1, 3))
lit = np.concatenate(lit)
lit = lit[lit.mean(1) > .25 * np.percentile(lit.mean(1), 90)]        # via i punti neri dietro le cornici
k = TARGET / (np.median(lit) * np.mean(BEIGE))
top = float(np.percentile(rgb[rgb.sum(-1) > 0], 99.6))
enc = np.clip(rgb / top, 0, 1)
enc = np.where(enc <= .0031308, enc * 12.92, 1.055 * enc ** (1 / 2.4) - .055)
out = bpy.data.images.new('o', ATLAS, ATLAS, alpha=True)
out.pixels.foreach_set(np.dstack([enc, np.ones((ATLAS, ATLAS))]).astype(np.float32).ravel())
os.makedirs(OUT, exist_ok=True)
out.filepath_raw, out.file_format = os.path.join(OUT, 'b-lightmap.webp'), 'WEBP'
out.save(quality=90)
# faretti sui binari: il pavimento li riflette (coordinate di scena, x + 40)
lamps = [[40 + x, 2.78, round(.8 + (i + .5) / 4 * (z1 - .8), 2)] for x, z1 in ((1.0, 6.6), (3.6, 6.6), (9.0, 6.2)) for i in range(4)]
json.dump({'scale': round(float(k * top), 4), 'lamps': lamps}, open(os.path.join(OUT, 'b.json'), 'w'))

for o in scene.collection.objects: o.select_set(o in baked)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'b-scena.glb'), use_selection=True, export_format='GLB',
    export_normals=False, export_materials='NONE', export_vertex_color='ACTIVE', export_yup=True)
print('OK scale', k * top, 'ppm', ppm, 'superfici', len(SURF), {f: os.path.getsize(os.path.join(OUT, f)) for f in ('b-lightmap.webp', 'b-scena.glb')})
