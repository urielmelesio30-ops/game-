# -*- coding: utf-8 -*-
"""Audio de «La última gota» (vídeo del usuario, imagen intacta): la canción en dos tramos unidos en el compás
(fundido de un tiempo, volumen igualado), voces de ElevenLabs en el segundo de cada subtítulo, la música baja
cuando hablan, aviso del móvil y normalización a -14 LUFS. Uso: python mezcla_ultima_gota.py VIDEO CANCION"""
import json, os, subprocess, sys
import numpy as np
import soundfile as sf

AQUI = os.path.dirname(os.path.abspath(__file__))
SAL = os.path.join(os.path.dirname(AQUI), "salida", "43-la-ultima-gota")
VIDEO, CANCION = sys.argv[1], sys.argv[2]
SR = 48000
DUR = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", VIDEO], capture_output=True, text=True).stdout)
N = int(DUR * SR)
OFF_A, OFF_B = 47.37, 113.77      # canción: tramo A desde 0:47.37; tramo B alineado al compás (un tiempo antes que el corte original)
UNION, TIEMPO = 36.48, 0.79       # la unión cae en el tiempo fuerte del compás; fundido de un tiempo
AVISO = 55.15


def leer(path, inicio, dur):
    tmp = os.path.join(SAL, "_tmp.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{inicio:.3f}", "-t", f"{dur:.3f}", "-i", path, "-vn", "-ac", "2", "-ar", str(SR), tmp], check=True)
    a, _ = sf.read(tmp, dtype="float32"); os.remove(tmp)
    return a


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)) + 1e-9)


# --- canción
a = leer(CANCION, OFF_A, UNION + 0.2)
b = leer(CANCION, OFF_B + UNION - TIEMPO, DUR - (UNION - TIEMPO) + 0.2)
g = rms(a[int((UNION - 4) * SR):int((UNION - TIEMPO) * SR)]) / rms(b[int(TIEMPO * SR):int((TIEMPO + 4) * SR)])
b *= min(1.4, max(0.7, g))
mus = np.zeros((N, 2), np.float32)
from scipy.signal import butter, sosfilt


def barrido(x, cortes, tipo):
    """Filtro que se va moviendo: mezcla versiones filtradas con distintos cortes a lo largo del tramo."""
    vers = [sosfilt(butter(2, c / (SR / 2), btype=tipo, output="sos"), x, axis=0) if c else x for c in cortes]
    n = len(x); out = np.zeros_like(x)
    pos = np.linspace(0, len(vers) - 1, n)
    for j in range(len(vers)):
        w = np.clip(1 - np.abs(pos - j), 0, 1)[:, None]
        out += vers[j] * w
    return out


# tramo A hasta un compás antes de la lágrima; en ese compás se va "bajo el agua" y deja un eco
T0 = UNION - 2 * TIEMPO                                   # empieza la transición (2 tiempos antes del golpe)
i0, i1 = int(T0 * SR), int(UNION * SR)
mus[:i0] = a[:i0]
tr = a[i0:i1].copy()
tr = barrido(tr, [None, 6000, 2500, 1200, 600, 350], "lowpass")
caida = np.cos(np.linspace(0, np.pi / 2, i1 - i0))[:, None]
mus[i0:i1] += tr * caida
# cola de eco del tramo A (reverb sintética de 2.5 s) que se funde con el tramo B
rng = np.random.default_rng(7)
L = int(2.5 * SR)
ir = (rng.standard_normal(L) * np.exp(-np.arange(L) / (0.55 * SR))).astype(np.float32); ir[:int(0.01 * SR)] = 0; ir /= np.sqrt(np.sum(ir ** 2))
from scipy.signal import fftconvolve
fuente = barrido(a[i0:i1].copy(), [1500, 900, 600], "lowpass") * np.hanning(2 * (i1 - i0))[i1 - i0:, None]
cola = np.stack([fftconvolve(fuente[:, c], ir)[: (i1 - i0) + L] for c in range(2)], 1) * 0.55
e = min(N, i0 + len(cola)); mus[i0:e] += cola[:e - i0]
# tramo B: entra desde abajo (filtro que se abre) y golpea en el tiempo fuerte, justo con la lágrima
ib0 = int((UNION - TIEMPO * 2) * SR)
b_ini = b[:i1 - ib0].copy() if (UNION - TIEMPO) * SR <= ib0 + len(b) else None
off_b = int(TIEMPO * SR)                                  # b empieza en (UNION - TIEMPO); retrocede un tiempo más con leer()
b2 = leer(CANCION, OFF_B + UNION - 2 * TIEMPO, DUR - (UNION - 2 * TIEMPO) + 0.2) * min(1.4, max(0.7, g))
entra = b2[:i1 - ib0].copy()
entra = barrido(entra, [900, 500, 250, 120, None], "highpass")
sube = (np.sin(np.linspace(0, np.pi / 2, i1 - ib0)) ** 2)[:, None]
mus[ib0:i1] += entra * sube
resto = min(N - i1, len(b2) - (i1 - ib0))
mus[i1:i1 + resto] += b2[i1 - ib0:i1 - ib0 + resto]
# gota de agua en el golpe (coincide con la lágrima)
tg = np.arange(int(0.6 * SR)) / SR
fq = 1800 * np.exp(-tg * 14) + 650
gota = (np.sin(2 * np.pi * np.cumsum(fq) / SR) * np.exp(-tg * 11) * 0.28).astype(np.float32)
gota = np.stack([fftconvolve(gota, ir * 0.5)[:len(gota) + L // 2] + np.pad(gota, (0, L // 2))] * 2, 1)
s_ = int((UNION - 0.02) * SR); e_ = min(N, s_ + len(gota)); mus[s_:e_] += gota[:e_ - s_]
f = int(2.2 * SR); mus[-f:] *= np.linspace(1, 0, f)[:, None] ** 2          # cierre suave

# --- voces: se conservan respiros, entradas y salidas suaves, mismo volumen entre personajes y algo de sala
guion = json.load(open(os.path.join(SAL, "guion.json")))
voz = np.zeros((N, 2), np.float32)
hablando = np.zeros(N, np.float32)
RECORTE = "silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.08,areverse,silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.15,areverse"
for k, (t, quien, txt) in enumerate(guion, 1):
    src = os.path.join(SAL, "voces", f"{k:02d}-{quien}.mp3")
    sig = guion[k][0] if k < len(guion) else DUR
    tmp = os.path.join(SAL, "_v.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", RECORTE, "-ac", "1", "-ar", str(SR), tmp], check=True)
    v, _ = sf.read(tmp, dtype="float32")
    hueco = sig - t - 0.06
    sala = "aecho=0.85:0.6:60|110:0.22|0.14" if k == 12 else "aecho=0.9:0.7:35|65:0.07|0.04"
    fac = 1.0
    if len(v) / SR > hueco:
        fac = min(1.15, len(v) / SR / hueco)
        print(f"  {k:02d} ritmo x{fac:.2f}")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", RECORTE + (f",atempo={fac:.3f}" if fac > 1 else "") + "," + sala,
                    "-ac", "1", "-ar", str(SR), tmp], check=True)
    v, _ = sf.read(tmp, dtype="float32"); os.remove(tmp)
    fi, fo = int(0.02 * SR), int(0.12 * SR)
    v[:fi] *= np.linspace(0, 1, fi); v[-fo:] *= np.linspace(1, 0, fo)
    habla = v[np.abs(v) > 0.02]
    v = v * (0.16 / (np.sqrt(np.mean(habla ** 2)) + 1e-9) if len(habla) else 1.0)
    v = np.tanh(v * 1.1) / 1.1
    s = int(t * SR); e = min(N, s + len(v))
    voz[s:e] += v[:e - s, None]
    hablando[max(0, s - int(0.2 * SR)):min(N, e + int(0.3 * SR))] = 1

# --- la música baja cuando hablan (curva suave)
k_ = int(0.3 * SR)
ker = np.hanning(2 * k_ + 1); ker /= ker.sum()
env = np.convolve(hablando, ker, mode="same")
gan = 1.0 - 0.65 * np.clip(env, 0, 1)                                       # ≈ -9 dB mientras hablan
mus *= gan[:, None]

# --- aviso del móvil (campanita doble suave)
t_ = np.arange(int(0.5 * SR)) / SR
ding = (np.sin(2 * np.pi * 1318 * t_) * np.exp(-t_ * 9) + 0.6 * np.sin(2 * np.pi * 1760 * t_) * np.exp(-t_ * 7)) * 0.22
s = int(AVISO * SR); voz[s:s + len(ding)] += ding[:, None]
s2 = s + int(0.16 * SR); voz[s2:s2 + len(ding)] += 0.7 * ding[:, None]

sf.write(os.path.join(SAL, "_mus.wav"), mus, SR)
sf.write(os.path.join(SAL, "_voz.wav"), voz, SR)
base = os.path.splitext(os.path.basename(VIDEO))[0]
salida = os.path.join(SAL, f"{base}-con-voces.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", VIDEO, "-i", os.path.join(SAL, "_mus.wav"), "-i", os.path.join(SAL, "_voz.wav"),
                "-filter_complex", "[2:a]highpass=f=75,acompressor=threshold=0.2:ratio=2:attack=15:release=250,volume=1.6[v];"
                "[1:a][v]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", salida], check=True)
solo = os.path.join(SAL, f"{base}-solo-voces.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", VIDEO, "-i", os.path.join(SAL, "_voz.wav"),
                "-filter_complex", "[1:a]highpass=f=75,acompressor=threshold=0.2:ratio=2:attack=15:release=250,loudnorm=I=-16:TP=-1.5[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", solo], check=True)
for f_ in ("_mus.wav", "_voz.wav"):
    os.remove(os.path.join(SAL, f_))
print("OK →", salida); print("OK →", solo)
