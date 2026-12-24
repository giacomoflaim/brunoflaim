# Primo piano: geometria + luce cotta -> assets/realism/{scena.glb, lightmap.webp, realism.json}
# Uso: Blender --background --factory-startup --python tools/realism/bake.py [-- campioni]
# Coordinate come in index.html (x verso est, y in alto, z verso sud); Blender: (x, -z, y).
# Posizioni e misure delle opere sono lette da index.html (ART e ASPECT).
import bpy, numpy as np, json, math, os, re, sys
from mathutils import Vector, noise

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'realism')
SAMPLES = int(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else 512
W, D, H, SPRING, VZ, VB, VX0 = 17.5, 7.6, 3.4, 2.4, 4.8, 1.0, 5.0
STX, STZ, R = 15.9, 1.8, 4.8 / 2
ATLAS, PAD, E = 2048, 8, .001      # E = distacco dalle pareti originali
TARGET = .52                       # radianza lineare sulla parete nord ad altezza opere (tarata sulle foto)

def P(x, y, z): return Vector((x, -z, y))
def lin(h): return tuple(((c / 255 + .055) / 1.055) ** 2.4 for c in bytes.fromhex(h))
PLASTER, TILE, GROUT, FLOOR = lin('eceae5'), lin('57544e'), lin('827d74'), lin('4d4d4b')

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------- superfici: ognuna è (larghezza, altezza in m, nu, nv, f(s, t) -> (pos, det), direzione verso la stanza) ----------
SURF, FLOORS = [], []
def surf(w, h, f, inward, nu=1, nv=1, color=PLASTER, floor=False):
    (FLOORS if floor else SURF).append((w, h, nu, nv, f, inward, color))

def face(axis, c, u0, u1, v0, v1, n, color=PLASTER, det=True, skirt=True):
    """rettangolo su un piano: axis 'z' (u=x, v=y), 'x' (u=z, v=y), 'y' (u=x, v=z); n = verso della stanza (+1/-1)"""
    c += n * E
    pos = {'z': lambda u, v: (u, v, c), 'x': lambda u, v: (c, v, u), 'y': lambda u, v: (u, c, v)}[axis]
    inward = {'z': (0, 0, n), 'x': (n, 0, 0), 'y': (0, n, 0)}[axis]
    a0, a1, b0, b1 = u0 - 1.5 * E, u1 + 1.5 * E, v0 - 1.5 * E, v1 + 1.5 * E
    f = lambda s, t: (pos(a0 + (a1 - a0) * s, b0 + (b1 - b0) * t),
                      ((a0 + (a1 - a0) * s) / 2, (b0 + (b1 - b0) * t) / 2) if det else (0, 0))
    surf(u1 - u0, v1 - v0, f, lambda p: inward, color=color)
    if skirt and axis != 'y' and v0 == 0:           # zoccolino: piastrelle da 60 cm con fuga
        u = u0
        while u < u1 - 1e-6:
            e = min(u + .6, u1)
            face(axis, c + n * .012, u, max(u, e - .005), 0.0001, .08, n, TILE, False, False)
            face(axis, c + n * .012, max(u, e - .005), e, 0.0001, .08, n, GROUT, False, False)
            u = e

# pavimento (mesh a parte)
for x0, x1, z0, z1 in ((0, STX, 0, VZ), (0, 10.5, VZ, D), (STX, W, 0, STZ)):
    surf(x1 - x0, z1 - z0, lambda s, t, a=x0, b=x1, c=z0, d=z1: ((a + (b - a) * s, E, c + (d - c) * t), (0, 0)),
         lambda p: (0, 1, 0), color=FLOOR, floor=True)
# soffitto piano
face('y', H, 0, VX0, 0, D, -1); face('y', H, VX0 + 3 * E, 11.4, VZ + .3, D, -1)
# parete ovest (vetrine) e pilastri
face('x', 0, 0, D, 0, H, 1)
for z in (1.6, 2.95, 4.3, 5.65, 7.0):
    z1 = min(z + .35, D)
    face('x', .3, z, z1, 0, H, 1); face('z', z, 0, .3, 0, H, -1)
    if z1 < D: face('z', z1, 0, .3, 0, H, 1)
# parete nord, pilastro sporgente
face('z', 0, 0, 4.96, 0, H, 1); face('z', 0, 5.79, W, 0, SPRING, 1)
face('z', .54, 4.96, 5.79, 0, SPRING, 1); face('x', 4.96, 0, .54, 0, SPRING, -1); face('x', 5.79, 0, .54, 0, SPRING, 1)
# parete sud e pilastro dell'Intermezzo con la sua trave
face('z', D, 0, 5.36, 0, H, -1); face('z', D, 6.16, 10.5, 0, H, -1)
face('z', 7.0, 5.36, 6.16, 0, H, -1); face('x', 5.36, 7.0, D, 0, H, -1); face('x', 6.16, 7.0, D, 0, H, 1)
face('y', 2.95, 5.36, 6.16, VZ + .3, 7.0, -1)
face('x', 5.36, VZ + .3, 7.0, 2.95, H, -1, skirt=False); face('x', 6.16, VZ + .3, 7.0, 2.95, H, 1, skirt=False)
# trave del soffitto piano e fascia della volta
face('y', 2.98, 0, VX0, VZ - .3, VZ + .3, -1)
face('z', VZ - .3, 0, VX0, 2.98, H, -1, skirt=False); face('z', VZ + .3, 0, VX0, 2.98, H, 1, skirt=False)
face('y', SPRING, VX0, 10.5, VZ, VZ + .3, -1); face('z', VZ + .3, VX0, 10.5, SPRING, H, 1, skirt=False)
face('z', VZ + .3, 10.5, 11.4, 2.65, H, 1, skirt=False)
# setto
face('x', 10.5, 3.2, VZ, 0, 2.65, -1); face('x', 10.5, VZ + 3 * E, D, 0, H, -1)
face('x', 11.4, 3.2, VZ, 0, 2.65, 1); face('z', 3.2, 10.5, 11.4, 0, 2.65, -1)
# parete sud della galleria e architrave sopra la scala
face('z', VZ, 11.4, STX, 0, SPRING, -1); face('z', VZ, STX + 3 * E, W, .35, SPRING, -1, skirt=False)

# volta: stessi 64 spicchi del cilindro di three, con le irregolarità dell'intonaco
def smooth(e0, e1, v): t = min(max((v - e0) / (e1 - e0), 0), 1); return t * t * (3 - 2 * t)
ARC = math.pi * math.sqrt((R * R + VB * VB) / 2)
def vault(s, t):
    a, x = math.pi * t, VX0 + (W - E - VX0) * s
    z, y, k = R - (R - E) * math.cos(a), SPRING + VB * math.sin(a), ARC * t
    fade = smooth(VX0, VX0 + .5, x) * smooth(0, .4, W - x) * smooth(0, .25, a) * smooth(0, .25, math.pi - a)
    n = noise.noise((x * 1.3, k * 1.3, .5)) * .022 + noise.noise((x * 4, k * 4, 3.1)) * .007
    return (x, y - n * fade * math.sin(a), z + n * fade * math.cos(a)), (x / 2, k / 2)
surf(W - VX0, ARC, vault, lambda c: (0, SPRING - c.z, R - (-c.y)), nu=100, nv=64)

# arco d'ingresso della volta (guarda verso ovest) e lunetta di fondo (scende nel vano scala)
def arch(s, t):
    a = math.pi * s; z = R - R * math.cos(a); y0 = SPRING + VB * math.sin(a); y = y0 + (H - y0) * t
    return (VX0 - E, y, z), (z / 2, y / 2)
surf(VZ, VB, arch, lambda c: (-1, 0, 0), nu=64)
ytop = lambda z: SPRING + VB * math.sqrt(max(0, 1 - ((R - z) / R) ** 2))
def lunette(z0, z1, ylo, n):
    a0, a1 = math.acos((R - z0) / R), math.acos((R - z1) / R)
    def f(s, t):
        z = R - R * math.cos(a0 + (a1 - a0) * s)
        y = ylo + (ytop(z) - ylo) * t
        return (W - E, y, z), (z / 2 + .37, y / 2)
    surf(z1 - z0, SPRING + VB - ylo, f, lambda c: (-1, 0, 0), nu=n)
lunette(0, STZ, 0, 14); lunette(STZ, VZ, -1.5, 36)
face('x', W - .012, 0, STZ, .0001, .08, -1, TILE, False, False)

# ---------- atlante ----------
ALL = SURF + FLOORS
def pack(ppm):
    x = y = row = 0; rects = {}
    for i in sorted(range(len(ALL)), key=lambda i: -ALL[i][1]):
        w, h = max(4, round(ALL[i][0] * ppm)), max(4, round(ALL[i][1] * ppm))
        if x + w + PAD > ATLAS: x, y, row = 0, y + row, 0
        if y + h + PAD > ATLAS or w + PAD > ATLAS: return None
        rects[i] = (x + PAD // 2, y + PAD // 2, w, h); x += w + PAD; row = max(row, h + PAD)
    return rects
ppm = 110
while pack(ppm) is None: ppm -= 2
RECTS = pack(ppm)

def build(name, items, offset):
    verts, faces, luv, duv, cols = [], [], [], [], []
    for i, (w, h, nu, nv, f, inward, color) in enumerate(items):
        rx, ry, rw, rh = RECTS[i + offset]; base = len(verts)
        for j in range(nv + 1):
            for k in range(nu + 1):
                p, det = f(k / nu, j / nv)
                verts.append(P(*p)); duv.append(det); cols.append(color)
                luv.append(((rx + rw * k / nu) / ATLAS, 1 - (ry + rh * (1 - j / nv)) / ATLAS))
        for j in range(nv):
            for k in range(nu):
                q = [base + j * (nu + 1) + k, base + j * (nu + 1) + k + 1, base + (j + 1) * (nu + 1) + k + 1, base + (j + 1) * (nu + 1) + k]
                a, b, c, d = (verts[v] for v in q)
                n = (c - a).cross(d - b)
                if n.length < 1e-9: continue
                if n.dot(P(*inward(sum((a, b, c, d), Vector()) / 4))) < 0: q.reverse()
                faces.append(q)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for uvn, data in (('lm', luv), ('det', duv)):
        layer = me.uv_layers.new(name=uvn)
        for loop in me.loops: layer.data[loop.index].uv = data[loop.vertex_index]
    col = me.color_attributes.new('Color', 'BYTE_COLOR', 'POINT')
    for i, c in enumerate(cols): col.data[i].color = (*c, 1)
    me.color_attributes.active_color = col
    me.uv_layers.active = me.uv_layers['lm']
    for p in me.polygons: p.use_smooth = name == 'muri'
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    return o

img = bpy.data.images.new('lm', ATLAS, ATLAS, alpha=True, float_buffer=True)
def material(name, color=None):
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
baked = [build('muri', SURF, 0), build('pavimento', FLOORS, len(SURF))]
mb = material('bake')
for o in baked: o.data.materials.append(mb)

# ---------- solo per ombre e rimbalzi (non esportati) ----------
M = {}
def mat(h): return M.setdefault(h, material(h, lin(h)))
def box(x0, x1, y0, y1, z0, z1, h, rot=None, at=None):
    x, y, z = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
    m = bpy.data.meshes.new('b')
    pts = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    m.from_pydata([P(*p) for p in pts], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    m.materials.append(mat(h))
    o = bpy.data.objects.new('b', m); scene.collection.objects.link(o)
    o.location = P(*(at or ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)))
    if rot: o.rotation_mode = 'ZYX'; o.rotation_euler = (rot[0], 0, rot[1])

box(STX, W, -1.7, -1.6, STZ, VZ, '33322f')                                              # fondo scala
box(0, .85, .69, .76, 2.5, 7.05, 'f2f1ed')                                              # bancone
for z in (6.75, 5.3, 3.85, 2.6): box(.15, .72, 0, .69, z - .09, z + .09, 'f2f1ed')
box(15.12, 15.86, 0, .42, 1.85, 4.45, 'f2f1ed'); box(15.12, 15.86, .42, .46, 1.85, 4.45, '2f4a22')
box(13.0, 15.12, 0, .46, 4.0, VZ - .01, '2f4a22')
box(W - .03, W - .004, 2.5, 2.78, 1.85, 3.05, '1d1c1b')                                  # finestrella
box(10.48, 10.497, 0, 2.15, 5.9, 7.2, '1d1c1b'); box(.004, .04, 0, 2.3, .3, 1.4, '5a3a24')   # passaggio e porta
for x, z, r in ((15.42, 3.05, -math.pi / 2), (14.55, 4.48, math.pi), (13.55, 4.48, math.pi)):   # Pietre
    box(-.37, .37, -.52, .52, -.015, .015, 'f2f1ed', rot=(-.2, r), at=(x, .47 + .52 * math.cos(.2) + .03, z))

# ---------- opere lette da index.html: cornici (ombre) e faretti ----------
html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
ASPECT = json.loads(re.search(r'const ASPECT = (\{.*?\});', html).group(1).replace(':.', ':0.'))
ARTS = [(m[1], m[2], float(m[3]), float(m[4]), float(m[5]), 'niche: 1' in m[0]) for m in
        re.finditer(r"\{ k: '([^']+)'[^\n]*?wall: '(\w+)', a: ([\d.]+), y: ([\d.]+), h: ([\d.]+)[^\n]*", html) if m[2] != 'bench']
assert len(ARTS) > 30, 'catalogo non letto'
# parete -> (coordinata del piano, asse, verso della stanza, distanza del faretto dalla parete)
WALLS = {'north': (0, 'z', 1, 1.4), 'south': (D, 'z', -1, 1.2), 'niche': (7.0, 'z', -1, 1.1), 'east': (W, 'x', -1, 1.8),
         'partW': (10.5, 'x', -1, 1.2), 'partE': (11.4, 'x', 1, 1.2), 'partN': (3.2, 'z', -1, 1.2), 'inner': (VZ, 'z', -1, 1.4)}
def at(wall, a, y, off):
    c, axis, n, _ = WALLS[wall]
    return (a, y, c + n * off) if axis == 'z' else (c + n * off, y, a)
for k, wall, a, y, h, niche in ARTS:
    if niche: continue
    w = h * ASPECT[k] / 2 + .018; h = h / 2 + .018
    p0, p1 = at(wall, a - w, y - h, .004), at(wall, a + w, y + h, .03)
    box(*[v for i in range(3) for v in sorted((p0[i], p1[i]))], 'f2f1ed')

def light(kind, pos, power, color=(1, .89, .76), target=None, **kw):
    l = bpy.data.lights.new('l', kind); l.energy, l.color = power, color
    for key, v in kw.items(): setattr(l, key, v)
    o = bpy.data.objects.new('l', l); scene.collection.objects.link(o); o.location = P(*pos)
    if target: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (P(*target) - P(*pos)).to_track_quat('-Z', 'Y')
def spot(pos, target, power, deg=92):
    light('SPOT', pos, power, target=target, spot_size=math.radians(deg), spot_blend=1.0, shadow_soft_size=.05)
    light('POINT', (pos[0], pos[1] - .14, pos[2]), power * .016, shadow_soft_size=.2)

for wall in WALLS:                                   # un faretto ogni gruppo di opere vicine
    groups = []
    for a in sorted(a for _, w, a, _, _, niche in ARTS if w == wall and not niche):
        if groups and a - groups[-1][0] < 1.15: groups[-1].append(a)
        else: groups.append([a])
    for g in groups:
        a = (g[0] + g[-1]) / 2
        high = H if wall in ('south', 'niche', 'partW') or (wall == 'north' and a < VX0) else 3.2
        spot(at(wall, a, high - .2, WALLS[wall][3]), at(wall, a, 1.45, 0), 34 + 8 * (len(g) > 1))
spot((14.2, 3.05, 3.2), (14.1, 1.6, VZ), 40, 105)                                        # parete delle Pietre
for _, wall, a, y, h, niche in ARTS:
    if niche: light('AREA', at(wall, a, y + .12, .06), .35, (1, .83, .6), target=at(wall, a, y - .2, .02), size=.24)
for z in (2.45, 3.8, 5.15, 6.5):                     # luce dalle vetrine
    light('AREA', (.34, 1.7, z), 9, (.9, .94, 1.0), target=(3, 1.2, z), shape='RECTANGLE', size=1.0, size_y=1.7)
for x, z in ((2.6, 3.6), (8.0, 6.0), (8.0, 2.4), (13.5, 2.4)):                           # riempimento morbido dai binari
    light('AREA', (x, 2.85, z), 7, (1, .93, .84), target=(x, 0, z), size=1.6)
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
g = np.exp(-2 * (np.pi * 1.1) ** 2 * (fx * fx + fy * fy))       # toglie la grana residua del path tracing
for c in range(3): rgb[..., c] = np.fft.irfft2(np.fft.rfft2(rgb[..., c]) * g, s=(ATLAS, ATLAS))
rgb = rgb.clip(0)

# taratura: la parete nord (lato est) fra 1 e 2 m deve uscire alla luminanza delle foto
i = next(i for i, s in enumerate(SURF) if abs(s[0] - (W - 5.79)) < 1e-3 and abs(s[1] - SPRING) < 1e-3)
rx, ry, rw, rh = RECTS[i]
top_row, bot_row = ry + int(rh * (1 - 2.0 / SPRING)), ry + int(rh * (1 - 1.0 / SPRING))
k = TARGET / (np.median(rgb[ATLAS - bot_row:ATLAS - top_row, rx:rx + rw]) * np.mean(PLASTER))
top = float(np.percentile(rgb[rgb.sum(-1) > 0], 99.7))
enc = np.clip(rgb / top, 0, 1)
enc = np.where(enc <= .0031308, enc * 12.92, 1.055 * enc ** (1 / 2.4) - .055)
out = bpy.data.images.new('o', ATLAS, ATLAS, alpha=True)
out.pixels.foreach_set(np.dstack([enc, np.ones((ATLAS, ATLAS))]).astype(np.float32).ravel())
os.makedirs(OUT, exist_ok=True)
out.filepath_raw, out.file_format = os.path.join(OUT, 'lightmap.webp'), 'WEBP'
out.save(quality=90)
# faretti visibili sui binari (come trackLine in index.html): il pavimento li riflette
lamps = [[round(x0 + (x1 - x0) * (j + .5) / n, 2), round(y - .15, 2), z] for x0, x1, z, y, n in
         ((.6, 4.7, 1.3, 3.38, 4), (.9, 10.1, 6.4, 3.38, 8), (5.3, 17.1, 1.4, 3.2, 12), (5.3, 15.6, 3.4, 3.2, 9)) for j in range(0, n, 2)]
json.dump({'scale': round(float(k * top), 4), 'lamps': lamps}, open(os.path.join(OUT, 'realism.json'), 'w'))

for o in scene.collection.objects: o.select_set(o in baked)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'scena.glb'), use_selection=True, export_format='GLB',
    export_normals=False, export_materials='NONE', export_vertex_color='ACTIVE', export_yup=True)
print('OK scale', k * top, 'ppm', ppm, 'superfici', len(ALL), {f: os.path.getsize(os.path.join(OUT, f)) for f in ('lightmap.webp', 'scena.glb')})
