"""Build the gesture rig: body (no lantern) x gaze x beak frames + blink."""
from PIL import Image, ImageFilter, ImageDraw
import numpy as np, itertools

S, DY, DX = 1.19, -1, -30          # pico_0 -> cuerpo transform
SHIFT = {0: 0, 1: -4, 2: 0, 3: 4}  # pico_k offsets relative to pico_0
names = ['pico_0_cerrado', 'pico_1_poco', 'pico_2_medio', 'pico_3_abierto']
body = Image.open('personaje/rig/cuerpo.png').convert('RGBA')
Wb, Hb = body.size


def to_body(im, extra_dx=0):
    sc = im.resize((round(im.width * S), round(im.height * S)), Image.LANCZOS)
    c = Image.new('RGBA', (Wb, Hb))
    c.paste(sc, (DX + round(extra_dx * S), DY), sc)
    return c


picos = [to_body(Image.open(f'personaje/pico/{n}.png'), SHIFT[k]) for k, n in enumerate(names)]
blink = to_body(Image.open('personaje/pico/parpadeo.png'), -10)  # parpadeo.png lives in the 620 canvas (+10)


def bbox_diff(a, b, thr=45, grow=16, ylim=None):
    A = np.array(a).astype(int); B = np.array(b).astype(int)
    d = (np.abs(A[..., :3] - B[..., :3]).sum(2) > thr) & (A[..., 3] > 200) & (B[..., 3] > 200)
    if ylim: d[ylim:] = False
    ys, xs = np.where(d)
    return xs.min() - grow, ys.min() - grow, xs.max() + grow, ys.max() + grow


def soft_mask(box, feather=10):
    m = Image.new('L', (Wb, Hb), 0)
    ImageDraw.Draw(m).ellipse(box, fill=255)
    return m.filter(ImageFilter.GaussianBlur(feather))


beak_box = (258, 262, 392, 414)
eye_box = (115, 150, 530, 350)
print('beak', beak_box, 'eyes', eye_box)
bm, em = soft_mask(beak_box, 6), soft_mask(eye_box, 8)

bases = {'centro': body}
for g in ['mira_izq', 'mira_der', 'mira_arriba']:
    im = Image.open(f'personaje/rig/{g}.png').convert('RGBA')
    c = Image.new('RGBA', (Wb, Hb)); c.paste(im, ((Wb - im.width) // 2, Hb - im.height), im)
    bases[g.replace('mira_', '')] = c


def comp(base, patch, mask):
    out = base.copy()
    p = patch.copy()
    a = np.minimum(np.array(p.getchannel('A')), np.array(mask))
    p.putalpha(Image.fromarray(a))
    out.alpha_composite(p)
    return out


import os
os.makedirs('personaje/rig/frames', exist_ok=True)
for g, base in bases.items():
    for k in range(4):
        comp(base, picos[k], bm).save(f'personaje/rig/frames/{g}_{k}.png')
comp(comp(body, blink, em), picos[0], bm).save('personaje/rig/frames/parpadeo.png')
# preview
fs = ['centro_0', 'centro_3', 'izq_2', 'der_1', 'arriba_3', 'parpadeo']
pv = Image.new('RGBA', (Wb * 6, Hb), (40, 160, 80, 255))
for i, f in enumerate(fs):
    pv.alpha_composite(Image.open(f'personaje/rig/frames/{f}.png'), (i * Wb, 0))
pv.convert('RGB').resize((Wb * 6 // 3, Hb // 3)).save('/tmp/claude-0/-home-user-game-/f12941d7-e2e9-587e-98f3-dafbf737581f/scratchpad/rig.png')
pv.crop((0, 100, Wb * 2, 600)).convert('RGB').save('/tmp/claude-0/-home-user-game-/f12941d7-e2e9-587e-98f3-dafbf737581f/scratchpad/rig_zoom.png')
