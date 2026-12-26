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
i0, i1 = int((UNION - TIEMPO) * SR), int(UNION * SR)
mus[:i1] = a[:i1]
x = np.linspace(0, np.pi / 2, i1 - i0)[:, None]
mus[i0:i1] = a[i0:i1] * np.cos(x) + b[:i1 - i0] * np.sin(x)
resto = min(N - i1, len(b) - (i1 - i0))
mus[i1:i1 + resto] = b[i1 - i0:i1 - i0 + resto]
f = int(2.2 * SR); mus[-f:] *= np.linspace(1, 0, f)[:, None] ** 2          # cierre suave

# --- voces
guion = json.load(open(os.path.join(SAL, "guion.json")))
voz = np.zeros((N, 2), np.float32)
hablando = np.zeros(N, np.float32)
for k, (t, quien, txt) in enumerate(guion, 1):
    src = os.path.join(SAL, "voces", f"{k:02d}-{quien}.mp3")
    sig = guion[k][0] if k < len(guion) else DUR
    tmp = os.path.join(SAL, "_v.wav")
    filtro = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", filtro, "-ac", "1", "-ar", str(SR), tmp], check=True)
    v, _ = sf.read(tmp, dtype="float32")
    hueco = sig - t - 0.08
    if len(v) / SR > hueco:                                                  # acelera solo lo justo si no cabe
        fac = min(1.25, len(v) / SR / hueco)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", filtro + f",atempo={fac:.3f}", "-ac", "1", "-ar", str(SR), tmp], check=True)
        v, _ = sf.read(tmp, dtype="float32")
        print(f"  {k:02d} acelerada x{fac:.2f}")
    os.remove(tmp)
    v = v / (np.abs(v).max() + 1e-9) * 0.7
    s = int(t * SR); e = min(N, s + len(v))
    voz[s:e] += v[:e - s, None]
    hablando[max(0, s - int(0.12 * SR)):min(N, e + int(0.25 * SR))] = 1

# --- la música baja cuando hablan (curva suave)
k_ = int(0.18 * SR)
ker = np.hanning(2 * k_ + 1); ker /= ker.sum()
env = np.convolve(hablando, ker, mode="same")
gan = 1.0 - 0.72 * np.clip(env, 0, 1)                                       # ≈ -11 dB mientras hablan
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
                "-filter_complex", "[2:a]highpass=f=80,acompressor=threshold=0.12:ratio=3:attack=5:release=120,volume=1.5[v];"
                "[1:a][v]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", salida], check=True)
solo = os.path.join(SAL, f"{base}-solo-voces.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", VIDEO, "-i", os.path.join(SAL, "_voz.wav"),
                "-filter_complex", "[1:a]highpass=f=80,acompressor=threshold=0.12:ratio=3:attack=5:release=120,loudnorm=I=-16:TP=-1.5[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", solo], check=True)
for f_ in ("_mus.wav", "_voz.wav"):
    os.remove(os.path.join(SAL, f_))
print("OK →", salida); print("OK →", solo)
