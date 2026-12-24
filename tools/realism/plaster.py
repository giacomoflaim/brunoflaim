# Foto -> mappa di rilievo dell'intonaco (grigio, ripetibile, 512 px = 2 m).
# Uso: Blender --background --factory-startup --python tools/realism/plaster.py -- "<cartella foto primo piano>"
# Richiede sips (macOS) per leggere gli HEIC. Le foto originali restano fuori dal repo.
import bpy, numpy as np, os, subprocess, sys, tempfile

PHOTOS = sys.argv[sys.argv.index('--') + 1]
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'realism')
# ritagli 1000x1000 di solo intonaco, in pixel del sensore (offset y, offset x)
CROPS = [('IMG_8710', 1361, 605), ('IMG_8711', 1500, 450)]
SIZE = 512

def crop(name, oy, ox, tmp):
    full, cut = os.path.join(tmp, name + '.jpg'), os.path.join(tmp, name + '-c.png')
    subprocess.run(['sips', '-s', 'format', 'jpeg', os.path.join(PHOTOS, name + '.HEIC'), '--out', full], check=True, capture_output=True)
    subprocess.run(['sips', '-c', '1000', '1000', '--cropOffset', str(oy), str(ox), '-s', 'format', 'png', full, '--out', cut], check=True, capture_output=True)
    img = bpy.data.images.load(cut)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)
    return a[..., 0] * .2126 + a[..., 1] * .7152 + a[..., 2] * .0722

def blur(a, sigma):
    """sfocatura gaussiana con bordi a specchio (via FFT)"""
    p = int(3 * sigma) + 1
    b = np.pad(a, p, mode='reflect')
    fy, fx = np.fft.fftfreq(b.shape[0])[:, None], np.fft.rfftfreq(b.shape[1])[None, :]
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (fx * fx + fy * fy))
    return np.fft.irfft2(np.fft.rfft2(b) * g, s=b.shape)[p:-p, p:-p]

def delight(lum):
    """de-lighting: divide per la versione molto sfocata, poi normalizza il contrasto locale"""
    d = lum / np.maximum(blur(lum, 45), 1e-3) - 1
    d = blur(d, 4.5) - blur(d, 40)                      # banda utile: toglie rumore JPEG e gradienti residui
    d /= np.sqrt(np.maximum(blur(d * d, 90), 1e-8))     # stessa ruvidità in tutto il ritaglio
    return np.clip(d, -3, 3)

def seamless(a):
    """un asse alla volta: somma con se stessa traslata di mezzo periodo, mantenendo la varianza"""
    for axis in (0, 1):
        n = a.shape[axis]
        t = np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n)) / (n * .3), 0, 1)
        wa = np.expand_dims(t * t * (3 - 2 * t), 1 - axis)
        wb = 1 - wa
        a = (wa * a + wb * np.roll(a, n // 2, axis)) / np.sqrt(wa * wa + wb * wb)
    return a

def save(path, gray, fmt, quality=90):
    h, w = gray.shape
    img = bpy.data.images.new('o', w, h, alpha=True)
    img.pixels.foreach_set(np.dstack([gray] * 3 + [np.ones_like(gray)]).astype(np.float32).ravel())
    img.filepath_raw, img.file_format = path, fmt
    img.save(quality=quality)

os.makedirs(OUT, exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    a, b = (seamless(delight(crop(*c, tmp))) for c in CROPS)
mix = a * .8 + np.rot90(b, 1) * .6
idx = (np.linspace(0, mix.shape[0], SIZE, endpoint=False)).astype(int)
fy, fx = np.fft.fftfreq(mix.shape[0])[:, None], np.fft.rfftfreq(mix.shape[1])[None, :]
small = np.fft.irfft2(np.fft.rfft2(mix) * np.exp(-2 * (np.pi * 1.4) ** 2 * (fx * fx + fy * fy)), s=mix.shape)[idx][:, idx]
height = np.clip(.5 + small / (small.std() * 6), 0, 1)
save(os.path.join(OUT, 'plaster-height.webp'), height, 'WEBP', 88)
save('/tmp/bf-ref/plaster-2x2.png', np.tile(height, (2, 2)), 'PNG')
print('OK', os.path.getsize(os.path.join(OUT, 'plaster-height.webp')), 'byte')
