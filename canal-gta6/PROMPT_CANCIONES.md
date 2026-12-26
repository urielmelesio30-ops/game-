# Prompt para vídeos de canciones (historias con almas holograma)

Cópialo en una sesión nueva y cambia lo que está entre corchetes.

```
Haz un vídeo vertical (1080x1920, 24 fps) para mi canal pixel.explixa (Instagram y TikTok):
una historia animada en 3D sobre el significado de una canción, con personajes holograma.

CANCIÓN
- Canción: [nombre] de [artista]. Te paso el audio (wav o mp3); no la descargues tú.
- Analiza el audio (BPM, compases, el drop o el coro) y elige el fragmento más fuerte de 35 a 40 s,
  empezando justo en el golpe para que el gancho caiga en el primer fotograma.
- Busca en internet de qué trata la canción y cuéntamelo antes de escribir la historia.
- No pongas la letra en pantalla. Los textos y las voces son frases propias que resumen la historia.

ESTILO
- 3D en Blender (Cycles, render a 12 fps y fundido a 24), ambiente nocturno y melancólico.
- Personajes holograma originales, low-poly con facetas: translúcidos, bordes que brillan,
  líneas de escaneo que suben y un leve parpadeo de señal.
- Color por género: chicos azul cian, chicas morado o lila.
- Cada uno lleva un "corazón de luz" en el pecho que late al ritmo de la canción (él: una lagrimita azul; ella: un cristal).
- Detalles creativos: huellas de luz al caminar, recuerdos con luz cálida, partículas cuando alguien se desvanece.
- Fondos atractivos, nunca negros: cielo con degradado morado y azul, luna con halo, nubes iluminadas,
  ciudad con ventanas encendidas, neones, una noria y una torre con reloj, lluvia y suelo mojado con reflejos.
- Postproducción: bloom, grano, viñeta, lluvia en 2D, gradación fría (y cálida en los recuerdos).

HISTORIA
- Una escena por cada 1 o 2 compases, con cortes en los golpes de la canción.
- Estructura: gancho → recuerdos → momento de quiebre → clímax en el coro → cierre melancólico.
- 4 o 5 frases cortas en primera persona, dichas por el personaje.

VOCES Y SUBTÍTULOS
- Voces con ElevenLabs (ya está conectado en el entorno): voz latina joven y tranquila, eleven_multilingual_v2.
- Subtítulos en letra pixel (fuentes/Jersey10-Regular.ttf), blancos con contorno negro, nítidos
  (dibujados pequeños y ampliados sin suavizar), apareciendo palabra por palabra.
  Van en la zona media, nunca en la parte de abajo, que tapan los botones de TikTok.

FINAL
- Los últimos ~6 s: fondo desenfocado y oscuro, la carátula del disco pixelada (sácala del archivo de audio),
  "Título - Artistas" y "ÁLBUM - AÑO" en letra pixel, y una reflexión propia de 1 o 2 líneas sobre la canción.

ENTREGA
- Primero mándame la historia y una hoja de prueba con una imagen por escena; espera mi OK antes del render completo.
- Dos versiones:
  1) con la canción (el fragmento debajo de las voces, bajando la música cuando hablan);
  2) solo voces y lluvia, para subirla y poner la canción oficial en la app.
- Dime en qué segundo de la canción empieza el fragmento, la portada (portada.png) y el texto
  para publicar en IG y TikTok, con hashtags.
- Base de código: canal-gta6/motor/lagrimita.py (reutilízalo y adapta escenarios, personajes y planos).
- Haz commit y push al terminar.
```

## Notas para la sesión que lo use
- En un entorno nuevo hay que instalar: `pip install bpy==5.3.1 soundfile scipy librosa` (Blender como módulo de Python).
- Las voces se piden a `https://api.elevenlabs.io/v1/text-to-speech/<voice_id>` con la cabecera `xi-api-key` (el proxy del entorno pone la clave real). Voz usada en «Lagrimita»: `K3TeN3ZVK8WnOeJ0NYqZ`.
- Los MP4, el audio de la canción y la carátula no se suben al repositorio.
