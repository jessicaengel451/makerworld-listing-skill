"""Generate MakerWorld listing images for one print from a JSON spec.

Usage: python images.py spec.json

Outputs into <dir>/makerworld/:
  01_cover_4x3.jpg   2000x1500   main cover (MakerWorld web crops covers to 4:3)
  02_cover_3x4.jpg   1500x2000   portrait cover
  03_real_*.jpg ...  your real photos (metadata stripped, redactions applied) - these come BEFORE the model pictures,
                     matching the upload form order (covers, real photos, model pictures)
  NN_fit_4x3.jpg     2000x1500   top-down fit diagram + key facts
  NN_specs_4x3.jpg   2000x1500   print settings + underside/feet
  NN_what_is_1.5x1.5_4x3.jpg  explains the 1.5 x 1.5 size
  NN_bottle_dimensions_4x3.jpg (if spec has bottle_dims) annotated front/side views
  NN_render_*.jpg    Blender renders (if spec has renders)
(files are renumbered at the end of the run by renumber())
The upload form has two cover slots (4:3 web/app, 3:4 app) and takes 4:3 pictures; every generated image is exactly 4:3 or 3:4.
Usage: python images.py spec.json [--alt]   (--alt applies spec['alt'] overrides, e.g. pills blurred)
"""
import json, os, re, sys
import numpy as np, trimesh
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

BG = (23, 23, 26); CARD = (36, 36, 41); ACCENT = (96, 176, 168)
WHITE = (255, 255, 255); GREY = (190, 190, 196); DARK = (8, 32, 32)
TTC = '/System/Library/Fonts/Avenir Next.ttc'
_names = {}
for _i in range(12):
    try: _names[ImageFont.truetype(TTC, 10, index=_i).getname()[1]] = _i
    except Exception: break


def F(style, size): return ImageFont.truetype(TTC, size, index=_names[style])


def wrap(d, text, font, w):
    out, line = [], ''
    for word in text.split():
        t = (line + ' ' + word).strip()
        if d.textlength(t, font=font) <= w: line = t
        else: out.append(line); line = word
    out.append(line); return out


def para(d, xy, text, font, w, fill, lh=1.3):
    x, y = xy
    for l in wrap(d, text, font, w):
        d.text((x, y), l, font=font, fill=fill); y += int(font.size * lh)
    return y


def rounded_mask(size, r):
    m = Image.new('L', size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], r, fill=255); return m


def paste_fit(canvas, im, box, r=40):
    x0, y0, x1, y1 = box
    f = ImageOps.fit(im, (x1 - x0, y1 - y0), Image.LANCZOS, centering=(0.5, 0.5))
    canvas.paste(f, (x0, y0), rounded_mask(f.size, r))


def badge(d, xy, text, font):
    x, y = xy; w = d.textlength(text, font=font); h = font.size
    d.rounded_rectangle([x, y, x + w + 50, y + h + 26], (h + 26) // 2, fill=ACCENT)
    d.text((x + 25, y + 10), text, font=font, fill=DARK); return y + h + 26


def render(stl, size=700, flip=False, col=ACCENT, az_deg=35, el_deg=38):
    """Small z-buffered software renderer. flip=True shows the underside."""
    m = trimesh.load(stl); v = m.vertices - m.bounds.mean(axis=0)
    if flip: v = v * [1, -1, -1]          # 180 deg about X: no winding change
    N = size * 2; az, el = np.radians(az_deg), np.radians(el_deg)
    Rz = np.array([[np.cos(az), -np.sin(az), 0], [np.sin(az), np.cos(az), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, np.cos(el), -np.sin(el)], [0, np.sin(el), np.cos(el)]])
    R = Rx @ Rz; p = v @ R.T
    fn = m.face_normals * ([1, -1, -1] if flip else [1, 1, 1]); n = fn @ R.T
    sc = N / 105.0; sx = p[:, 0] * sc + N / 2; sy = N / 2 - p[:, 2] * sc; dp = p[:, 1]
    L = np.array([-0.35, -0.75, 0.55]); L /= np.linalg.norm(L)
    zb = np.full((N, N), 1e9); img = np.zeros((N, N, 4), np.uint8)
    sh = np.clip(n @ L, 0, 1) * 0.75 + 0.25
    for fi, (a, b, c) in enumerate(m.faces):
        if n[fi, 1] > 0: continue
        xs = sx[[a, b, c]]; ys = sy[[a, b, c]]
        x0, x1 = int(max(xs.min(), 0)), int(min(xs.max() + 1, N - 1)); y0, y1 = int(max(ys.min(), 0)), int(min(ys.max() + 1, N - 1))
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(den) < 1e-9: continue
        w0 = ((ys[1] - ys[2]) * (X - xs[2]) + (xs[2] - xs[1]) * (Y - ys[2])) / den
        w1 = ((ys[2] - ys[0]) * (X - xs[2]) + (xs[0] - xs[2]) * (Y - ys[2])) / den
        w2 = 1 - w0 - w1; ins = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        z = w0 * dp[a] + w1 * dp[b] + w2 * dp[c]
        sub = zb[y0:y1 + 1, x0:x1 + 1]; upd = ins & (z < sub); sub[upd] = z[upd]
        img[y0:y1 + 1, x0:x1 + 1][upd] = [int(col[0] * sh[fi]), int(col[1] * sh[fi]), int(col[2] * sh[fi]), 255]
    return Image.fromarray(img).resize((size, size), Image.LANCZOS)


def redact(im, boxes, block=None):
    """Pixelate + blur each pixel box [x0,y0,x1,y1] so text is unreadable."""
    for x0, y0, x1, y1 in boxes:
        block = block or max(8, min(26, min(x1 - x0, y1 - y0) // 3))
        reg = im.crop((x0, y0, x1, y1))
        small = reg.resize((max(1, (x1 - x0) // block), max(1, (y1 - y0) // block)), Image.BOX)
        reg = small.resize(reg.size, Image.NEAREST).filter(ImageFilter.GaussianBlur(block / 2))
        im.paste(reg, (x0, y0))
    return im


def load_photo(path, spec):
    im = ImageOps.exif_transpose(Image.open(path)).convert('RGB')   # drops EXIF/GPS on save
    if spec.get('rotate'): im = im.rotate(-spec['rotate'], expand=True)
    if spec.get('redact'): im = redact(im, spec['redact'])
    if spec.get('crop'): im = im.crop(tuple(spec['crop']))
    return im


def topdown(d, cx, cy, s, spec):
    """Top-down diagram: bin outline, pocket, bottle, to scale (s = px per mm)."""
    o = 62.5 * s / 2
    d.rounded_rectangle([cx - o, cy - o, cx + o, cy + o], int(3.75 * s), outline=GREY, width=5)
    pk = spec['pocket']; bw = spec['bottle']; r = pk * s / 2
    if spec['shape'] == 'round':
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ACCENT, width=8)
        br = bw[0] * s / 2; d.ellipse([cx - br, cy - br, cx + br, cy + br], fill=(80, 80, 88), outline=WHITE, width=4)
    else:
        d.rounded_rectangle([cx - r, cy - r, cx + r, cy + r], int(5 * s), outline=ACCENT, width=8)
        bx, by = bw[0] * s / 2, bw[-1] * s / 2
        d.rounded_rectangle([cx - bx, cy - by, cx + bx, cy + by], int(3 * s), fill=(80, 80, 88), outline=WHITE, width=4)
    return o


def explainer(d_, c, O, photo=None, spec=None):
    """06: what does 1.5 x 1.5 mean. Three to-scale mini baseplates + the side-by-side case."""
    d = d_; d.text((70, 55), 'What does 1.5 × 1.5 mean?', font=F('Heavy', 84), fill=WHITE)
    d.text((72, 165), 'Gridfinity is built on 42 mm cells. A bin size counts cells across and deep.', font=F('Regular', 42), fill=GREY)
    cell = 150
    cards = [('1 × 1', '42 mm', 'Exactly one cell.', 1.0, GREY), ('1.5 × 1.5', '63 mm', 'One cell plus half of each neighbour.', 1.5, ACCENT), ('2 × 2', '84 mm', 'Four whole cells.', 2.0, GREY)]
    for i, (t, mm, note, n, col) in enumerate(cards):
        x = 70 + i * 630; d.rounded_rectangle([x, 260, x + 600, 980], 40, fill=CARD, outline=col if col == ACCENT else None, width=6)
        gx, gy = x + 75, 300
        for r in range(3):
            for k in range(3):
                d.rounded_rectangle([gx + k * cell + 4, gy + r * cell + 4, gx + (k + 1) * cell - 4, gy + (r + 1) * cell - 4], 14, fill=(52, 52, 60))
        ov = Image.new('RGBA', c.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        od.rounded_rectangle([gx + 4, gy + 4, gx + n * cell - 4, gy + n * cell - 4], 18, fill=col + (215,), outline=WHITE + (255,), width=4)
        c.paste(Image.alpha_composite(c.convert('RGBA'), ov).convert('RGB'))
        d = ImageDraw.Draw(c)
        d.text((x + 40, 770), t, font=F('Heavy', 60), fill=col if col == ACCENT else WHITE); d.text((x + 560, 786), mm, font=F('Demi Bold', 40), fill=GREY, anchor='ra')
        para(d, (x + 40, 855), note, F('Regular', 36), 520, WHITE)
    d.rounded_rectangle([70, 1010, 1930, 1430], 40, fill=CARD)
    cell2 = 180; gx, gy = 110, 1040
    for r in range(2):
        for k in range(3):
            d.rounded_rectangle([gx + k * cell2 + 4, gy + r * cell2 + 4, gx + (k + 1) * cell2 - 4, gy + (r + 1) * cell2 - 4], 14, fill=(52, 52, 60))
    ov = Image.new('RGBA', c.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    for j in range(2):
        od.rounded_rectangle([gx + j * 1.5 * cell2 + 4, gy + 4, gx + (j + 1) * 1.5 * cell2 - 4, gy + 1.5 * cell2 - 4], 18, fill=(ACCENT if j == 0 else (70, 140, 134)) + (215,), outline=WHITE + (255,), width=4)
    c.paste(Image.alpha_composite(c.convert('RGBA'), ov).convert('RGB')); d = ImageDraw.Draw(c)
    tx = 690; tw = 390 if photo else 1200
    y2 = para(d, (tx, 1050), 'Two side by side fill exactly 3 cells', F('Heavy', 46 if photo else 56), tw, ACCENT, 1.1)
    para(d, (tx, y2 + 18), 'One alone leaves a half-cell strip beside it. Nine half-size feet let it sit on any half-cell offset.', F('Regular', 32 if photo else 36), tw, GREY)
    if photo: paste_fit(c, photo, (1110, 1040, 1900, 1400), 30)
    c.save(os.path.join(O, '05_what_is_1.5x1.5_4x3.jpg'), quality=92)


def _arrow(d, x0, x1, y, col, w=6, head=26):
    d.line([(x0, y), (x1, y)], fill=col, width=w)
    for x, sgn in ((x0, 1), (x1, -1)):
        d.polygon([(x, y), (x + sgn * head, y - head // 2), (x + sgn * head, y + head // 2)], fill=col)
        d.line([(x, y - 40), (x, y + 40)], fill=col, width=w)


def bottle_dims(bd, D, O, n, spec):
    """06: ortho front/side Blender views of the bottle with mm arrows. Pixel mapping comes from the render
    setup (ortho_scale 120 mm over the image height, z=51 mm at the vertical centre)."""
    INK = (22, 52, 52); ppm = bd['ppm']; cx = bd['cx']
    def annotate(path, dim, label):
        im = Image.open(os.path.join(D, path)).convert('RGB'); d = ImageDraw.Draw(im)
        y = im.height // 2 - (bd['arrow_z'] - 51) * ppm; half = dim / 2 * ppm
        d.line([(cx - half, y - 200), (cx - half, y + 40)], fill=INK, width=3); d.line([(cx + half, y - 200), (cx + half, y + 40)], fill=INK, width=3)
        _arrow(d, cx - half, cx + half, y, INK)
        f = F('Heavy', 62); t = '%s mm' % dim
        d.text((cx, y + 52), t, font=f, fill=INK, anchor='mt')
        return im
    c = Image.new('RGB', (2000, 1500), BG); d = ImageDraw.Draw(c)
    d.text((70, 55), bd.get('title', 'Measured across the bottle body'), font=F('Heavy', 84), fill=WHITE)
    d.text((72, 165), bd.get('sub', ''), font=F('Regular', 42), fill=GREY)
    for i, (path, dim, cap) in enumerate((( bd['front'], bd['w'], 'front'), (bd['side'], bd['d'], 'side'))):
        x = 70 + i * 960; d.rounded_rectangle([x, 260, x + 910, 1430], 40, fill=CARD)
        im = annotate(path, dim, cap); im = im.resize((int(im.width * 0.9), int(im.height * 0.9)), Image.LANCZOS)
        c.paste(im, (x + (910 - im.width) // 2, 290), rounded_mask(im.size, 30))
        d.text((x + 455, 1385), 'Bottle, %s view' % cap, font=F('Demi Bold', 36), fill=GREY, anchor='mm')
    c.save(os.path.join(O, '%02d_bottle_dimensions_4x3.jpg' % n), quality=92)


def main(spec_path, alt=False):
    spec = json.load(open(spec_path))
    if alt: spec = {**spec, **spec['alt']}
    D = spec['dir']; O = os.path.join(D, spec.get('out_dir', 'makerworld')); os.makedirs(O, exist_ok=True)
    for f in os.listdir(O):
        if f.endswith('.jpg'): os.remove(os.path.join(O, f))   # only regenerated images
    stl = os.path.join(D, spec['stl'])
    top = render(stl, 1100); under = render(stl, 1100, flip=True, el_deg=38)
    photos = {}
    for p in spec.get('photos', []):
        im = load_photo(os.path.join(D, p['src']), p); photos[p['out']] = im
        if p.get('save', True): im.save(os.path.join(O, p['out'] + '.jpg'), quality=92)
    cover = photos.get(spec.get('cover_photo'))
    title, sub, bdg = spec['title'], spec['subtitle'], spec.get('badge', 'FITS STANDARD 42 MM BASEPLATES')

    # 01 cover 4:3
    c = Image.new('RGB', (2000, 1500), BG); d = ImageDraw.Draw(c)
    if cover: paste_fit(c, cover, (1090, 70, 1930, 1430))
    else:
        d.rounded_rectangle([1090, 70, 1930, 1430], 40, fill=CARD)
        c.paste(top.resize((840, 840), Image.LANCZOS), (1090, 300), top.resize((840, 840), Image.LANCZOS))
    y = para(d, (80, 90), title, F('Heavy', 112), 960, WHITE, 1.08)
    y = para(d, (84, y + 25), sub, F('Regular', 50), 900, GREY)
    y = badge(d, (80, y + 35), bdg, F('Demi Bold', 38))
    d.rounded_rectangle([70, 1010, 1010, 1430], 36, fill=CARD)
    c.paste(top.resize((400, 400), Image.LANCZOS), (90, 1030), top.resize((400, 400), Image.LANCZOS))
    yy = 1048
    for k, v in spec['cover_stats']:
        d.text((520, yy), v, font=F('Heavy', 50), fill=ACCENT); d.text((520, yy + 56), k, font=F('Regular', 32), fill=GREY); yy += 122
    c.save(os.path.join(O, '01_cover_4x3.jpg'), quality=92)

    # 02 cover 3:4
    if cover:
        c = ImageOps.fit(cover, (1500, 2000), Image.LANCZOS)
        g = Image.new('L', (1, 2000), 0)
        for yy in range(2000): g.putpixel((0, yy), int(235 * max(0, 1 - yy / 720) ** 0.8))
        c.paste(Image.new('RGB', (1500, 2000), (10, 10, 12)), (0, 0), g.resize((1500, 2000)))
    else:
        c = Image.new('RGB', (1500, 2000), BG)
        c.paste(top.resize((1400, 1400), Image.LANCZOS), (50, 560), top.resize((1400, 1400), Image.LANCZOS))
    d = ImageDraw.Draw(c)
    y = para(d, (70, 70), title, F('Heavy', 100), 1360, WHITE, 1.08)
    y = para(d, (74, y + 18), sub, F('Regular', 46), 1350, (235, 235, 238))
    badge(d, (70, y + 28), bdg, F('Demi Bold', 36))
    c.save(os.path.join(O, '02_cover_3x4.jpg'), quality=92)

    # 04 fit diagram 4:3
    c = Image.new('RGB', (2000, 1500), BG); d = ImageDraw.Draw(c)
    d.text((70, 55), spec['fit_title'], font=F('Heavy', 84), fill=WHITE)
    d.text((72, 165), spec['fit_sub'], font=F('Regular', 42), fill=GREY)
    d.rounded_rectangle([70, 260, 1010, 1430], 40, fill=CARD)
    topdown(d, 540, 845, 12.6, spec)
    d.text((540, 1340), 'Top view, drawn to scale', font=F('Regular', 34), fill=GREY, anchor='mm')
    d.rounded_rectangle([1050, 260, 1930, 1430], 40, fill=CARD)
    yy = 310
    for k, v, note in spec['fit_rows']:
        d.text((1100, yy), v, font=F('Heavy', 70), fill=ACCENT); d.text((1100, yy + 80), k, font=F('Demi Bold', 38), fill=WHITE)
        para(d, (1100, yy + 128), note, F('Regular', 32), 780, GREY, 1.25); yy += 275
    c.save(os.path.join(O, '03_fit_4x3.jpg'), quality=92)

    # 05 specs 4:3
    c = Image.new('RGB', (2000, 1500), BG); d = ImageDraw.Draw(c)
    d.text((70, 55), 'Print it as loaded', font=F('Heavy', 84), fill=WHITE)
    d.text((72, 165), 'No supports. Feet down, as the file opens in Bambu Studio.', font=F('Regular', 42), fill=GREY)
    d.rounded_rectangle([70, 260, 960, 1430], 40, fill=CARD)
    yy = 300
    for k, v in spec['specs']:
        d.text((110, yy), k, font=F('Regular', 34), fill=GREY); d.text((110, yy + 40), v, font=F('Heavy', 48), fill=WHITE); yy += 118
    d.rounded_rectangle([1000, 260, 1930, 1430], 40, fill=CARD)
    ph = photos.get(spec.get('underside_photo'))
    if ph: paste_fit(c, ph, (1030, 290, 1900, 1010), 30)
    else: c.paste(under.resize((860, 860), Image.LANCZOS), (1035, 190), under.resize((860, 860), Image.LANCZOS))
    d.text((1040, 1060), 'Half-size feet', font=F('Heavy', 56), fill=ACCENT)
    para(d, (1040, 1140), 'Nine 21 mm feet in a 3 × 3 pattern drop into any standard 42 mm Gridfinity baseplate, on a half-cell offset.', F('Regular', 36), 850, WHITE)
    c.save(os.path.join(O, '04_specs_4x3.jpg'), quality=92)
    # 06 explainer (4:3)
    c = Image.new('RGB', (2000, 1500), BG)
    explainer(ImageDraw.Draw(c), c, O, photos.get(spec.get('explainer_photo')))
    n = 6
    if spec.get('bottle_dims'):
        bottle_dims(spec['bottle_dims'], D, O, n, spec); n += 1
    for k, title_ in (spec.get('renders') or {}).items():
        im = Image.open(os.path.join(D, title_)).convert('RGB'); im = ImageOps.fit(im, (2000, 1500), Image.LANCZOS)
        im.save(os.path.join(O, '%02d_render_%s_4x3.jpg' % (n, k)), quality=92); n += 1
    renumber(O)
    for f in sorted(os.listdir(O)):
        if f.endswith('.jpg'): print(f, Image.open(os.path.join(O, f)).size)


def renumber(O):
    """Name files in upload-form order: covers, then real photos, then model pictures (graphics/renders)."""
    names = [f for f in os.listdir(O) if f.endswith('.jpg')]
    covers = sorted(f for f in names if '_cover_' in f)
    real = sorted(f for f in names if f.startswith('real_'))
    pics = sorted(f for f in names if f not in covers and f not in real)
    plan = []
    for f in covers: plan.append((f, f))                       # 01_cover_4x3, 02_cover_3x4 keep their numbers
    n = len(covers) + 1
    for f in real: plan.append((f, '%02d_real_%s' % (n, re.sub(r'^real_\d+_', '', f)))); n += 1
    for f in pics: plan.append((f, '%02d_%s' % (n, re.sub(r'^\d+_', '', f)))); n += 1
    for old, new in plan: os.rename(os.path.join(O, old), os.path.join(O, new + ('' if new.endswith('.jpg') else '.jpg')))


if __name__ == '__main__':
    main(sys.argv[1], '--alt' in sys.argv)
