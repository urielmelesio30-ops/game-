# -*- coding: utf-8 -*-
"""«Almas que recuerdan»: escena 3D melancólica (Cycles) para vídeos de canciones.
Dos almas (figuras originales de luz, translúcidas, con borde brillante) en una azotea de noche sobre la ciudad,
con niebla, polvo flotando y recuerdos que brillan. Este archivo es la prueba de estilo.
Uso: python almas.py prueba"""
import math, os, sys
import numpy as np
import bpy
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
SALIDA = os.path.join(RAIZ, "salida", "41-no-digas-nada")
RW, RH = 540, 960


def lin(c):
    return tuple(((v / 255) ** 2.2) for v in c) + (1,)


MATS = {}


def mat_solido(nombre, rgb, rough=0.8, emis=None, fuerza=0.0):
    if nombre in MATS:
        return MATS[nombre]
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(rgb)
    b.inputs["Roughness"].default_value = rough
    if emis:
        b.inputs["Emission Color"].default_value = lin(emis)
        b.inputs["Emission Strength"].default_value = fuerza
    MATS[nombre] = m
    return m


def mat_alma(nombre, rgb, fuerza=3.0, alfa=0.25):
    """Fantasma: casi transparente de frente y brillante en los bordes (fresnel)."""
    if nombre in MATS:
        return MATS[nombre]
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    rampa = N.new("ShaderNodeMapRange"); rampa.inputs["To Min"].default_value = alfa; rampa.inputs["To Max"].default_value = 1.0
    L.new(lw.outputs["Facing"], rampa.inputs["Value"])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = lin(rgb); em.inputs["Strength"].default_value = fuerza
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader")
    L.new(rampa.outputs["Result"], mix.inputs["Fac"])
    L.new(tr.outputs["BSDF"], mix.inputs[1]); L.new(em.outputs["Emission"], mix.inputs[2])
    L.new(mix.outputs["Shader"], out.inputs["Surface"])
    m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    MATS[nombre] = m
    return m


def obj(o, m, padre=None, suave=True):
    o.data.materials.append(m)
    if suave and o.type == "MESH":
        for p in o.data.polygons:
            p.use_smooth = True
    if padre:
        o.parent = padre
    return o


def caja(loc, half, m, padre=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.scale = half
    return obj(o, m, padre, suave=False)


def esfera(loc, r, m, padre=None, esc=(1, 1, 1), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.object; o.scale = esc
    return obj(o, m, padre)


def capsula(a, b, r, m, padre=None):
    """Cilindro con extremos redondos entre dos puntos (coordenadas locales del padre)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=(a + b) / 2, vertices=24)
    o = bpy.context.object
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
    obj(o, m, padre)
    esfera(tuple(a), r, m, padre, seg=16); esfera(tuple(b), r, m, padre, seg=16)
    return o


def vacio(loc, padre=None):
    bpy.ops.object.empty_add(location=loc)
    o = bpy.context.object
    if padre:
        o.parent = padre
    return o


def alma(pos, ang, m, pelo_largo=False, escala=1.0):
    """Figura original sentada en el borde, piernas colgando hacia delante (+Y local)."""
    root = vacio(pos); root.rotation_euler = (0, 0, ang); root.scale = (escala,) * 3
    esfera((0, 0, 0.62), 0.2, m, root, esc=(1, 0.8, 1.35))                    # torso
    esfera((0, 0.0, 0.32), 0.17, m, root, esc=(1.1, 0.9, 0.7))                # cadera
    esfera((0, 0.02, 1.05), 0.13, m, root, esc=(0.92, 1, 1.08))               # cabeza
    capsula((0, 0, 0.85), (0, 0.01, 0.95), 0.045, m, root)                    # cuello
    if pelo_largo:
        esfera((0, -0.05, 1.02), 0.14, m, root, esc=(1.05, 0.8, 1.35))
    for sx in (-1, 1):
        capsula((sx * 0.1, 0.05, 0.3), (sx * 0.11, 0.42, 0.28), 0.075, m, root)    # muslo hacia delante
        capsula((sx * 0.11, 0.42, 0.28), (sx * 0.1, 0.48, -0.12), 0.06, m, root)   # espinilla colgando
        capsula((sx * 0.2, 0, 0.8), (sx * 0.24, 0.12, 0.52), 0.05, m, root)        # brazo
        capsula((sx * 0.24, 0.12, 0.52), (sx * 0.14, 0.32, 0.36), 0.045, m, root)  # antebrazo a las rodillas
    return root


def construir():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(os.environ.get("MUESTRAS", "24"))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 16
    sc.render.resolution_x, sc.render.resolution_y = RW, RH
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    # cielo nocturno y niebla
    w = bpy.data.worlds.new("noche"); sc.world = w; w.use_nodes = True
    N = w.node_tree.nodes; L = w.node_tree.links
    bg = N["Background"]; bg.inputs["Strength"].default_value = 0.35
    grad = N.new("ShaderNodeTexGradient"); coord = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ")
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = lin((10, 14, 32)); cr.color_ramp.elements[1].color = lin((70, 60, 110))
    L.new(coord.outputs["Generated"], sep.inputs[0]); L.new(sep.outputs["Z"], cr.inputs["Fac"])
    L.new(cr.outputs["Color"], bg.inputs["Color"])
    vol = N.new("ShaderNodeVolumePrincipled"); vol.inputs["Density"].default_value = 0.012
    vol.inputs["Color"].default_value = lin((150, 160, 220))
    L.new(vol.outputs["Volume"], N["World Output"].inputs["Volume"])
    # azotea
    concreto = mat_solido("concreto", (70, 72, 84), 0.9)
    caja((0, 0, -0.05), (3, 2.2, 0.05), concreto)
    caja((0, 2.1, 0.25), (3, 0.12, 0.3), mat_solido("borde", (84, 86, 98)))          # pretil donde se sientan
    caja((-2.2, -1.2, 0.9), (0.45, 0.45, 0.9), mat_solido("tinaco", (52, 56, 70)))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=2.4, location=(2.3, -0.8, 1.2)); obj(bpy.context.object, mat_solido("antena", (40, 40, 50)))
    caja((2.3, -0.8, 2.3), (0.02, 0.02, 0.02), mat_solido("led", (255, 60, 60), emis=(255, 60, 60), fuerza=12))
    # ciudad abajo y a lo lejos, con ventanas encendidas
    rng = np.random.default_rng(4)
    vent = [mat_solido(f"v{k}", (20, 20, 26), emis=c, fuerza=f) for k, (c, f) in enumerate(
        (((255, 190, 120), 6), ((255, 230, 190), 4), ((140, 170, 255), 5), ((255, 120, 160), 4)))]
    edif = mat_solido("edificio", (18, 20, 30), 0.9)
    for k in range(140):
        x = rng.uniform(-40, 40); y = rng.uniform(8, 70); h = rng.uniform(4, 26) * (1 + y / 60)
        caja((x, y, h / 2 - 14), (rng.uniform(0.8, 2.5), rng.uniform(0.8, 2.5), h / 2), edif)
        for j in range(int(rng.integers(3, 12))):
            caja((x + rng.uniform(-0.7, 0.7), y - 2.6, rng.uniform(-13, h - 14)), (0.18, 0.02, 0.12), vent[int(rng.integers(0, 4))])
    # luna
    esfera((-9, 60, 26), 3.2, mat_solido("luna", (240, 240, 255), emis=(230, 236, 255), fuerza=8))
    # almas sentadas en el pretil, de espaldas a cámara
    a1 = alma((-0.33, 2.05, 0.55), 0, mat_alma("alma_a", (150, 210, 255), 3.0))
    a2 = alma((0.33, 2.05, 0.55), 0, mat_alma("alma_b", (230, 170, 255), 3.0), pelo_largo=True, escala=0.94)
    luz_almas = bpy.data.lights.new("brillo", "POINT"); luz_almas.energy = 25; luz_almas.color = (0.7, 0.8, 1.0)
    lo = bpy.data.objects.new("brillo", luz_almas); lo.location = (0, 1.9, 1.3); sc.collection.objects.link(lo)
    # polvo de recuerdos flotando
    polvo = mat_solido("polvo", (255, 255, 255), emis=(200, 220, 255), fuerza=10)
    for k in range(90):
        esfera((rng.uniform(-2.5, 2.5), rng.uniform(0, 4), rng.uniform(0.2, 3.2)), rng.uniform(0.006, 0.016), polvo, seg=8)
    # luz de luna fría
    sol = bpy.data.lights.new("luna", "SUN"); sol.energy = 0.6; sol.color = (0.6, 0.7, 1.0)
    so = bpy.data.objects.new("luna", sol); so.rotation_euler = (math.radians(55), 0, math.radians(160)); sc.collection.objects.link(so)
    # cámara detrás de las almas, con desenfoque
    cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 32
    cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 1.8
    cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (0.25, -0.6, 1.25)
    mira = vacio((0, 2.1, 1.0))
    tc = cam.constraints.new("TRACK_TO"); tc.target = mira; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    cam_d.dof.focus_object = a1
    return sc


if __name__ == "__main__":
    os.makedirs(SALIDA, exist_ok=True)
    sc = construir()
    sc.render.filepath = os.path.join(SALIDA, "prueba_estilo.png")
    bpy.ops.render.render(write_still=True)
    print("OK", sc.render.filepath)
