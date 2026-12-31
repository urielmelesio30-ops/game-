# -*- coding: utf-8 -*-
"""Genera frases actuadas con ElevenLabs (eleven_v3, with-timestamps): MP3 + JSON de tiempos por palabra.
Ajusta a la duración máxima: hasta 4 tomas y, si aún se pasa, acelera como mucho x1.15 (escalando los tiempos).
Uso: python voces_eleven.py pedido.json CARPETA   (pedido: {"voces": {personaje: voice_id}, "frases": [[nombre, max_s, texto], ...]})"""
import json, urllib.request, base64, subprocess, os, sys

pedido = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
EST = pedido.get("estabilidad", 0.0)


def palabras(al):
    res = []; w = ""; dentro = False
    for c, a, b in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if c == "[": dentro = True
        if dentro:
            if c == "]": dentro = False
            continue
        if c.isspace():
            if w: res.append({"palabra": w, "inicio": round(ws, 3), "fin": round(we, 3)}); w = ""
            continue
        if not w: ws = a
        w += c; we = b
    if w: res.append({"palabra": w, "inicio": round(ws, 3), "fin": round(we, 3)})
    return res


def sana(p):
    # descarta tomas donde varias palabras quedan sin duración (el modelo se las comió)
    return sum(1 for w in p if w["fin"] - w["inicio"] < 0.01) <= 1


for nom, obj, txt in pedido["frases"]:
    vid = pedido["voces"][nom.split("-", 1)[1]]; best = None
    for k in range(4):
        body = json.dumps({"text": txt, "model_id": "eleven_v3", "voice_settings": {"stability": EST}}).encode()
        r = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128", data=body,
                                   headers={"xi-api-key": "dummy", "Content-Type": "application/json"})
        d = json.load(urllib.request.urlopen(r)); al = d.get("normalized_alignment") or d.get("alignment"); p = palabras(al)
        if not p or not sana(p): continue
        h = p[-1]["fin"] - p[0]["inicio"]
        if best is None or (h <= obj and (best[0] > obj or h > best[0])) or (best[0] > obj and h < best[0]): best = (h, d, al, p)
        if h <= obj: break
    h, d, al, p = best
    mp3 = os.path.join(out, nom + ".mp3"); open(mp3, "wb").write(base64.b64decode(d["audio_base64"]))
    j = {"texto": txt, "voice_id": vid, "habla_segundos": round(h, 3), "palabras": p, "alineacion_caracteres": al}
    if h > obj:
        fac = min(1.15, h / obj * 1.01)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-af", f"atempo={fac:.3f}", "-b:a", "128k", mp3 + ".tmp.mp3"], check=True)
        os.replace(mp3 + ".tmp.mp3", mp3)
        for w in j["palabras"]: w["inicio"] = round(w["inicio"] / fac, 3); w["fin"] = round(w["fin"] / fac, 3)
        for key in ("character_start_times_seconds", "character_end_times_seconds"):
            j["alineacion_caracteres"][key] = [round(x / fac, 3) for x in j["alineacion_caracteres"][key]]
        j["habla_segundos"] = round(h / fac, 3); j["acelerada"] = round(fac, 3)
    json.dump(j, open(os.path.join(out, nom + ".json"), "w"), ensure_ascii=False, indent=1)
    print(f"{nom}\t{j['habla_segundos']}s\tmáx {obj}\t{'x' + str(j['acelerada']) if 'acelerada' in j else ''}\t{'ENCIMA' if j['habla_segundos'] > obj else 'ok'}")
