"""Render a Nocto Explica video from narration parts + a shot plan.

usage: python3 animar.py videos/01_luna [--preview N_PARTS]
"""
import json, subprocess, sys, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
VID = os.path.join(ROOT, sys.argv[1])
PREVIEW = int(sys.argv[sys.argv.index('--preview') + 1]) if '--preview' in sys.argv else None
FPS, W, H, SR = 30, 1920, 1080, 44100
sys.path.insert(0, VID)
from plan import PLAN, TITLE, END  # noqa: E402

FB = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
FX = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'
NAVY, ORANGE, LAV = (34, 37, 78), (226, 118, 44), (226, 223, 247)


def P(*a):
    return os.path.join(ROOT, *a)


def rgba(path):
    im = Image.open(P(path)).convert('RGBA')
    if 'personaje' in path:  # soften the whitish halo left around the lantern glow
        a = np.array(im).astype(float)
        r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
        warm = (b < r - 20) & (np.minimum(np.minimum(r, g), b) > 150)
        wh = np.clip((np.minimum(np.minimum(r, g), b) - 150) / 90, 0, 1)
        a[..., 3] = np.where(warm, al * (1 - 0.85 * wh), al)
        im = Image.fromarray(a.astype(np.uint8), 'RGBA')
    return im


# ---------- assets ----------
BG = {
    'e': rgba('escenarios/estudio.png'),
    's': rgba('escenarios/estudio_sin_luna.png'),
    'o': rgba('escenarios/observatorio.png'),
    'm': rgba('escenarios/fondo_miniaturas.png'),
}
PICO_SHIFT = {'pico_0_cerrado': 0, 'pico_1_poco': -4, 'pico_2_medio': 0, 'pico_3_abierto': 4}
PICO = []
for k, dx in PICO_SHIFT.items():
    im = rgba(f'personaje/pico/{k}.png')
    c = Image.new('RGBA', (620, 760))
    c.alpha_composite(im, (10 + dx, 0))
    PICO.append(c)
_bl = rgba('personaje/pico/parpadeo.png')
PICO_BLINK = Image.new('RGBA', (620, 760))
PICO_BLINK.alpha_composite(_bl, (10, 0))


def blinking(t):
    """short blink roughly every 3-5 s"""
    period = 3.9
    ph = (t + 1.7 * math.sin(t / 7.3)) % period
    return ph < 0.13


STAND_H = 640                      # on-screen height of standing Nocto
S_PICO = STAND_H / 740
S_POSE = STAND_H / 528
S_EXPR = 1.65
ANCHOR = (430, 1045)               # feet position (bottom centre)


def pose(name):
    return rgba(f'personaje/poses/{name}.png')


def expr(name):
    return rgba(f'personaje/expresiones/{name}.png')


_cache = {}
APOYO = {}


def scaled(key, im, sx, sy):
    k = (key, round(sx, 3), round(sy, 3))
    if k not in _cache:
        if len(_cache) > 400:
            _cache.clear()
        _cache[k] = im.resize((max(1, int(im.width * sx)), max(1, int(im.height * sy))), Image.BILINEAR)
    return _cache[k]


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, f, maxw):
    lines = []
    for para in text.split('\n'):
        cur = ''
        for w_ in para.split(' '):
            t = (cur + ' ' + w_).strip()
            if draw.textlength(t, font=f) <= maxw:
                cur = t
            else:
                lines.append(cur)
                cur = w_
        lines.append(cur)
    return lines


def make_card(text, accent=False):
    big = text.startswith('!')
    text = text.lstrip('!')
    f = font(FB if big else FX, 78 if big else 50)
    tmp = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    lines = wrap(tmp, text, f, 660)
    lh = int(f.size * 1.22)
    w = int(max(tmp.textlength(l, font=f) for l in lines)) + 110
    h = lh * len(lines) + 70
    im = Image.new('RGBA', (w + 16, h + 16))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 12, w + 10, h + 12), 34, fill=(0, 0, 0, 90))
    fill = ORANGE + (245,) if accent else LAV + (240,)
    d.rounded_rectangle((0, 0, w, h), 34, fill=fill, outline=NAVY + (255,), width=5)
    if not accent:
        d.rounded_rectangle((26, 30, 38, h - 30), 6, fill=ORANGE + (255,))
    for i, l in enumerate(lines):
        d.text((62 if not accent else 55, 34 + i * lh), l, font=f, fill=(255, 255, 255) if accent else NAVY)
    return im


# ---------- gesture rig (body + moving wings + swinging lantern) ----------
S_RIG = STAND_H / 888
_RW = 0.60 * S_RIG                       # wing scale relative to the rig body
RIG = {}
for g in ['centro', 'der', 'arriba']:
    for k in range(4):
        im = rgba(f'personaje/rig/frames/{g}_{k}.png')
        RIG[(g, k)] = im.resize((round(im.width * S_RIG), round(im.height * S_RIG)), Image.LANCZOS)
_b = rgba('personaje/rig/frames/parpadeo.png')
RIG_BLINK = _b.resize((round(_b.width * S_RIG), round(_b.height * S_RIG)), Image.LANCZOS)
_w = rgba('personaje/rig/ala_izq.png')
WING_L = _w.resize((round(_w.width * _RW), round(_w.height * _RW)), Image.LANCZOS)
WING_R = WING_L.transpose(Image.FLIP_LEFT_RIGHT)
PIV_L = (630 * _RW, 200 * _RW)
PIV_R = (WING_L.width - PIV_L[0], PIV_L[1])
HAND_L = (330 * _RW, 175 * _RW)
HAND_R = (WING_L.width - HAND_L[0], HAND_L[1])
_l = rgba('personaje/rig/linterna.png')
LANT = _l.resize((round(_l.width * S_RIG * 1.05), round(_l.height * S_RIG * 1.05)), Image.LANCZOS)
LANT_TOP = (LANT.width * 0.51, 0)
BW, BH = RIG[('centro', 0)].size
CW, CH = BW + 2 * WING_L.width + 40, BH + 60
BX, BY = (CW - BW) // 2, CH - BH
SH_L = (BX + 110 * S_RIG, BY + 470 * S_RIG)
SH_R = (BX + 540 * S_RIG, BY + 470 * S_RIG)


def _glow(r=150):
    g = Image.new('RGBA', (2 * r, 2 * r))
    a = np.zeros((2 * r, 2 * r))
    yy, xx = np.mgrid[0:2 * r, 0:2 * r]
    d = np.hypot(xx - r, yy - r) / r
    a = np.clip(1 - d, 0, 1) ** 2 * 120
    arr = np.dstack([np.full_like(a, 255), np.full_like(a, 170), np.full_like(a, 70), a]).astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')


GLOW = _glow()


def _rot_point(p, c, ang):
    t = math.radians(ang)
    dx, dy = p[0] - c[0], p[1] - c[1]
    return (c[0] + dx * math.cos(t) + dy * math.sin(t), c[1] - dx * math.sin(t) + dy * math.cos(t))


def _place(canvas, w, piv, ang, at):
    R = int(math.hypot(w.width, w.height)) + 4
    big = Image.new('RGBA', (2 * R, 2 * R))
    big.paste(w, (int(R - piv[0]), int(R - piv[1])), w)
    r = big.rotate(ang, resample=Image.BICUBIC)
    canvas.alpha_composite(r, (int(at[0] - R), int(at[1] - R)))
    return R


def rig_frame(lt, lvl, gaze='centro', ang_l=72, ang_r=72, blink=False, lantern=True):
    """viewer-left wing = WING_L (angle 0 = pointing left), viewer-right = WING_R (mirrored)"""
    cv = Image.new('RGBA', (CW, CH))
    _place(cv, WING_L, PIV_L, ang_l, SH_L)
    _place(cv, WING_R, PIV_R, -ang_r, SH_R)
    cv.alpha_composite(RIG_BLINK if blink else RIG[(gaze, lvl)], (BX, BY))
    if lantern:
        # hand position of the viewer-right wing after rotation
        hx = SH_R[0] + (HAND_R[0] - PIV_R[0])
        hy = SH_R[1] + (HAND_R[1] - PIV_R[1])
        hx, hy = _rot_point((hx, hy), SH_R, -ang_r)
        sw = 7 * math.sin(lt * 2.4) + 4 * math.sin(lt * 5.1)
        R = int(math.hypot(LANT.width, LANT.height)) + 2
        big = Image.new('RGBA', (2 * R, 2 * R))
        big.paste(LANT, (int(R - LANT_TOP[0]), int(R - LANT_TOP[1])), LANT)
        big = big.rotate(sw, resample=Image.BICUBIC)
        fl = 0.75 + 0.25 * math.sin(lt * 13) * math.sin(lt * 7.7)
        gl = GLOW.copy()
        gl.putalpha(gl.getchannel('A').point(lambda v: int(v * fl)))
        cx, cy = _rot_point((hx, hy + LANT.height * 0.62), (hx, hy), sw)
        cv.alpha_composite(gl, (int(cx - GLOW.width / 2), int(cy - GLOW.height / 2)))
        cv.alpha_composite(big, (int(hx - R), int(hy - R)))
    return cv


def ease_io(x):
    x = min(max(x, 0), 1)
    return x * x * (3 - 2 * x)


def gesture_angles(seg, sh, lt, p0, p1, card_t):
    """wing angles from speech energy + per-shot gestures"""
    fi = min(int(lt * FPS), len(seg['energy']) - 1)
    e = seg['energy'][fi]
    sl = 0.5 + 0.5 * math.sin(lt * 1.9)
    al = 72 - 38 * e * sl - 4 * math.sin(lt * 1.3)
    ar = 72 - 38 * e * (1 - sl) - 4 * math.sin(lt * 1.1 + 1)
    g = sh.get('gesto')
    if g == 'abrir':
        k = ease_io((lt - p0) / 0.35) * ease_io((p0 + 2.2 - lt) / 0.4)
        al, ar = al + (-15 - al) * k, ar + (-15 - ar) * k
    elif g == 'saludo':
        k = ease_io((lt - p0) / 0.3) * ease_io((p0 + 2.4 - lt) / 0.3)
        al = al + (-35 + 22 * math.sin((lt - p0) * 11) - al) * k
    if card_t is not None and not g:
        k = ease_io((lt - card_t + 0.1) / 0.3) * ease_io((card_t + 1.4 - lt) / 0.35)
        ar = ar + (-12 - ar) * k
    return al, ar


def put_img(frame, im, scale, lt, t0, anchor, breathe=True, bob=0.0):
    s = scale * pop(lt, t0)
    sy = s * (1 + (0.012 * math.sin(2 * math.pi * lt / 2.4) if breathe else 0))
    c = im.resize((max(1, int(im.width * s)), max(1, int(im.height * sy))), Image.BILINEAR)
    frame.paste(c, (int(anchor[0] - c.width / 2), int(anchor[1] - c.height - bob)), c)


def draw_rig(frame, seg, sh, lt, p0, p1, t_switch, scale=1.0, anchor=ANCHOR, card_t=None):
    fi = int(lt * FPS)
    lvl = seg['mouth'][fi] if fi < len(seg['mouth']) else 0
    gaze = sh.get('mira', 'centro')
    if card_t is not None and card_t - 0.1 <= lt <= card_t + 1.6:
        gaze = 'der'
    al, ar = gesture_angles(seg, sh, lt, p0, p1, card_t)
    im = rig_frame(lt, lvl, gaze, al, ar, blink=blinking(lt) and gaze == 'centro')
    put_img(frame, im, scale, lt, t_switch, (anchor[0], anchor[1] + 8 * scale), bob=3 * (lvl > 0) * scale)


# walking entrance
WALK = []
for k in range(4):
    im = rgba(f'personaje/caminar/paso{k}.png')
    WALK.append(im)
S_WALK = STAND_H / 684


def draw_walk(frame, lt, dur, anchor=ANCHOR):
    x = -250 + (anchor[0] + 250) * ease((lt / dur) * 1.0) if lt < dur else anchor[0]
    im = WALK[int(lt / 0.14) % 4]
    c = scaled('walk%d' % (int(lt / 0.14) % 4), im, S_WALK, S_WALK)
    frame.paste(c, (int(x - c.width / 2), int(anchor[1] - c.height)), c)


# chalkboard
PIZ = [rgba(f'personaje/rig/frames/pizarra_{k}.png') for k in range(4)]
PIZ_BOARD = (959, 86, 1597, 974)
S_PIZ = 0.80


def draw_board(frame, seg, sh, lt, p0, p1):
    fi = int(lt * FPS)
    lvl = seg['mouth'][fi] if fi < len(seg['mouth']) else 0
    im = PIZ[lvl]
    s = S_PIZ * pop(lt, p0)
    sy = s * (1 + 0.006 * math.sin(2 * math.pi * lt / 2.4))
    c = scaled('piz%d' % lvl, im, s, sy)
    x0, y0 = int(W / 2 - c.width / 2), int(1060 - c.height)
    frame.paste(c, (x0, y0), c)
    bx0, by0, bx1, by1 = [v * s for v in PIZ_BOARD]
    bx0, bx1, by0, by1 = bx0 + x0, bx1 + x0, by0 + y0, by1 + y0
    text = sh['pizarra']
    d = ImageDraw.Draw(frame)
    size = sh.get('psize', 86)
    f = font(FX, size)
    lines = wrap(d, text, f, (bx1 - bx0) - 60)
    lh = int(size * 1.18)
    ty = (by0 + by1) / 2 - lh * len(lines) / 2
    shown = int(len(text) * ease_io((lt - p0 - 0.4) / 1.4))
    cnt = 0
    for i, l in enumerate(lines):
        vis = l[:max(0, shown - cnt)]
        cnt += len(l) + 1
        if not vis:
            continue
        w = d.textlength(l, font=f)
        col = (255, 196, 120) if i == len(lines) - 1 and len(lines) > 1 else (238, 238, 228)
        d.text(((bx0 + bx1) / 2 - w / 2, ty + i * lh), vis, font=f, fill=col)


# twinkling sparkles over scenes
_rng = np.random.default_rng(3)
SPARK = [(_rng.uniform(0, W), _rng.uniform(0, H * 0.75), _rng.uniform(0, 6.28), _rng.uniform(1.5, 3.5),
          _rng.uniform(0.5, 1.5)) for _ in range(28)]


def sparkles(frame, lt):
    d = ImageDraw.Draw(frame)
    for x, y, ph, r, sp in SPARK:
        a = 0.5 + 0.5 * math.sin(lt * sp * 2 + ph)
        if a < 0.35:
            continue
        yy = (y - lt * 6 * sp) % (H * 0.75)
        rr = r * a
        c = (255, 236, 190, int(200 * a))
        d.ellipse((x - rr, yy - rr, x + rr, yy + rr), fill=c)
        if a > 0.85:
            d.line((x - rr * 3, yy, x + rr * 3, yy), fill=c, width=1)
            d.line((x, yy - rr * 3, x, yy + rr * 3), fill=c, width=1)


def shake(frame, lt, t0, dur=0.6, amp=14):
    if not (t0 <= lt < t0 + dur):
        return frame
    k = 1 - (lt - t0) / dur
    dx = int(amp * k * math.sin(lt * 61))
    dy = int(amp * k * math.cos(lt * 47))
    out = Image.new('RGBA', frame.size, (0, 0, 0, 255))
    out.paste(frame, (dx, dy))
    return out


# ---------- word timing, beats and subtitles ----------
import unicodedata


def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    return ''.join(c for c in w if c.isalnum() and unicodedata.category(c) != 'Mn')


def prepare_seg(seg, text):
    i = seg['i']
    tf = os.path.join(VID, 'tiempos', f'parte{i + 1}.json')
    spec = seg['spec']
    words = []
    if os.path.exists(tf):
        d = json.load(open(tf))
        chars = d['characters']
        paras = text.split('\n\n')
        st, pos = [], 0
        for p in paras:
            idx = text.index(p, pos)
            j = idx
            while j < len(chars) and not chars[j]['text'].strip():
                j += 1
            st.append(chars[j]['start'] if st else 0.0)
            pos = idx + len(p)
        seg['pstart'] = st
        words = [(w['text'].strip(), w['start'], w['end']) for w in d['words'] if w['text'].strip()]
    seg['words'] = words
    # flatten shots with beats
    flat = []
    for k, sh in enumerate(spec['shots']):
        base = {kk: v for kk, v in sh.items() if kk != 'beats'}
        flat.append([seg['pstart'][k], base, k])
        for kw, bspec in sh.get('beats', []):
            tb = None
            for wt, ws, we in words:
                if ws >= seg['pstart'][k] - 0.05 and norm(wt).startswith(norm(kw)):
                    tb = ws
                    break
            if tb is None:
                raise SystemExit(f'parte {i + 1}: no encontré la palabra "{kw}"')
            flat.append([tb - 0.08, bspec, k])
    flat.sort(key=lambda x: x[0])
    for j in range(len(flat)):
        t1 = flat[j + 1][0] if j + 1 < len(flat) else seg['dur']
        flat[j].insert(1, t1)
    seg['flat'] = flat           # [t0, t1, spec, paragraph]
    # subtitle chunks
    subs, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 3 or w[0][-1] in '.,?!:;…' or w[0].endswith('...'):
            subs.append(cur)
            cur = []
    if cur:
        subs.append(cur)
    seg['subs'] = [(c[0][1], c[-1][2], c) for c in subs]


SUB_F = None


def draw_subs(frame, seg, lt):
    global SUB_F
    if SUB_F is None:
        SUB_F = (font(FB, 60), font(FB, 68))
    for j, (t0, t1, ch) in enumerate(seg['subs']):
        nxt = seg['subs'][j + 1][0] if j + 1 < len(seg['subs']) else t1 + 0.4
        if t0 - 0.05 <= lt < min(nxt, t1 + 0.5):
            break
    else:
        return
    d = ImageDraw.Draw(frame)
    txts = [w[0].upper() for w in ch]
    fn, fb = SUB_F
    widths = [d.textlength(x, font=fb if (w[1] - 0.03 <= lt < w[2] + 0.06) else fn) for x, w in zip(txts, ch)]
    gap = 22
    x = W / 2 - (sum(widths) + gap * (len(ch) - 1)) / 2
    k = ease((lt - t0) / 0.12)
    y = 958 + (1 - k) * 18
    for x_t, w, wd in zip(txts, ch, widths):
        on = w[1] - 0.03 <= lt < w[2] + 0.06
        f = fb if on else fn
        col = (255, 168, 60) if on else (255, 255, 255)
        d.text((x, y), x_t, font=f, fill=col, stroke_width=9, stroke_fill=(20, 22, 50), anchor='lm')
        x += wd + gap


# ---------- animated diagrams ----------
EARTH = rgba('diagramas/tierra.png')
MOON = rgba('diagramas/luna.png')


def _space_bg():
    a = np.zeros((H, W, 3))
    yy = np.linspace(0, 1, H)[:, None]
    a[...] = (np.array([14, 16, 40]) * (1 - yy) + np.array([34, 28, 70]) * yy)[:, None, :][:, 0, :][:, None, :]
    im = Image.fromarray(a.astype(np.uint8)).convert('RGBA')
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(11)
    for _ in range(420):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.choice([0.8, 1.2, 1.8, 2.4])
        c = int(rng.uniform(150, 255))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(c, c, min(255, c + 20)))
    return im


SPACE = _space_bg()
_sc = {}


def sprite(im, key, r):
    k = (key, int(r))
    if k not in _sc:
        _sc[k] = im.resize((int(2 * r), int(2 * r)), Image.LANCZOS)
    return _sc[k]


def label(d, xy, txt, size=46, col=(255, 255, 255), anchor='mm'):
    d.text(xy, txt, font=font(FX, size), fill=col, stroke_width=6, stroke_fill=(20, 22, 50), anchor=anchor)


def diag_mareas(lt, modo):
    fr = SPACE.copy()
    cx, cy, R = 820, 520, 190
    ang = 20 + lt * 9
    gone = ease(lt / 1.2) if modo == 'sin_luna' else 0.0
    a_axis = R + 75 * (1 - gone) + 18 * gone
    lay = Image.new('RGBA', (700, 700))
    ImageDraw.Draw(lay).ellipse((350 - a_axis, 350 - (R + 12), 350 + a_axis, 350 + (R + 12)), fill=(110, 190, 255, 120))
    lay = lay.rotate(ang, resample=Image.BICUBIC)
    fr.alpha_composite(lay, (cx - 350, cy - 350))
    e = sprite(EARTH, 'e', R)
    fr.alpha_composite(e, (cx - R, cy - R))
    d = ImageDraw.Draw(fr)
    mx = cx + 600 * math.cos(math.radians(ang))
    my = cy - 600 * math.sin(math.radians(ang)) * 0.55
    if gone < 1:
        m = sprite(MOON, 'm', 70).copy()
        if gone > 0:
            m.putalpha(m.getchannel('A').point(lambda v: int(v * (1 - gone))))
        fr.alpha_composite(m, (int(mx - 70), int(my - 70)))
        label(d, (mx, my + 105), 'Luna', 44)
        tx = cx + (a_axis + 30) * math.cos(math.radians(ang))
        ty = cy - (a_axis + 30) * math.sin(math.radians(ang))
        label(d, (tx + 10, ty - 40), 'marea alta', 40, (150, 210, 255))
    else:
        label(d, (cx, cy - R - 70), 'Mareas mucho más pequeñas', 50, (255, 196, 120))
    return fr


def diag_inclinacion(lt, modo):
    fr = SPACE.copy()
    cx, cy, R = 960, 520, 230
    if modo == 'caos':
        tilt = 23 + 26 * math.sin(lt * 1.6) + 12 * math.sin(lt * 3.3)
    else:
        tilt = 23 + 1.2 * math.sin(lt * 0.9)
    e = sprite(EARTH, 'e', R).rotate(-tilt, resample=Image.BICUBIC)
    d = ImageDraw.Draw(fr)
    d.line((cx, cy - R - 150, cx, cy + R + 150), fill=(120, 120, 170), width=3)
    fr.alpha_composite(e, (cx - R, cy - R))
    d = ImageDraw.Draw(fr)
    t = math.radians(tilt)
    L = R + 150
    x0, y0 = cx - L * math.sin(t), cy + L * math.cos(t)
    x1, y1 = cx + L * math.sin(t), cy - L * math.cos(t)
    for k in range(0, 40, 2):
        a0, a1 = k / 40, (k + 1) / 40
        d.line((x0 + (x1 - x0) * a0, y0 + (y1 - y0) * a0, x0 + (x1 - x0) * a1, y0 + (y1 - y0) * a1),
               fill=(255, 168, 60), width=7)
    if modo == 'caos':
        label(d, (cx, 90), '¡Se tambalea sin control!', 60, (255, 120, 90))
    else:
        label(d, (cx + 170, cy - R - 110), '≈ 23°', 64, (255, 196, 120))
        label(d, (cx, 90), 'La Tierra está inclinada', 56)
    return fr


def diag_reloj(lt, modo):
    fr = SPACE.copy()
    d = ImageDraw.Draw(fr)
    cx, cy, R = 700, 540, 270
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(226, 223, 247), outline=(34, 37, 78), width=14)
    for k in range(12):
        a = math.radians(k * 30)
        d.line((cx + (R - 40) * math.sin(a), cy - (R - 40) * math.cos(a), cx + (R - 15) * math.sin(a),
                cy - (R - 15) * math.cos(a)), fill=(34, 37, 78), width=8)
    a = lt * 4.0
    d.line((cx, cy, cx + (R - 70) * math.sin(a), cy - (R - 70) * math.cos(a)), fill=(226, 118, 44), width=14)
    d.line((cx, cy, cx + (R - 130) * math.sin(a / 12), cy - (R - 130) * math.cos(a / 12)), fill=(34, 37, 78), width=16)
    d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=(34, 37, 78))
    if modo == '24':
        h = 22 + 2 * ease(lt / 1.6)
        txt = f'{h:.0f} horas' if lt > 1.6 else f'{h:.1f} horas'
    elif modo == 'giro':
        label(d, (1390, 470), 'Los días se hacen', 70)
        label(d, (1390, 590), 'más largos', 110, (255, 168, 60))
        return fr
    else:
        txt = '~22 horas'
    label(d, (1390, 470), 'Un día =', 70)
    label(d, (1390, 590), txt, 110, (255, 168, 60))
    return fr


def diag_distancia(lt, modo):
    fr = SPACE.copy()
    d = ImageDraw.Draw(fr)
    ex, ey, R = 330, 520, 170
    mx = 1450 + 160 * ease(lt / 7)
    fr.alpha_composite(sprite(EARTH, 'e', R), (ex - R, ey - R))
    fr.alpha_composite(sprite(MOON, 'm', 75), (int(mx - 75), ey - 75))
    d = ImageDraw.Draw(fr)
    y = ey + 230
    d.line((ex, y, mx, y), fill=(255, 255, 255), width=6)
    d.polygon([(mx, y), (mx - 30, y - 18), (mx - 30, y + 18)], fill=(255, 255, 255))
    d.polygon([(ex, y), (ex + 30, y - 18), (ex + 30, y + 18)], fill=(255, 255, 255))
    label(d, ((ex + mx) / 2, y - 50), '384,400 km', 58)
    label(d, ((ex + mx) / 2, ey - 40), '+4 cm cada año  →', 66, (255, 168, 60))
    return fr


DIAG = {'mareas': diag_mareas, 'inclinacion': diag_inclinacion, 'reloj': diag_reloj, 'distancia': diag_distancia}


# ---------- diagrams for the sleep video ----------
BRAIN = None


def _brain():
    global BRAIN
    if BRAIN is None:
        BRAIN = rgba('personaje/anatomia/cerebro.png')
    return BRAIN


def diag_contador(lt, modo):
    """modo 'a-b[-titulo]': counts hours awake from a to b"""
    a, b = [float(x) for x in modo.split('-')[:2]]
    fr = SPACE.copy()
    d = ImageDraw.Draw(fr)
    x = ease_io(lt / 2.2)
    h = a + (b - a) * x
    label(d, (W / 2, 250), 'HORAS SIN DORMIR', 64, (226, 223, 247))
    d.text((W / 2, 520), f'{int(round(h))}', font=font(FB, 300), fill=(255, 168, 60), stroke_width=14,
           stroke_fill=(20, 22, 50), anchor='mm')
    days = h / 24
    label(d, (W / 2, 760), f'≈ {days:.1f} días' if h >= 24 else f'{h:.0f} h', 60)
    bx0, bx1, by = 360, 1560, 880
    d.rounded_rectangle((bx0, by, bx1, by + 40), 20, fill=(60, 58, 100))
    frac = min(h / max(b, 72), 1)
    col = (120, 200, 120) if h < 24 else ((255, 190, 80) if h < 60 else (240, 90, 80))
    d.rounded_rectangle((bx0, by, bx0 + (bx1 - bx0) * frac, by + 40), 20, fill=col)
    return fr


def diag_cerebro(lt, modo):
    fr = SPACE.copy()
    br = _brain()
    s = 0.62 * (1 + 0.015 * math.sin(lt * 2))
    b = br.resize((int(br.width * s), int(br.height * s)), Image.BILINEAR)
    cx, cy = 900, 560
    d = ImageDraw.Draw(fr)
    rng = np.random.default_rng(5)
    if modo == 'archivos':
        fr.alpha_composite(b, (int(cx - b.width / 2), int(cy - b.height / 2)))
        d = ImageDraw.Draw(fr)
        for k in range(7):
            t = (lt * 0.6 + k / 7) % 1
            sx, sy = 1700, 180 + k * 110
            x = sx + (cx - sx) * ease(t)
            y = sy + (cy - 60 - sy) * ease(t)
            a = int(255 * (1 - t))
            d.rounded_rectangle((x - 50, y - 34, x + 50, y + 34), 8, fill=(255, 196, 120, a), outline=(34, 37, 78, a), width=4)
            d.rectangle((x - 50, y - 46, x - 10, y - 34), fill=(255, 196, 120, a))
        label(d, (W / 2, 110), 'Guarda los recuerdos importantes', 58)
    else:  # limpieza
        fr.alpha_composite(b, (int(cx - b.width / 2), int(cy - b.height / 2)))
        d = ImageDraw.Draw(fr)
        wave = ((lt * 0.35) % 1.3) - 0.15
        wx = cx - b.width / 2 + wave * b.width
        ov = Image.new('RGBA', (W, H))
        od = ImageDraw.Draw(ov)
        for i in range(-3, 4):
            od.ellipse((wx - 70 + i * 6, cy - b.height / 2 + 20, wx + 70 + i * 6, cy + b.height / 2 - 40), fill=(110, 190, 255, 26))
        fr.alpha_composite(ov)
        d = ImageDraw.Draw(fr)
        for k in range(46):
            px = cx - b.width * 0.38 + rng.uniform(0, b.width * 0.76)
            py = cy - b.height * 0.32 + rng.uniform(0, b.height * 0.55)
            if px < wx:
                drift = (wx - px) * 1.4
                px += drift
                py -= drift * 0.15
                if px > cx + b.width * 0.7:
                    continue
            r = rng.uniform(5, 10)
            d.ellipse((px - r, py - r, px + r, py + r), fill=(140, 120, 80), outline=(60, 50, 30), width=2)
        label(d, (W / 2, 110), 'El cerebro se limpia mientras duermes', 58, (150, 210, 255))
    return fr


HYP = [(0, 0), (0.15, 1), (0.35, 2), (0.9, 2), (1.1, 1), (1.4, 3), (1.55, 1), (1.9, 2), (2.6, 2), (2.8, 1),
       (3.1, 3), (3.4, 1), (3.7, 2), (4.1, 2), (4.3, 1), (4.7, 3), (5.1, 1), (5.4, 1.6), (5.8, 1), (6.2, 3),
       (6.8, 1), (7.3, 3), (7.8, 0), (8, 0)]


def diag_ciclo(lt, modo):
    fr = SPACE.copy()
    d = ImageDraw.Draw(fr)
    x0, x1, y0 = 560, 1780, 260
    lev = {0: ('Despierto', (226, 223, 247)), 3: ('REM', (255, 168, 60)), 1: ('Ligero', (150, 210, 255)),
           2: ('Profundo', (110, 130, 255))}
    ys = {0: y0, 3: y0 + 150, 1: y0 + 300, 2: y0 + 450}
    for k, (nm, col) in lev.items():
        label(d, (520, ys[k]), nm, 42, col, anchor='rm')
        d.line((x0, ys[k], x1, ys[k]), fill=(60, 58, 100), width=2)

    def yv(v):
        if v == 3:
            return ys[3]
        lo, hi = int(v), min(int(v) + 1, 2)
        return ys[lo] + (ys[hi] - ys[lo]) * (v - lo)
    prog = min(lt / 14.0, 1) * 8
    pts = []
    for (t0, v0), (t1, v1) in zip(HYP, HYP[1:]):
        if t0 > prog:
            break
        te = min(t1, prog)
        pts += [(x0 + (x1 - x0) * t0 / 8, yv(v0)), (x0 + (x1 - x0) * te / 8, yv(v0 if te < t1 else v1))]
    if len(pts) > 1:
        d.line(pts, fill=(255, 255, 255), width=8, joint='curve')
    for (t0, v0), (t1, v1) in zip(HYP, HYP[1:]):
        if v0 == 3 and t0 < prog:
            d.line((x0 + (x1 - x0) * t0 / 8, ys[3], x0 + (x1 - x0) * min(t1, prog) / 8, ys[3]), fill=(255, 168, 60), width=14)
    for hh in range(0, 9, 2):
        label(d, (x0 + (x1 - x0) * hh / 8, y0 + 540), f'{hh} h', 36, (200, 200, 230))
    label(d, (W / 2, 120), 'Una noche de sueño', 60)
    return fr


def _bar_chart(lt, title, items, unit=''):
    fr = SPACE.copy()
    d = ImageDraw.Draw(fr)
    label(d, (W / 2, 150), title, 58)
    base, top = 800, 280
    mx = max(v for _, v, _ in items)
    n = len(items)
    for i, (nm, v, col) in enumerate(items):
        x = W / 2 + (i - (n - 1) / 2) * 420
        hgt = (base - top) * v / mx * ease_io((lt - 0.3 * i) / 1.2)
        d.rounded_rectangle((x - 120, base - hgt, x + 120, base), 18, fill=col)
        label(d, (x, base + 60), nm, 44)
        if hgt > 40:
            label(d, (x, base - hgt - 50), f'{v:g}{unit}', 64, col)
    return fr


def diag_gripa(lt, modo):
    return _bar_chart(lt, 'Probabilidad de enfermarse de gripa',
                      [('7 horas o más', 1, (120, 200, 120)), ('menos de 6 horas', 4, (240, 110, 90))], '×')


def diag_dormir(lt, modo):
    return _bar_chart(lt, '¿Cuántas horas deberías dormir?',
                      [('Adultos', 9, (150, 210, 255)), ('Adolescentes', 10, (255, 168, 60))], ' h')


def diag_alcohol(lt, modo):
    fr = SPACE.copy()
    d = ImageDraw.Draw(fr)
    a = ease_io(lt / 0.6)
    b = ease_io((lt - 1.0) / 0.6)
    c = ease_io((lt - 2.0) / 0.6)
    if a > 0:
        d.rounded_rectangle((180, 330, 820, 750), 36, fill=(226, 223, 247), outline=(34, 37, 78), width=8)
        d.text((500, 470), '17–19 horas', font=font(FB, 80), fill=(34, 37, 78), anchor='mm')
        d.text((500, 600), 'sin dormir', font=font(FX, 64), fill=(34, 37, 78), anchor='mm')
    if b > 0:
        label(d, (W / 2, 540), '=', 160, (255, 168, 60))
    if c > 0:
        d.rounded_rectangle((1100, 330, 1740, 750), 36, fill=(255, 196, 120), outline=(34, 37, 78), width=8)
        d.text((1420, 480), 'Manejas como', font=font(FB, 66), fill=(34, 37, 78), anchor='mm')
        d.text((1420, 590), 'si hubieras bebido', font=font(FX, 56), fill=(34, 37, 78), anchor='mm')
    return fr


DIAG.update({'contador': diag_contador, 'cerebro': diag_cerebro, 'ciclo': diag_ciclo, 'gripa': diag_gripa,
             'dormir': diag_dormir, 'alcohol': diag_alcohol})


def zzz(frame, lt, x, y):
    d = ImageDraw.Draw(frame)
    for k in range(3):
        t = (lt * 0.5 + k / 3) % 1
        size = int(40 + 50 * t)
        a = int(255 * (1 - t))
        d.text((x + 60 * t + k * 10, y - 160 * t), 'Z', font=font(FB, size), fill=(226, 223, 247, a),
               stroke_width=5, stroke_fill=(34, 37, 78, a))


# ---------- animated channel intro (logo) ----------
def draw_intro(frame_unused, seg, sh, lt, p0, p1):
    t = lt - p0
    fr = SPACE.copy()
    # glowing halo behind Nocto
    g = GLOW.resize((900, 900), Image.BILINEAR)
    k = ease(t / 0.8)
    g.putalpha(g.getchannel('A').point(lambda v: int(v * k * (0.85 + 0.15 * math.sin(t * 4)))))
    fr.alpha_composite(g, (W // 2 - 450, 330))
    # rotating light rays
    rays = Image.new('RGBA', (W, H))
    rd_ = ImageDraw.Draw(rays)
    cx, cy = W / 2, 760
    for i in range(14):
        a = math.radians(i * 360 / 14 + t * 18)
        rd_.polygon([(cx, cy), (cx + 1400 * math.cos(a - 0.05), cy + 1400 * math.sin(a - 0.05)),
                     (cx + 1400 * math.cos(a + 0.05), cy + 1400 * math.sin(a + 0.05))], fill=(255, 200, 120, int(22 * k)))
    fr.alpha_composite(rays)
    d = ImageDraw.Draw(fr)
    # Nocto flies in from the left, then lands and talks/waves
    land = 0.9
    if t < land:
        x = -300 + (W / 2 + 300) * ease(t / land)
        y = 1000 - 60 * math.sin(t / land * math.pi)
        im = pose('volando')
        c = scaled('p_volando_intro', im, S_POSE * 0.95, S_POSE * 0.95)
        fr.paste(c, (int(x - c.width / 2), int(y - c.height)), c)
    else:
        sh2 = dict(sh, gesto='saludo')
        draw_rig(fr, seg, sh2, lt, p0 + land, p1, p0 + land, scale=0.95, anchor=(W / 2, 1060))
    # letters of NOCTO drop in one by one
    f1 = font(FB, 210)
    word = 'NOCTO'
    widths = [d.textlength(ch, font=f1) for ch in word]
    x = W / 2 - (sum(widths) + 12 * (len(word) - 1)) / 2
    for i, ch in enumerate(word):
        ti = t - 0.35 - i * 0.12
        if ti > 0:
            yb = 210 - 260 * (1 - ease(ti / 0.35)) + (18 * math.sin(ti * 14) * math.exp(-ti * 5) if ti > 0.35 else 0)
            d.text((x, yb), ch, font=f1, fill=(255, 255, 255), stroke_width=14, stroke_fill=(20, 22, 50), anchor='lm')
        x += widths[i] + 12
    # EXPLICA slides in
    te = t - 1.15
    if te > 0:
        a = ease(te / 0.4)
        f2 = font(FB, 110)
        txt = 'E X P L I C A'
        wd = d.textlength(txt, font=f2)
        bx = W / 2 - wd / 2 - 40
        d.rounded_rectangle((bx - (1 - a) * 200, 300, bx + wd + 80 - (1 - a) * 200, 430), 30, fill=(240, 128, 50))
        d.text((W / 2 - (1 - a) * 200, 365), txt, font=f2, fill=(255, 255, 255), stroke_width=8,
               stroke_fill=(20, 22, 50), anchor='mm')
    # sparkle burst when the logo completes
    tb = t - 1.15
    if 0 < tb < 1.2:
        rng = np.random.default_rng(9)
        for i in range(36):
            ang = rng.uniform(0, 6.283)
            sp = rng.uniform(300, 800)
            px = W / 2 + math.cos(ang) * sp * ease(tb / 1.2)
            py = 300 + math.sin(ang) * sp * 0.6 * ease(tb / 1.2)
            r = 7 * (1 - tb / 1.2)
            d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 220, 150))
    sparkles(fr, lt)
    return fr


def support_image(name):
    if name in APOYO:
        return APOYO[name]
    im = rgba(f'escenarios/apoyo/{name}.png')
    if im.width < im.height:  # vertical image: centre it over a blurred copy
        bgc = im.resize((W, int(im.height * W / im.width)), Image.BILINEAR)
        y0 = (bgc.height - H) // 2
        bgc = bgc.crop((0, y0, W, y0 + H)).filter(ImageFilter.GaussianBlur(30))
        bgc = Image.blend(bgc, Image.new('RGBA', (W, H), (10, 12, 35, 255)), 0.35)
        h = 1000
        fg = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
        sh = Image.new('RGBA', (fg.width + 40, fg.height + 40), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((20, 20, fg.width + 20, fg.height + 20), 20, fill=(0, 0, 0, 140))
        sh = sh.filter(ImageFilter.GaussianBlur(14))
        bgc.alpha_composite(sh, ((W - fg.width) // 2 - 20, (H - h) // 2 - 6))
        bgc.alpha_composite(fg, ((W - fg.width) // 2, (H - h) // 2))
        im = bgc
    APOYO[name] = im
    return im


# ---------- audio ----------
def load_audio(fn):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', fn, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def para_bounds(audio, text):
    """Estimate paragraph start times: proportional to characters, snapped to pauses."""
    paras = text.split('\n\n')
    dur = len(audio) / SR
    hop = int(SR * 0.02)
    rms = np.sqrt(np.convolve(audio ** 2, np.ones(hop) / hop, 'same')[::hop])
    quiet = rms < 0.03 * np.percentile(rms, 95)
    sil, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            if (j - i) * 0.02 >= 0.28:
                sil.append(((i + j) / 2 * 0.02, (j - i) * 0.02))
            i = j
        else:
            i += 1
    total = sum(len(p) for p in paras)
    starts, acc = [0.0], 0
    for p in paras[:-1]:
        acc += len(p)
        est = acc / total * dur
        cands = [s for s in sil if abs(s[0] - est) < 2.2 and s[0] > starts[-1] + 0.5]
        if cands:
            est = max(cands, key=lambda s: s[1] - abs(s[0] - est) * 0.35)[0]
        starts.append(est)
    return starts


def mouth_levels(audio):
    n = int(len(audio) / SR * FPS) + 1
    win = int(SR * 0.045)
    lv = np.zeros(n, int)
    env = np.array([np.sqrt(np.mean(audio[max(0, int(i * SR / FPS) - win // 2): int(i * SR / FPS) + win // 2] ** 2) + 1e-12)
                    for i in range(n)])
    ref = np.percentile(env, 92) + 1e-9
    e = env / ref
    lv[e > 0.10] = 1
    lv[e > 0.35] = 2
    lv[e > 0.65] = 3
    # small smoothing so the beak does not flicker
    sm = lv.copy()
    for i in range(1, n - 1):
        sm[i] = sorted(lv[i - 1:i + 2])[1]
    return sm


# ---------- timeline ----------
texts = json.load(open(os.path.join(VID, 'guion.json')))
parts = PLAN[:PREVIEW] if PREVIEW else PLAN
segs, t = [], 0.6
for i, spec in enumerate(parts):
    a = load_audio(os.path.join(VID, 'audio', f'parte{i + 1}.mp3'))
    st = para_bounds(a, texts[i])
    assert len(st) == len(spec['shots']), (i, len(st), len(spec['shots']))
    seg = dict(kind='part', i=i, start=t, audio=a, dur=len(a) / SR + spec.get('tail', 0.45),
               adur=len(a) / SR, pstart=st, spec=spec, mouth=mouth_levels(a))
    _m = seg['mouth'] / 3.0
    seg['energy'] = np.convolve(_m, np.ones(12) / 12, 'same')
    seg['energy'] = np.clip(seg['energy'] / (np.percentile(seg['energy'], 95) + 1e-6), 0, 1)
    prepare_seg(seg, texts[i])
    segs.append(seg)
    t += seg['dur']
    if i == 0 and TITLE:
        segs.append(dict(kind='title', start=t, dur=TITLE['dur']))
        t += TITLE['dur']
if not PREVIEW and END:
    segs.append(dict(kind='end', start=t, dur=END['dur']))
    t += END['dur']
TOTAL = t + 0.3
print('duración total: %.1f s' % TOTAL, flush=True)

CARDS = {}


def card(text, accent=False):
    if (text, accent) not in CARDS:
        CARDS[(text, accent)] = make_card(text, accent)
    return CARDS[(text, accent)]


# ---------- drawing helpers ----------
def bg_frame(name_or_img, zoom, cx=0.5, cy=0.5, dark=0.0, blur=0):
    im = BG[name_or_img] if isinstance(name_or_img, str) else name_or_img
    cw, ch = W / zoom, H / zoom
    x0 = (W - cw) * cx
    y0 = (H - ch) * cy
    f = im.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
    if blur:
        f = f.filter(ImageFilter.BoxBlur(blur))
    if dark > 0:
        f = Image.blend(f, Image.new('RGBA', (W, H), (10, 12, 35, 255)), dark)
    return f


def ease(x):
    x = min(max(x, 0), 1)
    return 1 - (1 - x) ** 3


def pop(lt, t0, d=0.18):
    """scale factor for a pop-in starting at t0"""
    x = (lt - t0) / d
    if x < 0 or x > 1.6:
        return 1.0
    return 0.9 + 0.1 * ease(x) + 0.04 * math.sin(min(x, 1.6) / 1.6 * math.pi)


def put_char(frame, im, key, scale, lt, t0, anchor=ANCHOR, breathe=True, bob=0.0):
    s = scale * pop(lt, t0)
    sy = s * (1 + (0.012 * math.sin(2 * math.pi * lt / 2.4) if breathe else 0))
    c = scaled(key, im, s, sy)
    x = int(anchor[0] - c.width / 2)
    y = int(anchor[1] - c.height - bob)
    frame.paste(c, (x, y), c)


def put_card(frame, text, lt, t0, t1, accent=False, pos=None):
    if not (t0 <= lt <= t1):
        return
    c = card(text, accent)
    a_in = ease((lt - t0) / 0.25)
    a_out = ease((t1 - lt) / 0.2)
    a = min(a_in, a_out)
    s = 0.85 + 0.15 * a_in
    cs = c.resize((int(c.width * s), int(c.height * s)), Image.BILINEAR)
    if a < 1:
        al = cs.getchannel('A').point(lambda v: int(v * a))
        cs.putalpha(al)
    px, py = pos or (1430, 330)
    frame.alpha_composite(cs, (int(px - cs.width / 2), int(py - cs.height / 2 + (1 - a_in) * 30)))


# ---------- renderers ----------
def render_part(seg, lt):
    spec = seg['spec']
    flat = seg['flat']
    j = max(n for n in range(len(flat)) if flat[n][0] <= lt or n == 0)
    p0, p1, sh, k = flat[j]
    p0 = max(p0, 0.0)
    bgname = sh.get('bg', spec.get('bg', 'e'))
    # moon events
    if bgname == 'e' and 'moon' in spec:
        mt0, mt1, direction = spec['moon']
        if mt0 < 0:
            mt0, mt1 = seg['adur'] + mt0, seg['adur'] + mt1
        x = ease((lt - mt0) / (mt1 - mt0))
        x = x if direction == 'out' else 1 - x
        if x > 0:
            bgname = Image.blend(BG['e'], BG['s'], x)
    react = sh.get('r')
    rd = sh.get('rd', 2.6)
    rend = p1 if rd == 'all' else min(p0 + rd, p1)
    in_react = react is not None and p0 <= lt < rend
    card_t = p0 + sh.get('cd', 0.6 if sh.get('img') else 0.35) if sh.get('card') else None
    if sh.get('intro'):
        return draw_intro(None, seg, sh, lt, p0, p1)
    if sh.get('img') or sh.get('diag'):
        if sh.get('img'):
            im = support_image(sh['img'])
            z = sh.get('zoom', 1.04) + 0.10 * (lt - p0) / max(p1 - p0, 1)
            frame = bg_frame(im, z, *sh.get('focus', (0.5, 0.45)))
        else:
            j0 = min(n for n in range(j + 1) if flat[n][2].get('diag') == sh['diag']
                     and flat[n][2].get('modo') == sh.get('modo'))
            frame = DIAG[sh['diag']](lt - max(flat[j0][0], 0), sh.get('modo'))
        if not sh.get('sin_nocto'):
            draw_rig(frame, seg, sh, lt, p0, p1, p0, scale=0.5, anchor=(200, H - 4))
        if sh.get('card'):
            put_card(frame, sh['card'], lt, card_t, p1 - 0.15, accent=sh.get('accent', False),
                     pos=(W / 2, 140) if sh.get('img') else (1380, 820))
        if sh.get('shake'):
            frame = shake(frame, lt, p0)
        return frame
    if sh.get('pizarra'):
        frame = bg_frame(bgname, 1.06, 0.5, 0.6, dark=0.25, blur=2)
        sparkles(frame, lt)
        draw_board(frame, seg, sh, lt, p0, p1)
        return frame
    if react and react[0] == 'expr' and in_react:
        frame = bg_frame(bgname, 1.32, 0.25, 0.55, dark=0.35, blur=3)
        put_char(frame, expr(react[1]), 'e_' + react[1], S_EXPR, lt, p0, anchor=(560, H + 40), breathe=True)
    else:
        zoom = 1.0 + 0.045 * (lt / seg['dur'])
        frame = bg_frame(bgname, zoom, 0.3 if seg['i'] % 2 else 0.6, 0.6, dark=sh.get('dark', 0))
        sparkles(frame, lt)
        walk = spec.get('walkin') if j == 0 else None
        if walk and lt < walk:
            draw_walk(frame, lt, walk)
        elif in_react:
            put_char(frame, pose(react[1]), 'p_' + react[1], S_POSE, lt, max(p0, walk or 0))
            if react[1] == 'dormido':
                zzz(frame, lt, ANCHOR[0] + 170, ANCHOR[1] - 560)
        else:
            draw_rig(frame, seg, sh, lt, p0, p1, rend if react else (walk if walk else -9), card_t=card_t)
    if sh.get('card'):
        put_card(frame, sh['card'], lt, card_t, p1 - 0.15, accent=sh.get('accent', False))
    # after-audio reaction (e.g. scared after the moon vanishes)
    if spec.get('after') and lt > seg['adur'] - 0.1:
        frame = bg_frame(bgname, 1.0 + 0.045 * (lt / seg['dur']), 0.3 if seg['i'] % 2 else 0.6, 0.6)
        put_char(frame, pose(spec['after']), 'p_' + spec['after'], S_POSE, lt, seg['adur'] - 0.1)
        frame = shake(frame, lt, seg['adur'] - 0.1)
    if sh.get('shake'):
        frame = shake(frame, lt, p0)
    return frame


TITLE_IMG = None


def render_title(seg, lt):
    frame = bg_frame('m', 1.0 + 0.03 * lt / seg['dur'])
    d = ImageDraw.Draw(frame)
    y = 250
    for i, (txt, col, size) in enumerate(TITLE['lines']):
        f = font(FB, size)
        a = ease((lt - 0.15 * i) / 0.35)
        if a <= 0:
            continue
        x = 140 - (1 - a) * 80
        d.text((x, y), txt, font=f, fill=col, stroke_width=10, stroke_fill=NAVY)
        y += int(size * 1.12)
    put_char(frame, expr(TITLE['expr']), 'e_' + TITLE['expr'], 1.55, lt, 0.2, anchor=(1590, H + 30))
    return frame


def render_end(seg, lt):
    frame = bg_frame('s', 1.04, dark=0.45)
    d = ImageDraw.Draw(frame)
    for i, (txt, col, size, y) in enumerate(END['lines']):
        f = font(FB, size)
        w = d.textlength(txt, font=f)
        d.text(((W - w) / 2, y), txt, font=f, fill=col, stroke_width=8, stroke_fill=NAVY)
    put_char(frame, pose(END['pose']), 'p_' + END['pose'], S_POSE * 0.95, lt, 0.1,
             anchor=(W / 2, 1020), bob=14 * math.sin(lt * 2.2))
    return frame


def render(t):
    seg = None
    for s in segs:
        if s['start'] <= t < s['start'] + s['dur']:
            seg = s
    if seg is None:
        if t < segs[0]['start']:
            seg, lt = segs[0], 0.0
        else:
            seg, lt = segs[-1], segs[-1]['dur'] - 1e-3
    else:
        lt = t - seg['start']
    fr = {'part': render_part, 'title': render_title, 'end': render_end}[seg['kind']](seg, lt)
    if seg['kind'] == 'part' and seg.get('subs') and not os.environ.get('NO_SUBS'):
        draw_subs(fr, seg, lt)
    # global fades
    fade = min(ease(t / 0.6), ease((TOTAL - t) / 1.0))
    if fade < 1:
        fr = Image.blend(Image.new('RGBA', (W, H), (0, 0, 0, 255)), fr, fade)
    return fr.convert('RGB')



# ---------- sound: music + effects ----------
def load_st(fn):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', fn, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


def sound_events():
    ev = []
    for s in segs:
        if s['kind'] == 'title':
            ev.append((s['start'], 'titulo', 0.55))
        elif s['kind'] == 'end':
            ev.append((s['start'] + 0.2, 'final', 0.5))
        elif s['kind'] == 'part':
            spec = s['spec']
            for k, sh in enumerate(spec['shots']):
                t0 = s['start'] + s['pstart'][k]
                if sh.get('intro'):
                    ev += [(t0, 'whoosh', 0.4), (t0 + 1.15, 'titulo', 0.5), (t0 + 1.2, 'campanita', 0.35)]
                if sh.get('img'):
                    ev.append((t0, 'aparece', 0.30))
                elif sh.get('r'):
                    ev.append((t0, 'pop', 0.45))
                if sh.get('card'):
                    tc = t0 + sh.get('cd', 0.6 if sh.get('img') else 0.35)
                    big = sh['card'].startswith('!') or sh.get('accent')
                    ev.append((tc, 'campanita' if big else 'whoosh', 0.35 if big else 0.22))
            if 'moon' in spec:
                m0 = spec['moon'][0]
                tm = s['start'] + (s['adur'] + m0 if m0 < 0 else s['pstart'][1])
                ev.append((tm, 'magia' if spec['moon'][2] == 'out' else 'aparece', 0.6))
            if spec.get('after'):
                ev.append((s['start'] + s['adur'] - 0.1, 'pop', 0.45))
    return ev


def build_audio(path):
    n = int(TOTAL * SR) + SR
    voice = np.zeros(n, np.float32)
    for s in segs:
        if s['kind'] == 'part':
            i0 = int(s['start'] * SR)
            voice[i0:i0 + len(s['audio'])] += s['audio']
    mix = np.repeat(voice[:, None], 2, 1)
    mfile = P('musica', 'noche_misteriosa.mp3')
    if os.path.exists(mfile):
        m = load_st(mfile)
        xf = int(SR * 3)
        fade = np.linspace(0, 1, xf)[:, None]
        loop = m.copy()
        while len(loop) < n:
            nxt = m.copy()
            loop[-xf:] = loop[-xf:] * (1 - fade) + nxt[:xf] * fade
            loop = np.concatenate([loop, nxt[xf:]])
        loop = loop[:n] / (np.abs(m).max() + 1e-9)
        # duck the music under the voice
        hop = int(SR * 0.05)
        env = np.sqrt(np.convolve(voice ** 2, np.ones(hop) / hop, 'same'))
        talking = (env > 0.01).astype(float)
        k = np.ones(int(SR * 0.4)) / int(SR * 0.4)
        talking = np.clip(np.convolve(talking, k, 'same') * 1.5, 0, 1)
        gain = 0.30 - 0.20 * talking            # ~-20 dB under voice, louder in pauses
        t = np.arange(n) / SR
        gain *= np.clip(t / 1.5, 0, 1) * np.clip((TOTAL - t) / 3.0, 0, 1)
        mix += loop * gain[:, None]
    for tt, name, vol in sound_events():
        f = P('efectos', name + '.mp3')
        if not os.path.exists(f):
            continue
        e = load_st(f)
        e = e / (np.abs(e).max() + 1e-9) * vol
        i0 = int(tt * SR)
        e = e[:max(0, n - i0)]
        mix[i0:i0 + len(e)] += e
    peak = np.abs(mix).max()
    if peak > 0.98:
        mix *= 0.98 / peak
    import wave
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((mix * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    out = os.path.join(VID, 'preview.mp4' if PREVIEW else 'video_final.mp4')
    wav = os.path.join(VID, '_track.wav')
    if '--chunk' not in sys.argv and '--frames' not in sys.argv:
        build_audio(wav)
    if '--audio' in sys.argv:  # only remix sound onto an existing render
        tmp = out.replace('.mp4', '_tmp.mp4')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out, '-i', wav, '-map', '0:v', '-map', '1:a',
                        '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '44100', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', tmp],
                       check=True)
        os.replace(tmp, out)
        os.remove(wav)
        print('audio listo:', out)
        sys.exit()
    if '--chunk' in sys.argv:
        pass
    if '--frames' in sys.argv:  # just dump a few still frames for checking
        for tt in map(float, sys.argv[sys.argv.index('--frames') + 1].split(',')):
            render(tt).save(os.path.join(VID, f'_frame_{tt:.1f}.jpg'), quality=85)
        sys.exit()
    n = int(TOTAL * FPS)
    N = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 4
    if '--chunk' in sys.argv:  # worker: render one slice of frames, video only
        k = int(sys.argv[sys.argv.index('--chunk') + 1])
        a, b = n * k // N, n * (k + 1) // N
        ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                               '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                               '-threads', '1', '-pix_fmt', 'yuv420p', os.path.join(VID, f'_chunk{k}.mp4')],
                              stdin=subprocess.PIPE)
        for f in range(a, b):
            ff.stdin.write(render(f / FPS).tobytes())
            if (f - a) % 300 == 0:
                print(f'trozo {k}: {f - a}/{b - a}', flush=True)
        ff.stdin.close()
        ff.wait()
        sys.exit()
    procs = [subprocess.Popen([sys.executable, '-u', __file__, sys.argv[1], '--chunk', str(k), '--jobs', str(N)]
                              + (['--preview', str(PREVIEW)] if PREVIEW else [])) for k in range(N)]
    for p in procs:
        p.wait()
    lst = os.path.join(VID, '_chunks.txt')
    open(lst, 'w').write(''.join(f"file '_chunk{k}.mp4'\n" for k in range(N)))
    extra = []
    mus = os.path.join(VID, 'musica.mp3')
    sfx = os.path.join(VID, '_sfx.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wav,
                    '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '44100', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    for k in range(N):
        os.remove(os.path.join(VID, f'_chunk{k}.mp4'))
    os.remove(lst)
    print('listo:', out)
