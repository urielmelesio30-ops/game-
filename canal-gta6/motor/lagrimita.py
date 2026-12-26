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
INICIO, FIN = 50.6, 87.03         # fragmento de la canción
TOTAL = FIN - INICIO
# compases (en segundos del vídeo)
C = [1.25, 4.45, 7.66, 10.86, 14.07, 17.25, 20.45, 23.66, 26.86, 30.07, 33.25, 36.43]
VOCES = [(0.35, "v1", "Me fui lejos… pensando que así te iba a olvidar."),
         (7.9, "v2", "Pero te veo en todos lados."),
         (14.3, "v3", "Te escribo a las tres de la mañana… y lo borro."),
         (24.0, "v4", "Sé que no me necesitas."),
         (30.4, "v5", "Pero yo todavía te recuerdo.")]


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
    """Fantasma: casi transparente de frente, brillante en los bordes. Devuelve (material, nodo de fuerza, nodo de mezcla)."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.4
    mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = alfa; mr.inputs["To Max"].default_value = 1.0
    L.new(lw.outputs["Facing"], mr.inputs["Value"])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 1.0   # visibilidad 0..1
    L.new(mr.outputs["Result"], mul.inputs[0])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = lin(rgb); em.inputs["Strength"].default_value = fuerza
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
def alma(nombre, color, pos, ang=0.0, ella=False, escala=1.0):
    m, vis = mat_alma(nombre, color)
    root = vacio(pos); root.rotation_euler = (0, 0, ang); root.scale = (escala,) * 3
    J = dict(root=root, vis=vis, mat=m)

    def bola(padre, loc, r):
        mb = bpy.data.metaballs.new(nombre)
        mb.resolution = 0.05; mb.render_resolution = 0.022; mb.threshold = 0.6
        e = mb.elements.new(); e.co = (0, 0, 0); e.radius = r; e.stiffness = 2.0
        o = bpy.data.objects.new(nombre, mb); bpy.context.scene.collection.objects.link(o)
        o.parent = padre; o.location = loc
        if not mb.materials:
            mb.materials.append(m)
        return o

    esp = vacio((0, 0, 0), root); J["espalda"] = esp
    for z, r in ((0.06, 0.2), (0.22, 0.22), (0.38, 0.21)):
        bola(esp, (0, 0, z), r)
    cab = vacio((0, 0, 0.56), esp); J["cabeza"] = cab
    bola(cab, (0, 0, 0.0), 0.08)
    bola(cab, (0, 0.01, 0.16), 0.2)
    if ella:
        for p, r in (((0, -0.07, 0.14), 0.18), ((0, -0.09, 0.0), 0.15), ((0.09, -0.06, 0.02), 0.11), ((-0.09, -0.06, 0.02), 0.11)):
            bola(cab, p, r)
    for lado, s in (("i", -1), ("d", 1)):
        hom = vacio((s * 0.2, 0, 0.42), esp); J["brazo_" + lado] = hom
        for d in (0.0, 0.13, 0.26):
            bola(hom, (0, 0, -d), 0.085)
        codo = vacio((0, 0, -0.28), hom); J["codo_" + lado] = codo
        for d in (0.0, 0.12, 0.24):
            bola(codo, (0, 0, -d), 0.075)
        mano = vacio((0, 0, -0.28), codo); J["mano_" + lado] = mano
        bola(mano, (0, 0, 0), 0.075)
        cad = vacio((s * 0.1, 0, -0.02), root); J["pierna_" + lado] = cad
        for d, r in ((0.0, 0.12), (0.14, 0.11), (0.28, 0.1), (0.4, 0.09)):
            bola(cad, (0, 0, -d), r)
        rod = vacio((0, 0, -0.42), cad); J["rodilla_" + lado] = rod
        for d, r in ((0.0, 0.085), (0.14, 0.08), (0.28, 0.075), (0.4, 0.07)):
            bola(rod, (0, 0, -d), r)
        bola(rod, (0, 0.06, -0.45), 0.075)
    return J


R = math.radians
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
    caja((2.0, 3.17, 1.05), (1.1, 0.02, 0.75), mat_solido("cafe_luz", (255, 200, 140), emis=(255, 196, 130), fuerza=3.5))
    caja((2.0, 2.95, 2.05), (1.25, 0.32, 0.06), mat_solido("toldo", (24, 64, 48), 0.6), rot=(R(-18), 0, 0))
    for fx in (0.88, 3.12):
        caja((fx, 3.12, 1.05), (0.06, 0.08, 0.82), mat_solido("marco", (20, 22, 26)))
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
    l = bpy.data.lights.new("lampara", "POINT"); l.energy = 20; l.color = (1, 0.75, 0.5)
    lo = bpy.data.objects.new("lampara", l); lo.location = (ox + 1.35, -1.2, 0.85); bpy.context.scene.collection.objects.link(lo)
    # cortinas
    tela = mat_solido("cortina", (70, 80, 110), 0.95)
    cort = [caja((ox + s * 0.85, 1.86, 1.25), (0.18, 0.04, 1.2), tela) for s in (-1, 1)]
    # balcón
    caja((ox, 2.8, -0.05), (1.6, 0.8, 0.05), mat_solido("balcon", (60, 62, 70), 0.2))
    baranda = mat_solido("baranda", (30, 32, 38), 0.3, metal=0.7)
    caja((ox, 3.55, 1.0), (1.6, 0.03, 0.03), baranda)
    for xx in np.arange(-1.5, 1.6, 0.25):
        caja((ox + xx, 3.55, 0.5), (0.012, 0.012, 0.5), baranda)
    ciudad_lejana(ox, 14, 120, rng, vent)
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
    w.node_tree.nodes["Background"].inputs["Color"].default_value = lin((14, 18, 34))
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
    rng = np.random.default_rng(8)
    vent = [mat_solido(f"vent{k}", (20, 20, 26), emis=c, fuerza=f) for k, (c, f) in enumerate(
        (((255, 186, 110), 5), ((255, 226, 180), 3.5), ((130, 160, 255), 4), ((255, 110, 120), 3)))]
    E = {}
    E["bus"] = calle(rng, vent)
    E["cortinas"] = hotel(40, rng, vent)
    luna = bpy.data.lights.new("luna", "SUN"); luna.energy = 0.25; luna.color = (0.6, 0.7, 1.0)
    lo = bpy.data.objects.new("luna", luna); lo.rotation_euler = (R(60), 0, R(200)); sc.collection.objects.link(lo)
    # almas
    E["el"] = alma("AlmaEl", (150, 205, 255), (-3.5, 2.2, DE_PIE), ang=R(-90))
    E["ella_cafe"] = alma("AlmaEllaCafe", (255, 170, 210), (2.0, 3.6, 0.55), ang=R(180), ella=True, escala=0.92)
    E["ella"] = alma("AlmaElla", (255, 170, 210), (40.45, 3.25, DE_PIE * 0.92), ang=0, ella=True, escala=0.92)
    # silla del café para ella
    caja((2.0, 3.55, 0.25), (0.22, 0.22, 0.03), mat_solido("silla", (40, 30, 26)))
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
        (0, C[1], ((X(0) + 1.4, 1.0, 0.45), (X(0), 2.2, 1.2), 30), ((X(C[1]) + 1.1, 1.05, 0.5), (X(C[1]), 2.2, 1.25), 30)),
        (C[1], C[2], ((X(C[1]) + 0.6, -3.2, 1.0), (X(C[1]), 2.2, 1.3), 38), ((X(C[2]), -2.9, 1.1), (X(C[2]), 2.3, 1.35), 38)),
        (C[2], C[3], ((0.55, 1.25, 1.55), (2.0, 3.5, 1.05), 40), ((0.75, 1.45, 1.5), (2.0, 3.5, 1.0), 44)),
        (C[3], C[4], ((ox + 0.25, -1.9, 1.0), (ox, 0.4, 0.95), 34), ((ox + 0.15, -1.6, 1.0), (ox, 0.4, 0.95), 36)),
        (C[4], C[5], ((ox - 0.15, -0.35, 1.25), (ox, 0.25, 0.95), 50), ((ox - 0.1, -0.3, 1.2), (ox, 0.25, 0.92), 55)),
        (C[5], C[6], ((ox + 0.3, -0.6, 1.4), (ox - 0.2, 3.3, 1.5), 32), ((ox + 0.2, 0.2, 1.4), (ox - 0.2, 3.4, 1.5), 32)),
        (C[6], C[7], ((ox + 0.55, 3.75, 1.7), (ox - 0.2, 3.3, 1.62), 60), ((ox + 0.45, 3.7, 1.62), (ox - 0.18, 3.35, 1.5), 70)),
        (C[7], C[9], ((ox, 1.0, 1.45), (ox + 0.1, 3.3, 1.35), 34), ((ox, 1.6, 1.5), (ox + 0.1, 3.3, 1.4), 38)),
        (C[9], TOTAL, ((ox - 0.2, 2.4, 1.7), (ox - 0.2, 3.4, 1.5), 32), ((ox - 0.2, 1.2, 3.4), (ox - 0.2, 6.0, 1.2), 28)),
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


TEXTOS = [  # (desde, hasta, texto, tamaño, y)
    (0.0, C[1] - 0.2, "Me fui lejos para olvidarte", 92, 1240),
    (C[2] + 0.3, C[3] - 0.3, "y te vi en todos lados", 80, 1320),
    (C[4] + 0.2, C[5] - 0.3, "3:07 a. m.", 70, 1320),
    (C[6] + 0.8, C[7] - 0.2, "una lagrimita", 96, 1300),
    (C[8], C[9] - 0.3, "sé que no me necesitas", 80, 1320),
    (C[10], TOTAL, "pero yo todavía te recuerdo", 76, 1300),
]


def texto_img(txt, tam):
    f = serif(tam)
    l, t, r, b = f.getbbox(txt)
    im = Image.new("RGBA", (r - l + 80, b - t + 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((40 - l, 40 - t), txt, font=f, fill=(255, 255, 255, 255))
    glow = im.filter(ImageFilter.GaussianBlur(14))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.alpha_composite(Image.eval(glow, lambda v: int(v * 0.8)))
    out.alpha_composite(im)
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
    d.text((48, 26), txt, font=serif(84), fill=(235, 240, 255))
    return im


def montar(muestra=False, cancion=None):
    frames = os.path.join(SALIDA, "frames")
    rng = np.random.default_rng(21)
    gotas = [(rng.uniform(0, W), rng.uniform(0, H + 200), rng.uniform(1400, 2200), rng.uniform(40, 110), rng.uniform(40, 120)) for _ in range(420)]
    yy, xx = np.mgrid[0:H, 0:W]
    vig = np.clip(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2, 0, 1)[..., None]
    grano = [rng.normal(0, 5, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1) for _ in range(6)]
    textos = [(a, b, texto_img(t, s), y) for a, b, t, s, y in TEXTOS]
    mp4 = os.path.join(SALIDA, "mudo.mp4")
    n = F(TOTAL)
    cuadros = range(n) if not muestra else [F((a + b) / 2) for a, b in zip(C[:-1], C[1:])] + [F(0)]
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
                fr.alpha_composite(b, ((W - b.width) // 2, 1060))
        for a_, b_, im, y in textos:
            if a_ <= t < b_:
                al = min(1, (t - a_) / 0.5, (b_ - t) / 0.4) if a_ > 0 else min(1, (b_ - t) / 0.4)
                tim = im.copy(); tim.putalpha(Image.eval(im.getchannel("A"), lambda v, al=al: int(v * al)))
                fr.alpha_composite(tim, ((W - im.width) // 2, y - im.height // 2))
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
    t1 = texto_img("Lagrimita", 190); t2 = texto_img("una historia de almas que recuerdan", 58)
    im.alpha_composite(t1, ((W - t1.width) // 2, 760)); im.alpha_composite(t2, ((W - t2.width) // 2, 990))
    im.convert("RGB").save(os.path.join(SALIDA, "portada.png"))


if __name__ == "__main__":
    os.makedirs(os.path.join(SALIDA, "frames"), exist_ok=True)
    muestra = "--muestra" in sys.argv
    cancion = sys.argv[sys.argv.index("--audio") + 1] if "--audio" in sys.argv else None
    sc, E = construir()
    animar(E)
    lista = [F((a + b) / 2) for a, b in zip(C[:-1], C[1:])] + [0] if muestra else range(0, F(TOTAL) + 1, PASO)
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
