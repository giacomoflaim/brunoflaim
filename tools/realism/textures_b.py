# Piano interrato: foto -> texture colore ripetibili (pietra, cemento, ghiaia).
# Uso: Blender --background --factory-startup --python tools/realism/textures_b.py -- "<cartella foto piano interrato>"
# Richiede sips (macOS). Le foto originali restano fuori dal repo.
import bpy, numpy as np, os, subprocess, sys, tempfile

PHOTOS = sys.argv[sys.argv.index('--') + 1]
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'realism')
# nome: (foto, ritaglio nel sensore [alto, largo, y, x], ritaglio dopo la rotazione [x0, y0, x1, y1],
#        dimensioni finali [largo, alto], colore medio sRGB voluto, contrasto)
SRC = {
    'stone':    ('IMG_8733', (960, 700, 1400, 1000), (0, 110, 540, 960), (512, 806), (120, 111, 99), .84),
    'concrete': ('IMG_8736', (1400, 1400, 1100, 250), (200, 20, 1300, 1120), (512, 512), (146, 140, 130), .9),
    'gravel':   ('IMG_8739', (700, 500, 170, 3280), (40, 40, 360, 360), (256, 256), (150, 142, 130), 1.0),
}

def load(name, rect, tmp):
    full, cut = os.path.join(tmp, name + '.jpg'), os.path.join(tmp, name + '-c.png')
    h, w, y, x = rect
    subprocess.run(['sips', '-s', 'format', 'jpeg', os.path.join(PHOTOS, name + '.HEIC'), '--out', full], check=True, capture_output=True)
    subprocess.run(['sips', '-c', str(h), str(w), '--cropOffset', str(y), str(x), '-s', 'format', 'png', full, '--out', cut], check=True, capture_output=True)
    img = bpy.data.images.load(cut)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a)
    return np.rot90(np.flipud(a.reshape(h, w, 4)[..., :3]), -1)     # dritta, riga 0 in alto

def blur(a, sigma):
    p = int(3 * sigma) + 1
    b = np.pad(a, p, mode='symmetric')
    fy, fx = np.fft.fftfreq(b.shape[0])[:, None], np.fft.rfftfreq(b.shape[1])[None, :]
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (fx * fx + fy * fy))
    return np.fft.irfft2(np.fft.rfft2(b) * g, s=b.shape)[p:-p, p:-p]

def seamless(a):
    for axis in (0, 1):
        n = a.shape[axis]
        t = np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / (n * .18), 0, 1)
        wa = (t * t * (3 - 2 * t)).reshape((n, 1, 1) if axis == 0 else (1, n, 1))
        wb = 1 - wa
        a = (wa * a + wb * np.roll(a, n // 2, axis)) / np.sqrt(wa * wa + wb * wb)
    return a

def resize(a, w, h):
    s = max(a.shape[1] / w, a.shape[0] / h)
    if s > 1: a = np.dstack([blur(a[..., c], s * .45) for c in range(3)])
    y = np.arange(h) * a.shape[0] // h; x = np.arange(w) * a.shape[1] // w
    return a[y][:, x]

os.makedirs(OUT, exist_ok=True)
previews = []
with tempfile.TemporaryDirectory() as tmp:
    for name, (photo, rect, (x0, y0, x1, y1), (w, h), mean, contrast) in SRC.items():
        a = load(photo, rect, tmp)[y0:y1, x0:x1]
        lum = a @ np.array([.2126, .7152, .0722])
        low = np.maximum(blur(lum, min(a.shape[:2]) / 7), 1e-3)     # de-lighting: via gradienti e ombre larghe
        d = a / low[..., None]
        d -= d.mean((0, 1))
        d /= np.sqrt(np.maximum(blur((d ** 2).mean(2), min(a.shape[:2]) / 5), 1e-6))[..., None] / d.std()
        d = seamless(d)
        t = np.array(mean) / 255
        small = resize(d, w, h)
        if name == 'stone':      # le foto in penombra sono morbide: un po' di nitidezza
            small = small + .7 * (small - np.dstack([blur(small[..., c], 1.6) for c in range(3)]))
        out = np.clip(t + small * t.mean() * contrast, 0, 1)
        img = bpy.data.images.new(name, w, h, alpha=True)
        img.pixels.foreach_set(np.dstack([np.flipud(out), np.ones((h, w))]).astype(np.float32).ravel())
        img.filepath_raw, img.file_format = os.path.join(OUT, name + '.webp'), 'WEBP'
        img.save(quality=80)
        previews.append(np.tile(out, (2, 2, 1))[:: max(1, h // 512 + 1), :: max(1, h // 512 + 1)])
        print('OK', name, os.path.getsize(os.path.join(OUT, name + '.webp')), 'byte')
H = max(p.shape[0] for p in previews)
sheet = np.hstack([np.pad(p, ((0, H - p.shape[0]), (0, 16), (0, 0))) for p in previews])
img = bpy.data.images.new('s', sheet.shape[1], H, alpha=True)
img.pixels.foreach_set(np.dstack([np.flipud(sheet), np.ones(sheet.shape[:2])]).astype(np.float32).ravel())
img.filepath_raw, img.file_format = '/tmp/bf-b/textures.png', 'PNG'
img.save()
