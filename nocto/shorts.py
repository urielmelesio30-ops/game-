"""Cut vertical Shorts (1080x1920) out of a rendered video using the same renderer.

usage: python3 shorts.py videos/01_luna <name> <t0> <t1> "<title line 1>|<title line 2>"
"""
import os, sys, subprocess, math
os.environ['NO_SUBS'] = '1'
vid, name, t0, t1, title = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
sys.argv = ['animar.py', vid]
import animar as A
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS = 1080, 1920, 30
FB = A.FB
words = []
for s in A.segs:
    if s['kind'] == 'part':
        words += [(w, s['start'] + a, s['start'] + b) for w, a, b in s['words']]
chunks, cur = [], []
for w in words:
    cur.append(w)
    if len(cur) >= 2 or w[0][-1] in '.,?!:;':
        chunks.append(cur); cur = []
if cur:
    chunks.append(cur)
f_t1 = A.font(FB, 92)
f_sub, f_subb = A.font(FB, 84), A.font(FB, 96)
f_small = A.font(A.FX, 40)
lines = title.split('|')


def frame(t):
    src = A.render(t).convert('RGBA')
    small = src.resize((192, 108), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3))
    bg = small.resize((int(H * 16 / 9), H), Image.BILINEAR).crop((0, 0, W, H))
    x0 = (bg.width - W) // 2
    bg = Image.blend(bg, Image.new('RGBA', bg.size, (10, 12, 35, 255)), 0.45)
    main = src.resize((W, 608), Image.BILINEAR)
    bg.paste(main, (0, 620))
    d = ImageDraw.Draw(bg)
    d.rectangle((0, 616, W, 619), fill=(240, 128, 50))
    d.rectangle((0, 1228, W, 1231), fill=(240, 128, 50))
    y = 250
    for i, l in enumerate(lines):
        col = (255, 168, 60) if i == len(lines) - 1 else (255, 255, 255)
        d.text((W / 2, y), l, font=f_t1, fill=col, stroke_width=10, stroke_fill=(20, 22, 50), anchor='mm')
        y += 120
    for ch in chunks:
        if ch[0][1] - 0.05 <= t < ch[-1][2] + 0.25:
            xs = [w[0].upper() for w in ch]
            on = [w[1] - 0.03 <= t < w[2] + 0.06 for w in ch]
            fs = [f_subb if o else f_sub for o in on]
            ws = [d.textlength(x, font=f) for x, f in zip(xs, fs)]
            gap = 26
            x = W / 2 - (sum(ws) + gap * (len(xs) - 1)) / 2
            for xx, f, o, wd in zip(xs, fs, on, ws):
                d.text((x, 1480), xx, font=f, fill=(255, 168, 60) if o else (255, 255, 255), stroke_width=11,
                       stroke_fill=(20, 22, 50), anchor='lm')
                x += wd + gap
            break
    d.text((W / 2, 1760), 'NOCTO EXPLICA', font=f_small, fill=(226, 223, 247), anchor='mm')
    if t > t1 - 2.5:
        d.text((W / 2, 1680), 'Video completo en el canal', font=A.font(FB, 54), fill=(255, 168, 60),
               stroke_width=7, stroke_fill=(20, 22, 50), anchor='mm')
    p = (t - t0) / (t1 - t0)
    d.rectangle((0, H - 14, int(W * p), H), fill=(240, 128, 50))
    return bg.convert('RGB')


out_dir = os.path.join(A.VID, 'shorts')
os.makedirs(out_dir, exist_ok=True)
tmp = os.path.join(out_dir, f'_{name}.mp4')
ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                       '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-threads', '1',
                       '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
n = int((t1 - t0) * FPS)
for k in range(n):
    ff.stdin.write(frame(t0 + k / FPS).tobytes())
ff.stdin.close(); ff.wait()
src = os.path.join(A.VID, 'video_v3.mp4')
dur = t1 - t0
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-ss', str(t0), '-t', str(dur), '-i', src, '-map', '0:v', '-map', '1:a',
                '-af', f'afade=t=in:d=0.3,afade=t=out:st={dur - 0.6}:d=0.6', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                '-shortest', '-movflags', '+faststart', os.path.join(out_dir, f'{name}.mp4')], check=True)
os.remove(tmp)
print('listo', name)
