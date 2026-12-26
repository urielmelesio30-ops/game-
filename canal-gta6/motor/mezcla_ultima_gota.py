# -*- coding: utf-8 -*-
"""Audio de «La última gota» (vídeo del usuario, imagen intacta): la canción en un tramo continuo elegido para que
el coro entre con la lágrima, voces de ElevenLabs en el segundo de cada subtítulo, la música baja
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
AVISO = 55.15


def leer(path, inicio, dur):
    tmp = os.path.join(SAL, "_tmp.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{inicio:.3f}", "-t", f"{dur:.3f}", "-i", path, "-vn", "-ac", "2", "-ar", str(SR), tmp], check=True)
    a, _ = sf.read(tmp, dtype="float32"); os.remove(tmp)
    return a


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)) + 1e-9)


# --- canción: un solo tramo continuo, sin cortes, colocado para que la letra «derramé una lagrimita por ti»
# (2:30.94 de la canción, segunda vez que se canta) empiece cuando sale la lágrima (36.4 s del vídeo) y
# «lagrimita» suene mientras cae. La tercera vez que se canta cae en la disolución final y la tarjeta queda en el outro.
INICIO_CANCION = 150.94 - 36.4
mus = leer(CANCION, INICIO_CANCION, DUR + 0.2)[:N]
if len(mus) < N:
    mus = np.pad(mus, ((0, N - len(mus)), (0, 0)))
fi = int(0.35 * SR); mus[:fi] *= np.linspace(0, 1, fi)[:, None]
f = int(3.0 * SR); mus[-f:] *= np.linspace(1, 0, f)[:, None] ** 2          # cierre suave
# gota de agua suave justo en la lágrima
from scipy.signal import fftconvolve
rng = np.random.default_rng(7)
L = int(2.0 * SR)
ir = (rng.standard_normal(L) * np.exp(-np.arange(L) / (0.45 * SR))).astype(np.float32); ir /= np.sqrt(np.sum(ir ** 2))
tg = np.arange(int(0.6 * SR)) / SR
fq = 1800 * np.exp(-tg * 14) + 650
gota = (np.sin(2 * np.pi * np.cumsum(fq) / SR) * np.exp(-tg * 11) * 0.22).astype(np.float32)
gota = fftconvolve(gota, ir * 0.45)[:len(gota) + L // 2] + np.pad(gota, (0, L // 2))
s_ = int(38.0 * SR); e_ = min(N, s_ + len(gota)); mus[s_:e_] += gota[:e_ - s_, None]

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
