# -*- coding: utf-8 -*-
"""Foto de perfil de «proyectados»: las dos almas holograma de espaldas en el balcón, mirando la ciudad y la luna.
Reutiliza la escena de lagrimita.py. Uso: python perfil_proyectados.py"""
import os, sys
sys.argv = [sys.argv[0]]
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import lagrimita as L
import bpy
from PIL import Image, ImageFilter, ImageDraw
import numpy as np

sc, E = L.construir()
L.animar(E)
ox = 40
f = L.F(L.C[7] + 2.0)
sc.frame_set(f)
cam, mira = E["cam"], E["mira"]
for o in (cam, mira, cam.data):
    o.animation_data_clear()
cam.location = (ox + 0.05, 1.35, 1.45); mira.location = (ox + 0.12, 3.6, 1.55); cam.data.lens = 30
cam.data.dof.aperture_fstop = 2.8
sc.render.resolution_x = sc.render.resolution_y = 1200
sc.cycles.samples = 48
out = os.path.join(L.RAIZ, "perfil", "_render.png")
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
# bloom y grano suaves
a = np.asarray(Image.open(out).convert("RGB")).astype(np.float32) / 255
br = np.clip(a - 0.5, 0, 1)
for r_, k in ((12, 0.7), (40, 0.9)):
    a += np.asarray(Image.fromarray((br * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r_))).astype(np.float32) / 255 * k
yy, xx = np.mgrid[0:1200, 0:1200]
vig = np.clip(((xx - 600) ** 2 + (yy - 600) ** 2) / 600 ** 2, 0, 1)[..., None]
a = a * (1 - vig * 0.45)
a = np.clip(a * 255 + np.random.default_rng(1).normal(0, 3, a.shape), 0, 255).astype(np.uint8)
im = Image.fromarray(a).resize((1080, 1080), Image.LANCZOS)
im.save(os.path.join(L.RAIZ, "perfil", "proyectados_perfil.png"))
# vista previa recortada en círculo, como se verá en Instagram
m = Image.new("L", im.size, 0); ImageDraw.Draw(m).ellipse((0, 0, 1079, 1079), fill=255)
c = Image.new("RGBA", im.size, (12, 14, 20, 255)); c.paste(im, (0, 0), m)
c.convert("RGB").resize((400, 400)).save(os.path.join(L.RAIZ, "perfil", "_vista_circulo.png"))
os.remove(out)
print("OK")
