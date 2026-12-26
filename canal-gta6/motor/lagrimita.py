# -*- coding: utf-8 -*-
"""«Lagrimita» (Álvaro Díaz y Feid): historia 3D melancólica con almas de luz, sincronizada con el fragmento
0:50.6–1:27.0 de la canción (76 BPM, compás = 3.16 s). Personajes originales (almas translúcidas hechas con
metaballs). Lluvia, bloom, grano y textos en postproducción. Voces cortas del personaje con ElevenLabs.
Uso: python lagrimita.py [--muestra] [--audio RUTA_CANCION]"""
import math, os, subprocess, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = os.path.dirname(AQUI)
SLUG = "42-lagrimita"
SALIDA = os.path.join(RAIZ, "salida", SLUG)
FPS, PASO = 24, 2                 # se renderiza 1 de cada 2 (12 fps) y se funde al montar
RW, RH, W, H = 540, 960, 1080, 1920
INICIO, FIN = 50.6, 90.21         # fragmento de la canción
TOTAL = FIN - INICIO
# compases (en segundos del vídeo)
C = [1.25, 4.45, 7.66, 10.86, 14.07, 17.25, 20.45, 23.66, 26.86, 30.07, 33.25, 36.43, 39.61]
VOCES = [(0.35, "v1", "Me fui lejos… pensando que así te iba a olvidar."),
         (7.9, "v2", "Pero te veo en todos lados."),
         (14.3, "v3", "Te escribo a las tres de la mañana… y lo borro."),
         (24.0, "v4", "Sé que no me necesitas."),
         (30.4, "v5", "Pero yo todavía te recuerdo.")]


R = math.radians


def F(t):
    return int(round(t * FPS))


def lin(c):
    return tuple(((v / 255) ** 2.2) for v in c) + (1,)


# ------------------------------------------------------------- materiales y piezas
MATS = {}


def mat_solido(nombre, rgb, rough=0.8, emis=None, fuerza=0.0, metal=0.0):
    if nombre in MATS:
        return MATS[nombre]
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(rgb)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emis:
        b.inputs["Emission Color"].default_value = lin(emis)
        b.inputs["Emission Strength"].default_value = fuerza
    MATS[nombre] = m
    return m


def emision(m):
    return m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]


def mat_alma(nombre, rgb, fuerza=2.2, alfa=0.12):
    """Holograma: translúcido, bordes que brillan (fresnel), líneas de escaneo que suben y un leve parpadeo de señal.
    Devuelve (material, socket de visibilidad 0..1)."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = alfa; mr.inputs["To Max"].default_value = 1.0
    L.new(lw.outputs["Facing"], mr.inputs["Value"])
    # líneas de escaneo horizontales que suben
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    dz = mp.inputs["Location"].driver_add("default_value", 2)
    dz.driver.type = "SCRIPTED"; dz.driver.expression = "-frame*0.006"
    ola = N.new("ShaderNodeTexWave"); ola.wave_type = "BANDS"; ola.bands_direction = "Z"
    ola.inputs["Scale"].default_value = 9.0; ola.inputs["Distortion"].default_value = 0.0
    L.new(mp.outputs["Vector"], ola.inputs["Vector"])
    lin_ = N.new("ShaderNodeMapRange"); lin_.inputs["To Min"].default_value = 0.55; lin_.inputs["To Max"].default_value = 1.25
    L.new(ola.outputs["Fac"], lin_.inputs["Value"])
    a1 = N.new("ShaderNodeMath"); a1.operation = "MULTIPLY"
    L.new(mr.outputs["Result"], a1.inputs[0]); L.new(lin_.outputs["Result"], a1.inputs[1])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 1.0   # visibilidad 0..1
    mul.use_clamp = True
    L.new(a1.outputs[0], mul.inputs[0])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = lin(rgb)
    df = em.inputs["Strength"].driver_add("default_value")
    df.driver.type = "SCRIPTED"
    df.driver.expression = f"{fuerza}*(0.88+0.12*sin(frame*1.9))*(0.35 if (frame % 97) in (3, 4) else 1.0)"
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader")
    L.new(mul.outputs[0], mix.inputs["Fac"])
    L.new(tr.outputs["BSDF"], mix.inputs[1]); L.new(em.outputs["Emission"], mix.inputs[2])
    L.new(mix.outputs["Shader"], out.inputs["Surface"])
    MATS[nombre] = m
    return m, mul.inputs[1]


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


def esfera(loc, r, m, padre=None, esc=(1, 1, 1), seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.object; o.scale = esc
    return obj(o, m, padre)


def cil(loc, r, h, m, padre=None, rot=(0, 0, 0), lados=16):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=lados)
    return obj(bpy.context.object, m, padre)


def vacio(loc, padre=None):
    bpy.ops.object.empty_add(location=loc)
    o = bpy.context.object
    if padre:
        o.parent = padre
    return o


def clave(o, prop, valor, f):
    setattr(o, prop, valor); o.keyframe_insert(data_path=prop, frame=f)


def clave_valor(sock, v, f):
    sock.default_value = v; sock.keyframe_insert("default_value", frame=f)


def ocultar(o, desde, hasta=None):
    for x in [o] + list(o.children_recursive):
        for fr_, v in ((0, True), (desde - 1, True), (desde, False)) + (((hasta - 1, False), (hasta, True)) if hasta else ()):
            x.hide_render = v; x.keyframe_insert("hide_render", frame=max(0, fr_))


# ------------------------------------------------------------- almas (metaballs articulados)
def pieza(tipo, loc, m, padre, esc=(1, 1, 1), rot=(0, 0, 0), **kw):
    """Pieza low-poly con caras planas (facetas que atrapan el brillo del borde)."""
    if tipo == "ico":
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=kw.get("sub", 1), radius=kw.get("r", 0.1), location=loc, rotation=rot)
    elif tipo == "cono":
        bpy.ops.mesh.primitive_cone_add(vertices=kw.get("lados", 6), radius1=kw["r1"], radius2=kw["r2"], depth=kw["h"], location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.scale = esc
    return obj(o, m, padre, suave=False)


def alma(nombre, color, pos, ang=0.0, ella=False, escala=1.0):
    """Alma low-poly translúcida: cuerpo facetado, capucha (él) o melena con coleta (ella) y un corazón de luz."""
    m, vis = mat_alma(nombre, color, fuerza=2.6, alfa=0.14)
    root = vacio(pos); root.rotation_euler = (0, 0, ang); root.scale = (escala,) * 3
    J = dict(root=root, vis=vis, mat=m)
    esp = vacio((0, 0, 0), root); J["espalda"] = esp
    pieza("cono", (0, 0, 0.06), m, esp, r1=0.14, r2=0.17, h=0.16)                       # cadera
    pieza("cono", (0, 0, 0.31), m, esp, r1=0.15 if ella else 0.17, r2=0.21 if ella else 0.24, h=0.36, lados=7)   # torso
    pieza("cono", (0, 0, 0.51), m, esp, r1=0.07, r2=0.05, h=0.08)                       # cuello
    cab = vacio((0, 0, 0.56), esp); J["cabeza"] = cab
    pieza("ico", (0, 0.01, 0.15), m, cab, r=0.15, sub=1, esc=(0.95, 1, 1.08))
    if ella:
        pieza("ico", (0, -0.05, 0.13), m, cab, r=0.165, sub=1, esc=(1.05, 0.85, 1.25))           # melena
        pieza("cono", (0, -0.16, 0.06), m, cab, r1=0.04, r2=0.09, h=0.3, rot=(R(-160), 0, 0))     # coleta
    else:
        pieza("ico", (0, -0.04, 0.12), m, cab, r=0.18, sub=1, esc=(1.08, 0.95, 1.12))            # capucha
        pieza("cono", (0, -0.05, -0.02), m, cab, r1=0.21, r2=0.12, h=0.12)                       # cuello de la sudadera
    # corazón de luz: él lleva una lagrimita azul; ella, un cristal rosa
    if ella:
        nucleo = pieza("ico", (0.05, 0.12, 0.36), mat_solido("nucleo_" + nombre, color, emis=color, fuerza=14), esp, r=0.035, sub=0, esc=(0.8, 0.8, 1.2))
    else:
        mn = mat_solido("nucleo_" + nombre, (210, 235, 255), emis=(180, 220, 255), fuerza=14)
        nucleo = pieza("ico", (0.05, 0.13, 0.34), mn, esp, r=0.03, sub=1)
        pieza("cono", (0.05, 0.13, 0.385), mn, esp, r1=0.026, r2=0.0, h=0.05, lados=8)
    J["nucleo"] = nucleo
    l = bpy.data.lights.new("luz_" + nombre, "POINT"); l.energy = 3; l.color = tuple(v / 255 for v in color)
    lo = bpy.data.objects.new("luz_" + nombre, l); lo.parent = esp; lo.location = (0.05, 0.2, 0.35); bpy.context.scene.collection.objects.link(lo)
    for lado, s in (("i", -1), ("d", 1)):
        hom = vacio((s * 0.21, 0, 0.44), esp); J["brazo_" + lado] = hom
        pieza("cono", (0, 0, -0.13), m, hom, r1=0.05, r2=0.068, h=0.27, lados=5)
        codo = vacio((0, 0, -0.28), hom); J["codo_" + lado] = codo
        pieza("cono", (0, 0, -0.12), m, codo, r1=0.04, r2=0.052, h=0.25, lados=5)
        mano = vacio((0, 0, -0.27), codo); J["mano_" + lado] = mano
        pieza("ico", (0, 0, -0.02), m, mano, r=0.05, sub=0)
        cad = vacio((s * 0.095, 0, -0.02), root); J["pierna_" + lado] = cad
        pieza("cono", (0, 0, -0.2), m, cad, r1=0.065, r2=0.09, h=0.42, lados=5)
        rod = vacio((0, 0, -0.42), cad); J["rodilla_" + lado] = rod
        pieza("cono", (0, 0, -0.2), m, rod, r1=0.05, r2=0.065, h=0.42, lados=5)
        pieza("caja", (0, 0.05, -0.43), m, rod, esc=(0.055, 0.1, 0.035))
    return J


DE_PIE = 0.9          # altura de la cadera de pie
POSES = {
    "pie": {},
    "triste": dict(espalda=(R(8), 0, 0), cabeza=(R(22), 0, 0), brazo_i=(R(4), R(6), 0), brazo_d=(R(4), R(-6), 0), codo_i=(R(8), 0, 0), codo_d=(R(8), 0, 0)),
    "sentado": dict(espalda=(R(14), 0, 0), cabeza=(R(25), 0, 0), pierna_i=(R(88), 0, 0), pierna_d=(R(88), 0, 0), rodilla_i=(R(-88), 0, 0), rodilla_d=(R(-88), 0, 0),
                    brazo_i=(R(28), 0, R(-6)), brazo_d=(R(28), 0, R(6)), codo_i=(R(55), 0, 0), codo_d=(R(55), 0, 0)),
    "movil": dict(espalda=(R(16), 0, 0), cabeza=(R(32), 0, 0), pierna_i=(R(88), 0, 0), pierna_d=(R(88), 0, 0), rodilla_i=(R(-88), 0, 0), rodilla_d=(R(-88), 0, 0),
                  brazo_i=(R(40), R(-12), 0), brazo_d=(R(40), R(12), 0), codo_i=(R(85), 0, R(20)), codo_d=(R(85), 0, R(-20))),
    "baranda": dict(espalda=(R(6), 0, 0), cabeza=(R(-14), 0, 0), brazo_i=(R(55), 0, R(-4)), brazo_d=(R(55), 0, R(4)), codo_i=(R(30), 0, 0), codo_d=(R(30), 0, 0)),
    "lagrima": dict(espalda=(R(4), 0, 0), cabeza=(R(-24), 0, 0), brazo_i=(R(55), 0, R(-4)), brazo_d=(R(55), 0, R(4)), codo_i=(R(30), 0, 0), codo_d=(R(30), 0, 0)),
    "mirar_ventana": dict(cabeza=(R(4), 0, R(-62)), espalda=(0, 0, R(-18)), brazo_d=(R(5), R(-8), 0)),
    "mano_con_ella": dict(espalda=(R(4), 0, 0), cabeza=(R(6), 0, R(-25)), brazo_d=(R(6), R(-18), 0), codo_d=(R(10), 0, 0), brazo_i=(R(4), R(6), 0)),
    "ella_mano": dict(espalda=(0, R(-12), 0), cabeza=(R(6), R(-20), R(15)), brazo_i=(R(6), R(18), 0), codo_i=(R(10), 0, 0), brazo_d=(R(4), R(-6), 0)),
    "ella_cafe": dict(espalda=(R(5), 0, 0), cabeza=(R(-6), 0, R(20)), pierna_i=(R(88), 0, 0), pierna_d=(R(88), 0, 0), rodilla_i=(R(-88), 0, 0), rodilla_d=(R(-88), 0, 0),
                      brazo_i=(R(50), 0, 0), brazo_d=(R(50), 0, 0), codo_i=(R(60), 0, 0), codo_d=(R(60), 0, 0)),
}
ARTIC = ["espalda", "cabeza", "brazo_i", "brazo_d", "codo_i", "codo_d", "pierna_i", "pierna_d", "rodilla_i", "rodilla_d"]


def pose(J, nombre, f, extra=None):
    p = dict(POSES[nombre]); p.update(extra or {})
    for a in ARTIC:
        clave(J[a], "rotation_euler", p.get(a, (0, 0, 0)), f)


def caminar(J, ruta, t0, t1, z=DE_PIE, ang=None):
    """Camina de ruta[0] a ruta[1] (x, y) con ciclo de piernas; claves cada 2 fotogramas."""
    (x0, y0), (x1, y1) = ruta
    for f in range(F(t0), F(t1) + 1, PASO):
        t = f / FPS; u = (t - t0) / (t1 - t0)
        fase = (t - t0) * 2 * math.pi * 0.95
        clave(J["root"], "location", (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z + abs(math.sin(fase)) * 0.025), f)
        if ang is not None:
            clave(J["root"], "rotation_euler", (0, 0, ang), f)
        a = R(24) * math.sin(fase)
        clave(J["pierna_i"], "rotation_euler", (a, 0, 0), f); clave(J["pierna_d"], "rotation_euler", (-a, 0, 0), f)
        clave(J["rodilla_i"], "rotation_euler", (-R(5) - R(35) * max(0, -math.sin(fase)), 0, 0), f)
        clave(J["rodilla_d"], "rotation_euler", (-R(5) - R(35) * max(0, math.sin(fase)), 0, 0), f)
        clave(J["brazo_i"], "rotation_euler", (-a * 0.6, R(5), 0), f); clave(J["brazo_d"], "rotation_euler", (a * 0.6, R(-5), 0), f)
        clave(J["codo_i"], "rotation_euler", (R(12), 0, 0), f); clave(J["codo_d"], "rotation_euler", (R(12), 0, 0), f)
        clave(J["espalda"], "rotation_euler", (R(8), 0, 0), f); clave(J["cabeza"], "rotation_euler", (R(18), 0, 0), f)


# ------------------------------------------------------------- escenarios
def ciudad_lejana(cx, cy0, n, rng, vent):
    edif = mat_solido("edif_lejos", (14, 16, 26), 0.9)
    for k in range(n):
        x = cx + rng.uniform(-35, 35); y = cy0 + rng.uniform(0, 60); h = rng.uniform(5, 30) * (1 + (y - cy0) / 50)
        caja((x, y, h / 2 - 12), (rng.uniform(1, 3), rng.uniform(1, 3), h / 2), edif)
        for j in range(int(rng.integers(4, 12))):
            caja((x + rng.uniform(-0.9, 0.9), y - 3.1, rng.uniform(-11, h - 12)), (0.2, 0.02, 0.14), vent[int(rng.integers(0, len(vent)))])


def fondo_ciudad(ox, rng):
    """Lo que se ve desde el balcón: luna con halo, nubes iluminadas, noria, torre del reloj, puente y neones."""
    sc = bpy.context.scene
    esfera((ox - 14, 70, 30), 4.0, mat_solido("luna_d", (240, 240, 255), emis=(235, 240, 255), fuerza=10))
    esfera((ox - 14, 72, 30), 9.0, mat_solido("halo", (90, 100, 180), emis=(90, 100, 200), fuerza=0.25))
    nube = mat_solido("nube", (60, 50, 90), emis=(110, 80, 150), fuerza=0.35)
    for k in range(14):
        esfera((ox + rng.uniform(-50, 50), rng.uniform(60, 90), rng.uniform(18, 34)), rng.uniform(4, 9), nube, esc=(2.6, 1, 0.6), seg=12)
    # noria
    nor = vacio((ox + 16, 46, 2))
    aro = mat_solido("noria", (40, 40, 60), emis=(120, 190, 255), fuerza=5)
    bpy.ops.mesh.primitive_torus_add(major_radius=11, minor_radius=0.25, major_segments=64, minor_segments=6, rotation=(R(90), 0, 0))
    obj(bpy.context.object, aro, nor)
    cab = [mat_solido("cabina_a", (40, 30, 40), emis=(255, 150, 200), fuerza=12), mat_solido("cabina_b", (40, 30, 40), emis=(255, 214, 140), fuerza=12)]
    for i in range(18):
        a = i / 18 * 2 * math.pi
        bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=11, location=(math.cos(a) * 5.5, 0, math.sin(a) * 5.5), rotation=(0, -a + R(90), 0), vertices=6)
        obj(bpy.context.object, mat_solido("radio", (30, 30, 40), emis=(80, 140, 255), fuerza=2.5), nor)
        esfera((math.cos(a) * 11, 0, math.sin(a) * 11), 0.55, cab[i % 2], nor, seg=10)
    clave(nor, "rotation_euler", (0, 0, 0), 0); clave(nor, "rotation_euler", (0, R(25), 0), F(TOTAL))
    for fc in nor.animation_data.action.fcurves if hasattr(nor.animation_data.action, "fcurves") else []:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    for sx in (-1, 1):
        cil((ox + 16 + sx * 3.2, 46.5, -5), 0.35, 16, mat_solido("pata_noria", (20, 22, 32)), rot=(0, sx * R(-14), 0))
    # torre del reloj
    caja((ox - 11, 40, -2), (1.8, 1.8, 20), mat_solido("torre", (40, 36, 52)))
    caja((ox - 11, 40, 19.5), (2.1, 2.1, 2.1), mat_solido("torre_alta", (52, 46, 64)))
    bpy.ops.mesh.primitive_cylinder_add(radius=1.5, depth=0.1, location=(ox - 11, 37.85, 19.5), rotation=(R(90), 0, 0), vertices=32)
    obj(bpy.context.object, mat_solido("reloj", (255, 230, 180), emis=(255, 225, 170), fuerza=6))
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.9, depth=6, location=(ox - 11, 40, 24.5), rotation=(0, 0, R(45)))
    obj(bpy.context.object, mat_solido("tejado", (30, 28, 40)), suave=False)
    # puente iluminado sobre un río oscuro
    caja((ox, 26, -11.5), (60, 4, 0.1), mat_solido("rio", (10, 14, 28), 0.05))
    luzp = mat_solido("luz_puente", (40, 40, 40), emis=(255, 200, 130), fuerza=10)
    caja((ox - 4, 26, -8), (22, 0.6, 0.25), mat_solido("puente", (30, 30, 40)))
    for k in range(23):
        esfera((ox - 25 + k * 1.9, 25.3, -7.4), 0.18, luzp, seg=8)
    # neones en edificios cercanos
    neon = [mat_solido("neon_r", (40, 20, 30), emis=(255, 70, 120), fuerza=14), mat_solido("neon_c", (20, 30, 40), emis=(80, 220, 255), fuerza=14),
            mat_solido("neon_m", (30, 20, 40), emis=(190, 110, 255), fuerza=14)]
    for k in range(9):
        x = ox + rng.uniform(-14, 14); y = rng.uniform(12, 20)
        caja((x, y, rng.uniform(-4, 3)), (rng.uniform(0.6, 1.6), 0.03, rng.uniform(0.12, 0.3)), neon[k % 3])
    # luz ambiental de la ciudad hacia el balcón
    l = bpy.data.lights.new("brillo_ciudad", "AREA"); l.energy = 120; l.size = 8; l.color = (0.65, 0.6, 1.0)
    o = bpy.data.objects.new("brillo_ciudad", l); o.location = (ox, 9, 1.5); sc.collection.objects.link(o)
    o.rotation_euler = (Vector((ox, 3.2, 1.2)) - Vector((ox, 9, 1.5))).to_track_quat("-Z", "Y").to_euler()


def calle(rng, vent):
    """Calle mojada de noche en una ciudad lejana (origen). Acera en y 1.2..3, fachadas en y 3.2."""
    asfalto = mat_solido("asfalto", (22, 24, 30), 0.12)           # mojado: refleja
    caja((0, -2, -0.05), (30, 6, 0.05), asfalto)
    caja((0, 2.1, 0.06), (30, 0.95, 0.06), mat_solido("acera", (58, 60, 68), 0.25))
    ladr = [mat_solido(f"ladrillo{k}", c, 0.7) for k, c in enumerate(((70, 34, 32), (52, 50, 58), (88, 66, 52)))]
    x = -14.0
    k = 0
    while x < 14:
        w = rng.uniform(2.2, 3.6); h = rng.uniform(4, 9)
        caja((x + w / 2, 3.4, h / 2), (w / 2, 0.2, h / 2), ladr[k % 3])
        for fy in np.arange(1.6, h - 0.6, 1.3):
            for fx in np.arange(x + 0.5, x + w - 0.3, 0.8):
                if rng.uniform() < 0.55:
                    caja((fx, 3.19, fy), (0.22, 0.01, 0.32), vent[int(rng.integers(0, len(vent)))])
        x += w + 0.05; k += 1
    # café con ventanal cálido (x≈2) y el recuerdo de ella dentro
    caja((2.0, 3.17, 1.05), (1.1, 0.02, 0.75), mat_solido("cafe_luz", (255, 200, 140), emis=(255, 196, 130), fuerza=1.1))
    caja((2.0, 2.95, 2.05), (1.25, 0.32, 0.06), mat_solido("toldo", (24, 64, 48), 0.6), rot=(R(-18), 0, 0))
    for fx in (0.88, 3.12):
        caja((fx, 3.12, 1.05), (0.06, 0.08, 0.82), mat_solido("marco", (20, 22, 26)))
    # neones en las fachadas y guirnalda de bombillas
    for (x_, z_, c_) in ((-6.5, 3.4, (255, 70, 120)), (-1.6, 3.9, (80, 220, 255)), (5.6, 3.2, (190, 110, 255)), (8.5, 4.2, (255, 190, 90))):
        caja((x_, 3.17, z_), (0.7, 0.03, 0.18), mat_solido(f"neonc{x_}", (30, 20, 30), emis=c_, fuerza=12))
    bomb = mat_solido("bombilla", (60, 50, 40), emis=(255, 200, 130), fuerza=14)
    for k in range(40):
        u = k / 39
        esfera((-8 + 16 * u, 3.0, 3.6 - math.sin(u * math.pi * 3) ** 2 * 0.45), 0.045, bomb, seg=8)
    # farolas
    farol = mat_solido("farol", (255, 200, 120), emis=(255, 180, 100), fuerza=18)
    poste = mat_solido("poste", (24, 26, 30), 0.4, metal=0.6)
    for fx in (-5.0, -0.6, 4.6):
        cil((fx, 1.45, 1.5), 0.04, 3.0, poste)
        esfera((fx, 1.45, 3.05), 0.12, farol)
        l = bpy.data.lights.new("farola", "POINT"); l.energy = 140; l.color = (1.0, 0.72, 0.42); l.shadow_soft_size = 0.3
        lo = bpy.data.objects.new("farola", l); lo.location = (fx, 1.45, 2.9); bpy.context.scene.collection.objects.link(lo)
    # cabina roja y autobús rojo de dos pisos (genéricos)
    rojo = mat_solido("rojo", (150, 18, 22), 0.35)
    caja((-3.0, 2.6, 1.25), (0.45, 0.45, 1.25), rojo)
    caja((-3.0, 2.14, 1.25), (0.36, 0.02, 0.95), mat_solido("cabina_luz", (255, 236, 200), emis=(255, 230, 190), fuerza=2.0))
    bus = vacio((-12, -1.0, 0))
    caja((0, 0, 1.45), (2.6, 0.62, 1.25), rojo, bus)
    vbus = mat_solido("bus_luz", (255, 230, 180), emis=(255, 220, 170), fuerza=3.0)
    for z in (1.05, 2.15):
        for xx in np.arange(-2.1, 2.2, 0.75):
            caja((xx, 0.63, z), (0.3, 0.01, 0.22), vbus, bus)
    for xx in (-1.7, 1.7):
        cil((xx, 0.55, 0.32), 0.32, 0.18, mat_solido("rueda", (10, 10, 12)), bus, rot=(R(90), 0, 0))
    return bus


def hotel(ox, rng, vent):
    """Habitación de hotel de noche con puerta al balcón (pared del fondo en y=2) y ciudad detrás."""
    piso = mat_solido("piso", (52, 38, 30), 0.35)
    caja((ox, 0, -0.05), (3, 3, 0.05), piso)
    pared = mat_solido("pared", (34, 40, 56), 0.9)
    caja((ox - 2.2, 2.0, 1.4), (1.2, 0.08, 1.4), pared); caja((ox + 2.2, 2.0, 1.4), (1.2, 0.08, 1.4), pared)
    caja((ox, 2.0, 2.6), (1.0, 0.08, 0.2), pared)
    caja((ox - 3.0, 0, 1.4), (0.08, 3, 1.4), pared); caja((ox + 3.0, 0, 1.4), (0.08, 3, 1.4), pared)
    caja((ox, 0, 2.85), (3, 3, 0.05), mat_solido("techo", (20, 22, 30)))
    # cama, mesita y lámpara tenue
    caja((ox, -0.4, 0.25), (0.95, 1.05, 0.25), mat_solido("cama", (150, 150, 165), 0.9))
    caja((ox, -1.4, 0.65), (1.0, 0.08, 0.4), mat_solido("cabecero", (40, 30, 28), 0.7))
    caja((ox + 1.35, -1.2, 0.28), (0.25, 0.25, 0.28), mat_solido("mesita", (40, 30, 28)))
    esfera((ox + 1.35, -1.2, 0.7), 0.12, mat_solido("lampara", (255, 210, 150), emis=(255, 190, 120), fuerza=6))
    l = bpy.data.lights.new("lampara", "POINT"); l.energy = 70; l.color = (1, 0.75, 0.5)
    lo = bpy.data.objects.new("lampara", l); lo.location = (ox + 1.35, -1.2, 0.85); bpy.context.scene.collection.objects.link(lo)
    for pos_, en, colr in (((ox, -2.2, 2.2), 45, (0.6, 0.7, 1.0)), ((ox, 2.6, 2.0), 60, (0.5, 0.6, 1.0))):
        l2 = bpy.data.lights.new("relleno", "AREA"); l2.energy = en; l2.size = 1.5; l2.color = colr
        o2 = bpy.data.objects.new("relleno", l2); o2.location = pos_; bpy.context.scene.collection.objects.link(o2)
        o2.rotation_euler = (Vector((ox, 0.3, 0.8)) - Vector(pos_)).to_track_quat("-Z", "Y").to_euler()
    # cortinas
    tela = mat_solido("cortina", (70, 80, 110), 0.95)
    cort = [caja((ox + s * 0.85, 1.86, 1.25), (0.18, 0.04, 1.2), tela) for s in (-1, 1)]
    # balcón
    caja((ox, 2.8, -0.05), (1.6, 0.8, 0.05), mat_solido("balcon", (60, 62, 70), 0.2))
    baranda = mat_solido("baranda", (30, 32, 38), 0.3, metal=0.7)
    caja((ox, 3.55, 1.0), (1.6, 0.03, 0.03), baranda)
    for xx in np.arange(-1.5, 1.6, 0.25):
        caja((ox + xx, 3.55, 0.5), (0.012, 0.012, 0.5), baranda)
    ciudad_lejana(ox, 14, 160, rng, vent)
    fondo_ciudad(ox, rng)
    return cort


def construir():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = int(os.environ.get("MUESTRAS", "12"))
    sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 24; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = RW, RH
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 0, F(TOTAL)
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    w = bpy.data.worlds.new("noche"); sc.world = w; w.use_nodes = True
    N = w.node_tree.nodes; L = w.node_tree.links
    bg = N["Background"]; bg.inputs["Strength"].default_value = 0.9
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); cr = N.new("ShaderNodeValToRGB")
    L.new(tc.outputs["Generated"], sep.inputs[0]); L.new(sep.outputs["Z"], cr.inputs["Fac"])
    cr.color_ramp.elements[0].position = 0.45; cr.color_ramp.elements[0].color = lin((60, 40, 90))
    cr.color_ramp.elements[1].position = 0.75; cr.color_ramp.elements[1].color = lin((10, 14, 38))
    L.new(cr.outputs["Color"], bg.inputs["Color"])
    rng = np.random.default_rng(8)
    vent = [mat_solido(f"vent{k}", (20, 20, 26), emis=c, fuerza=f) for k, (c, f) in enumerate(
        (((255, 186, 110), 5), ((255, 226, 180), 3.5), ((130, 160, 255), 4), ((255, 110, 120), 3)))]
    E = {}
    E["bus"] = calle(rng, vent)
    E["cortinas"] = hotel(40, rng, vent)
    luna = bpy.data.lights.new("luna", "SUN"); luna.energy = 0.25; luna.color = (0.6, 0.7, 1.0)
    lo = bpy.data.objects.new("luna", luna); lo.rotation_euler = (R(60), 0, R(200)); sc.collection.objects.link(lo)
    # almas
    E["el"] = alma("AlmaEl", (110, 200, 255), (-3.5, 2.2, DE_PIE), ang=R(-90))
    E["ella_cafe"] = alma("AlmaEllaCafe", (200, 160, 255), (2.15, 2.75, 0.67), ang=R(150), ella=True, escala=0.92)
    E["ella"] = alma("AlmaElla", (200, 160, 255), (40.45, 3.25, DE_PIE * 0.92), ang=0, ella=True, escala=0.92)
    # silla del café para ella
    caja((2.15, 2.78, 0.37), (0.2, 0.2, 0.03), mat_solido("silla", (40, 30, 26)))
    caja((2.15, 2.78, 0.25), (0.03, 0.03, 0.13), mat_solido("silla", (40, 30, 26)))
    caja((1.85, 2.45, 0.85), (0.25, 0.25, 0.02), mat_solido("mesa_cafe", (60, 44, 34)))
    cil((1.85, 2.45, 0.48), 0.03, 0.74, mat_solido("silla", (40, 30, 26)))
    # móvil, lágrima
    E["movil"] = caja((0, 0.03, -0.02), (0.05, 0.004, 0.09), mat_solido("movil", (30, 40, 60), emis=(190, 215, 255), fuerza=6), E["el"]["mano_d"])
    E["lagrima"] = esfera((0, 0, 0), 0.018, mat_solido("lagrima", (220, 240, 255), emis=(200, 230, 255), fuerza=25), esc=(0.8, 0.8, 1.2))
    luz_l = bpy.data.lights.new("luz_lagrima", "POINT"); luz_l.energy = 0.6; luz_l.color = (0.8, 0.9, 1.0)
    ll = bpy.data.objects.new("luz_lagrima", luz_l); ll.parent = E["lagrima"]; sc.collection.objects.link(ll)
    # brillo suave de cada alma
    for k in ("el", "ella"):
        l = bpy.data.lights.new("brillo_" + k, "POINT"); l.energy = 6; l.color = (0.7, 0.85, 1.0) if k == "el" else (1.0, 0.7, 0.85)
        o = bpy.data.objects.new("brillo_" + k, l); o.parent = E[k]["espalda"]; o.location = (0, 0.3, 0.3); sc.collection.objects.link(o)
    # partículas cuando ella se deshace
    E["chispas"] = [esfera((0, -50, 0), 0.012, mat_solido("chispa", (255, 200, 230), emis=(255, 190, 225), fuerza=15), seg=8) for _ in range(60)]
    # cámara
    cd = bpy.data.cameras.new("cam"); cd.lens = 35; cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.0
    cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    mira = vacio((0, 0, 1))
    tc = cam.constraints.new("TRACK_TO"); tc.target = mira; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    cd.dof.focus_object = mira
    E["cam"], E["mira"] = cam, mira
    return sc, E


# ------------------------------------------------------------- historia
def animar(E):
    el, ellaC, ella = E["el"], E["ella_cafe"], E["ella"]
    cam, mira = E["cam"], E["mira"]
    # S1–S2: camina por la acera bajo la lluvia hasta el café (x≈1.6) y lo mira
    caminar(el, ((-3.6, 2.2), (1.55, 2.2)), 0, C[2], ang=R(-90))
    huella = mat_solido("huella", (170, 215, 255), emis=(150, 205, 255), fuerza=8)
    for k in range(int(C[2] / 0.53)):
        t = 0.3 + k * 0.53
        x = -3.6 + (1.55 + 3.6) * min(1, t / C[2])
        hu = caja((x, 2.2 + (0.09 if k % 2 else -0.09), 0.125), (0.09, 0.05, 0.004), huella)
        clave(hu, "scale", (0.09, 0.05, 0.004), F(t + 0.2)); clave(hu, "scale", (0.001, 0.001, 0.001), F(t + 1.6))
        ocultar(hu, F(t), F(t + 1.6))
    for J_ in (el, ella):
        n = J_["nucleo"]; e0 = tuple(n.scale)
        for k in range(int(TOTAL / 0.79) + 1):
            t = k * 0.79
            clave(n, "scale", tuple(v * 1.35 for v in e0), F(t)); clave(n, "scale", e0, F(t + 0.35))
    pose(el, "triste", F(C[2]) + 2)
    pose(el, "mirar_ventana", F(C[2] + 0.9))
    pose(el, "mirar_ventana", F(C[3] - 0.3))
    clave(el["root"], "rotation_euler", (0, 0, R(-90)), F(C[2] + 0.1))
    # el autobús pasa detrás
    clave(E["bus"], "location", (-14, -1.0, 0), 0); clave(E["bus"], "location", (16, -1.0, 0), F(C[2]))
    # el recuerdo de ella en el café aparece y se apaga
    pose(ellaC, "ella_cafe", 0)
    clave_valor(ellaC["vis"], 0.0, 0); clave_valor(ellaC["vis"], 0.0, F(C[2] + 0.4))
    clave_valor(ellaC["vis"], 1.0, F(C[2] + 1.2)); clave_valor(ellaC["vis"], 1.0, F(C[3] - 1.0)); clave_valor(ellaC["vis"], 0.0, F(C[3] - 0.2))
    # S3: hotel, sentado en la cama con el móvil
    ox = 40
    clave(el["root"], "location", (1.55, 2.2, DE_PIE), F(C[3]) - 1)
    clave(el["root"], "location", (ox, 0.45, 0.55), F(C[3]))
    clave(el["root"], "rotation_euler", (0, 0, R(-90)), F(C[3]) - 1)
    clave(el["root"], "rotation_euler", (0, 0, R(180)), F(C[3]))
    pose(el, "movil", F(C[3]))
    pose(el, "movil", F(C[5]) - 1, dict(cabeza=(R(36), 0, R(4))))
    ocultar(E["movil"], F(C[3]), F(C[5]))
    # S4: balcón, de espaldas, lluvia; la lágrima
    clave(el["root"], "location", (ox, 0.45, 0.55), F(C[5]) - 1)
    clave(el["root"], "location", (ox - 0.25, 3.2, DE_PIE), F(C[5]))
    clave(el["root"], "rotation_euler", (0, 0, R(180)), F(C[5]) - 1)
    clave(el["root"], "rotation_euler", (0, 0, 0), F(C[5]))
    pose(el, "baranda", F(C[5]))
    pose(el, "lagrima", F(C[6] + 0.6))
    pose(el, "lagrima", F(C[7]) - 2)
    # lágrima: sale del ojo, baja por la mejilla y cae a cámara lenta
    cab = Vector((ox - 0.25, 3.2, DE_PIE + 0.56 + 0.16 + 0.0))
    ojo = cab + Vector((0.07, 0.17, 0.04))
    lg = E["lagrima"]
    for t, d in ((C[6] + 0.9, (0, 0, 0)), (C[6] + 1.8, (0.005, 0.01, -0.07)), (C[6] + 2.4, (0.008, 0.03, -0.14)), (C[7] - 0.05, (0.01, 0.06, -0.9))):
        clave(lg, "location", tuple(ojo + Vector(d)), F(t))
    ocultar(lg, F(C[6] + 0.9), F(C[7]))
    # S5: el recuerdo de ella aparece a su lado en el balcón, se dan la mano y ella se deshace en luz
    pose(el, "mano_con_ella", F(C[7]))
    pose(ella, "ella_mano", F(C[7]))
    pose(el, "mano_con_ella", F(C[9]) - 1, dict(cabeza=(R(-10), 0, R(-10))))
    clave_valor(ella["vis"], 0.0, 0); clave_valor(ella["vis"], 0.0, F(C[7] + 0.2)); clave_valor(ella["vis"], 1.0, F(C[7] + 1.4))
    clave_valor(ella["vis"], 1.0, F(C[8] + 1.4)); clave_valor(ella["vis"], 0.0, F(C[9] - 0.3))
    ocultar(ella["root"], F(C[7]), F(C[9]))
    rng = np.random.default_rng(3)
    base = Vector((40.45, 3.25, DE_PIE * 0.92))
    for k, ch in enumerate(E["chispas"]):
        t0 = C[8] + 1.2 + rng.uniform(0, 1.2)
        p0 = base + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.15, 0.15), rng.uniform(-0.7, 0.75)))
        p1 = p0 + Vector((rng.uniform(-0.6, 0.6), rng.uniform(0.5, 2.0), rng.uniform(1.5, 3.5)))
        clave(ch, "location", tuple(p0), F(t0)); clave(ch, "location", tuple(p1), F(t0 + 2.2))
        clave(ch, "scale", (1, 1, 1), F(t0 + 1.2)); clave(ch, "scale", (0.01, 0.01, 0.01), F(t0 + 2.2))
        ocultar(ch, F(t0), F(t0 + 2.2))
    # S6: solo; guarda el móvil y se queda mirando la ciudad
    pose(el, "baranda", F(C[9]))
    pose(el, "triste", F(C[10]), dict(cabeza=(R(-6), 0, 0)))
    pose(el, "triste", F(TOTAL))
    # cortinas meciéndose
    for k, c in enumerate(E["cortinas"]):
        for f in range(F(C[3]), F(TOTAL) + 1, 8):
            clave(c, "rotation_euler", (R(4) * math.sin(f / FPS * 1.3 + k), 0, 0), f)
    # cámara: (inicio, fin) de cada plano = (posición, mira, distancia focal)
    X = lambda t: -3.6 + (1.55 + 3.6) * min(1, t / C[2])           # x del alma mientras camina
    planos = [
        (0, C[1], ((X(0) + 2.3, 0.2, 0.7), (X(0), 2.2, 1.25), 32), ((X(C[1]) + 2.0, 0.35, 0.75), (X(C[1]), 2.2, 1.3), 32)),
        (C[1], C[2], ((X(C[1]) + 0.6, -3.2, 1.0), (X(C[1]), 2.2, 1.3), 38), ((X(C[2]), -2.9, 1.1), (X(C[2]), 2.3, 1.35), 38)),
        (C[2], C[3], ((0.2, 0.6, 1.5), (1.95, 2.6, 1.05), 34), ((0.4, 0.85, 1.45), (1.95, 2.6, 1.0), 38)),
        (C[3], C[4], ((ox + 0.4, -2.4, 1.2), (ox, 0.4, 0.85), 32), ((ox + 0.25, -2.1, 1.15), (ox, 0.4, 0.85), 34)),
        (C[4], C[5], ((ox + 0.45, -0.75, 1.05), (ox, 0.25, 0.78), 38), ((ox + 0.4, -0.65, 1.0), (ox, 0.25, 0.76), 42)),
        (C[5], C[6], ((ox + 0.3, -0.6, 1.4), (ox - 0.2, 3.3, 1.5), 32), ((ox + 0.2, 0.2, 1.4), (ox - 0.2, 3.4, 1.5), 32)),
        (C[6], C[7], ((ox + 0.6, 4.45, 1.75), (ox - 0.22, 3.3, 1.55), 35), ((ox + 0.5, 4.3, 1.7), (ox - 0.2, 3.32, 1.5), 40)),
        (C[7], C[9], ((ox, 1.0, 1.45), (ox + 0.1, 3.3, 1.35), 34), ((ox, 1.6, 1.5), (ox + 0.1, 3.3, 1.4), 38)),
        (C[9], TOTAL, ((ox - 0.2, 1.4, 1.9), (ox - 0.2, 3.4, 1.4), 32), ((ox - 0.2, 0.2, 3.6), (ox - 0.2, 6.0, 1.0), 28)),
    ]
    for t0, t1, a, b in planos:
        for t, (pos, mi, lens) in ((t0, a), (t1 - 1 / FPS, b)):
            clave(cam, "location", pos, F(t)); clave(mira, "location", mi, F(t))
            cam.data.lens = lens; cam.data.keyframe_insert("lens", frame=F(t))
    for o in (cam, mira):
        for fc in getattr(o.animation_data.action, "fcurves", []) or []:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


# ------------------------------------------------------------- postproducción
FUENTE = os.path.join(RAIZ, "fuentes", "instrumentserif-italic.ttf")
_f = {}


def serif(t):
    if t not in _f:
        _f[t] = ImageFont.truetype(FUENTE, t)
    return _f[t]


PIXEL = os.path.join(RAIZ, "fuentes", "Jersey10-Regular.ttf")
_pf = {}


def pixel_txt(txt, tam=30, k=3, color=(255, 255, 255)):
    """Texto pixel nítido: blanco con contorno negro, dibujado pequeño y ampliado sin suavizar."""
    if tam not in _pf:
        _pf[tam] = ImageFont.truetype(PIXEL, tam)
    f = _pf[tam]
    l, t, r, b = f.getbbox(txt, stroke_width=2)
    im = Image.new("RGBA", (r - l + 6, b - t + 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); d.fontmode = "1"
    d.text((3 - l, 3 - t), txt, font=f, fill=color + (255,), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


def subtitulo(texto, u):
    """Frase de la voz en pixel, apareciendo palabra por palabra (u = fracción dicha)."""
    pal = texto.split()
    n = max(1, int(math.ceil(len(pal) * min(1, u * 1.15))))
    lineas, act = [], ""
    for p in pal[:n]:
        prueba = (act + " " + p).strip()
        if pixel_txt(prueba).width > W - 120 and act:
            lineas.append(act); act = p
        else:
            act = prueba
    lineas.append(act)
    ims = [pixel_txt(x) for x in lineas]
    out = Image.new("RGBA", (W, sum(i.height for i in ims) + 10 * len(ims)), (0, 0, 0, 0))
    y = 0
    for i in ims:
        out.alpha_composite(i, ((W - i.width) // 2, y)); y += i.height + 10
    return out


def lluvia(t, intensidad, rng_drops):
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    n = int(len(rng_drops) * intensidad)
    for x0, y0, v, ln, a in rng_drops[:n]:
        y = (y0 + v * t) % (H + 200) - 100
        x = (x0 - 0.18 * v * t) % W
        d.line((x, y, x - ln * 0.18, y + ln), fill=(200, 215, 255, int(a)), width=2)
    return capa


def chat(tl):
    """Burbuja de chat que se escribe y se borra (escena del móvil)."""
    msg = "te extraño"
    if tl < 0.4:
        return None
    k = int(min(len(msg), (tl - 0.4) / 0.16)) if tl < 2.2 else max(0, len(msg) - int((tl - 2.2) / 0.08))
    txt = msg[:k] + ("|" if int(tl * 3) % 2 == 0 else "")
    im = Image.new("RGBA", (620, 150), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 619, 149), radius=60, fill=(30, 36, 52, 215), outline=(150, 190, 255, 160), width=3)
    t_ = pixel_txt(txt or " ", 30, 3)
    im.alpha_composite(t_, (40, (150 - t_.height) // 2))
    return im


FIN_TARJETA = C[10] + 0.1
REFLEXION = "Extrañar a alguien no significa que tengas que volver. A veces solo significa que fue real."


def tarjeta_final(fondo, u):
    """Cierre: fondo desenfocado y oscuro, carátula pixelada, título, álbum y una reflexión en letra pixel."""
    bg = fondo.convert("RGB").filter(ImageFilter.GaussianBlur(int(6 + 18 * u))).convert("RGBA")
    bg.alpha_composite(Image.new("RGBA", (W, H), (8, 8, 20, int(150 * u))))
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    car = os.path.join(SALIDA, "caratula.jpg")
    y = 330
    if os.path.exists(car):
        c = Image.open(car).convert("RGB").resize((56, 56), Image.BILINEAR).resize((520, 520), Image.NEAREST).convert("RGBA")
        capa.alpha_composite(c, ((W - 520) // 2, y)); y += 560
    for txt, tam, col in (("Lagrimita -", 34, (255, 255, 255)), ("Feid & Álvaro Díaz", 34, (255, 255, 255)), ("BABYXXITA MOR - 2026", 22, (200, 205, 220))):
        im = pixel_txt(txt, tam, 3, col); capa.alpha_composite(im, ((W - im.width) // 2, y)); y += im.height + 6
    y += 30
    pal, linea, lineas = REFLEXION.split(), "", []
    for p in pal:
        pr = (linea + " " + p).strip()
        if pixel_txt(pr, 24, 3).width > W - 110 and linea:
            lineas.append(linea); linea = p
        else:
            linea = pr
    lineas.append(linea)
    for l_ in lineas:
        im = pixel_txt(l_, 24, 3); capa.alpha_composite(im, ((W - im.width) // 2, y)); y += im.height + 4
    capa.putalpha(Image.eval(capa.getchannel("A"), lambda v: int(v * u)))
    bg.alpha_composite(capa)
    return bg


def montar(muestra=False, cancion=None):
    frames = os.path.join(SALIDA, "frames")
    rng = np.random.default_rng(21)
    gotas = [(rng.uniform(0, W), rng.uniform(0, H + 200), rng.uniform(1400, 2200), rng.uniform(40, 110), rng.uniform(40, 120)) for _ in range(420)]
    yy, xx = np.mgrid[0:H, 0:W]
    vig = np.clip(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2, 0, 1)[..., None]
    grano = [rng.normal(0, 5, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1) for _ in range(6)]
    durs = {}
    for t0_, nom, txt in VOCES:
        r_ = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                             os.path.join(SALIDA, "voces", nom + ".mp3")], capture_output=True, text=True)
        durs[nom] = float(r_.stdout.strip() or 2.5)
    reloj = pixel_txt("3:07 a. m.", 26, 3, (170, 210, 255))
    mp4 = os.path.join(SALIDA, "mudo.mp4")
    n = F(TOTAL)
    cuadros = range(n) if not muestra else [F((a + b) / 2) for a, b in zip(C[:-1], C[1:])] + [F(0), F(TOTAL) - 4]
    ff = None if muestra else subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", mp4], stdin=subprocess.PIPE)
    cache = {}

    def carga(fi):
        fi = min(fi - fi % PASO, n - n % PASO)
        if fi not in cache:
            if len(cache) > 4:
                cache.pop(min(cache))
            p = os.path.join(frames, f"f_{fi:04d}.png")
            im = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS)
            a = np.asarray(im).astype(np.float32) / 255
            # bloom: lo brillante se difumina y se suma
            br = np.clip(a - 0.55, 0, 1)
            b1 = np.asarray(Image.fromarray((br * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10))).astype(np.float32) / 255
            b2 = np.asarray(Image.fromarray((br * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(34))).astype(np.float32) / 255
            a = a + b1 * 0.7 + b2 * 0.9
            cache[fi] = a
        return cache[fi]

    for fi in cuadros:
        t = fi / FPS
        a0 = carga(fi)
        if fi % PASO and not muestra:
            a = (a0 + carga(fi + PASO)) / 2
        else:
            a = a0
        recuerdo = C[2] <= t < C[3] or C[7] <= t < C[9]
        # gradación: noche fría; recuerdos más cálidos y suaves
        if recuerdo:
            g = np.array([1.08, 0.96, 0.86])
        else:
            g = np.array([0.9, 0.98, 1.1])
        a = a * g
        lum = a.mean(axis=2, keepdims=True)
        a = lum + (a - lum) * (0.8 if recuerdo else 0.92)
        a = a * (1 - vig * 0.55)
        a = np.clip(a * 255 + grano[(fi // PASO) % 6], 0, 255).astype(np.uint8)
        fr = Image.fromarray(a).convert("RGBA")
        inten = 0.55 if t < C[3] else (0.0 if t < C[5] else (1.0 if C[8] <= t < C[9] else 0.75))
        if inten:
            fr.alpha_composite(lluvia(t, inten, gotas))
        if C[4] <= t < C[5]:
            b = chat(t - C[4])
            if b:
                fr.alpha_composite(b, ((W - b.width) // 2, 900))
        for t0_, nom, txt in VOCES:
            d_ = durs[nom]
            if t0_ <= t < t0_ + d_ + 0.9:
                sub = subtitulo(txt, (t - t0_) / d_)
                fr.alpha_composite(sub, (0, 1180))
        if C[3] <= t < C[5]:
            fr.alpha_composite(reloj, ((W - reloj.width) // 2, 300))
        if t >= FIN_TARJETA:
            fr = tarjeta_final(fr, min(1.0, (t - FIN_TARJETA) / 0.7))
        out = np.asarray(fr.convert("RGB"))
        if muestra:
            Image.fromarray(out).resize((360, 640)).save(os.path.join(SALIDA, f"muestra_{fi:04d}.png"))
        else:
            ff.stdin.write(out.tobytes())
    if muestra:
        return
    ff.stdin.close(); ff.wait()
    audio_final(mp4, cancion)


def audio_final(mp4, cancion):
    import soundfile as sf
    sr = 48000
    n = int((TOTAL + 0.5) * sr)
    rng = np.random.default_rng(5)
    # lluvia suave (ruido filtrado) para las dos versiones
    from scipy.signal import butter, lfilter
    b, a = butter(2, [300 / (sr / 2), 6000 / (sr / 2)], btype="band")
    lluv = lfilter(b, a, rng.standard_normal(n)).astype(np.float32)
    lluv = lluv / np.abs(lluv).max() * 0.05
    voces = np.zeros(n, np.float32)
    for t0, nombre, _ in VOCES:
        wav = os.path.join(SALIDA, "voces", nombre + ".wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(SALIDA, "voces", nombre + ".mp3"), "-ac", "1", "-ar", str(sr), wav], check=True)
        v, _ = sf.read(wav, dtype="float32")
        i = int(t0 * sr); voces[i:i + len(v)] += v[:n - i] * 0.9
    sf.write(os.path.join(SALIDA, "voces.wav"), voces, sr)
    sf.write(os.path.join(SALIDA, "lluvia.wav"), lluv, sr)
    sin = os.path.join(SALIDA, f"{SLUG}-solo-voces.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-i", os.path.join(SALIDA, "voces.wav"), "-i", os.path.join(SALIDA, "lluvia.wav"),
                    "-filter_complex", "[1:a]acompressor=threshold=0.1:ratio=3,pan=stereo|c0=c0|c1=c0[v];[2:a]pan=stereo|c0=c0|c1=c0[l];"
                    "[v][l]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", sin], check=True)
    print("OK →", sin)
    if cancion:
        con = os.path.join(SALIDA, f"{SLUG}-con-cancion.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-ss", str(INICIO), "-t", str(TOTAL + 0.2), "-i", cancion,
                        "-i", os.path.join(SALIDA, "voces.wav"), "-i", os.path.join(SALIDA, "lluvia.wav"), "-filter_complex",
                        f"[1:a]aresample=48000,afade=t=out:st={TOTAL - 1.6:.2f}:d=1.6,volume=0.8[s];"
                        "[2:a]acompressor=threshold=0.1:ratio=3,pan=stereo|c0=c0|c1=c0,volume=1.6,asplit=2[v1][v2];"
                        "[s][v1]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=350[sd];"
                        "[3:a]pan=stereo|c0=c0|c1=c0[l];[sd][v2][l]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", con], check=True)
        print("OK →", con)
    for f_ in (mp4, os.path.join(SALIDA, "voces.wav"), os.path.join(SALIDA, "lluvia.wav")):
        os.remove(f_)


def portada():
    f = F(C[6] + 2.0); f -= f % PASO
    im = Image.open(os.path.join(SALIDA, "frames", f"f_{f:04d}.png")).convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")
    im.alpha_composite(Image.new("RGBA", (W, H), (10, 14, 30, 70)))
    t1 = pixel_txt("Lagrimita", 44, 4); t2 = pixel_txt("almas que recuerdan", 24, 3, (190, 220, 255))
    im.alpha_composite(t1, ((W - t1.width) // 2, 760)); im.alpha_composite(t2, ((W - t2.width) // 2, 990))
    im.convert("RGB").save(os.path.join(SALIDA, "portada.png"))


if __name__ == "__main__":
    os.makedirs(os.path.join(SALIDA, "frames"), exist_ok=True)
    muestra = "--muestra" in sys.argv
    cancion = sys.argv[sys.argv.index("--audio") + 1] if "--audio" in sys.argv else None
    sc, E = construir()
    animar(E)
    lista = [F((a + b) / 2) for a, b in zip(C[:-1], C[1:])] + [0, F(TOTAL) - 4] if muestra else range(0, F(TOTAL) + 1, PASO)
    import time
    for fi in lista:
        fi -= fi % PASO
        p = os.path.join(SALIDA, "frames", f"f_{fi:04d}.png")
        if os.path.exists(p) and not muestra:
            continue
        t0 = time.time()
        sc.frame_set(fi); sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print(f"  fotograma {fi}/{F(TOTAL)} ({time.time() - t0:.1f}s)", flush=True)
    if muestra:
        montar(True)
    else:
        montar(False, cancion)
        portada()
