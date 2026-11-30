from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np, random
U='/root/.claude/uploads/f12941d7-e2e9-587e-98f3-dafbf737581f/'
src=Image.open(U+'98d67d60-image.jpg').convert('RGB')
strip=src.crop((0,352,2576,1086))
W,H=2560,1440
h=500; w=round(strip.width*h/strip.height)
s=strip.resize((w,h),Image.LANCZOS)
a=np.array(strip).astype(float)
# per-row median colour from a clean right-edge column region
rowcol=np.median(a[:,2470:2576],axis=1)
# background: rows of strip mapped into the centre band, extended up/down
bg=np.zeros((H,W,3))
y0=(H-h)//2
rc=np.array(Image.fromarray(rowcol[:,None,:].astype(np.uint8)).resize((1,h),Image.BILINEAR))[:,0,:].astype(float)
top=rc[0]; bot=rc[-1]
for y in range(H):
    if y<y0:
        t=y/y0; c=top*(0.55+0.45*t)
    elif y>=y0+h:
        t=(y-y0-h)/(H-y0-h); c=bot*(1-0.35*t)
    else: c=rc[y-y0]
    bg[y]=c
img=Image.fromarray(bg.astype(np.uint8))
d=ImageDraw.Draw(img)
random.seed(4)
tree=tuple(int(v) for v in rc[int(h*0.93)])
skyband=int(h*0.35)
for _ in range(500):
    x=random.randrange(W); y=random.randrange(0,y0+skyband)
    r=random.choice([1,1,2,2,3]); d.ellipse((x-r,y-r,x+r,y+r),fill=(235,235,255))
# procedural pines along the forest line, both sides
base=y0+int(h*0.80)
for x in range(-40,W+40,30):
    th=random.randint(110,200); tw=random.randint(55,80)
    d.polygon([(x,base-th),(x-tw//2,base),(x+tw//2,base)],fill=tree)
d.rectangle((0,base,W,H),fill=tree)
# paste strip with feathered left/right edges
x0=(W-w)//2
m=np.ones((h,w)); f=120
ramp=np.linspace(0,1,f)
m[:,:f]*=ramp; m[:,-f:]*=ramp[::-1]
m[:12,:]*=np.linspace(0,1,12)[:,None]; m[-12:,:]*=np.linspace(1,0,12)[:,None]
img.paste(s,(x0,y0),Image.fromarray((m*255).astype(np.uint8)))
# title in lavender band, in the gap between owl and pyramids
d=ImageDraw.Draw(img)
cx=x0+int(w*0.525); by=y0+int(h*0.35); bh=int(h*0.29)
navy=(38,40,84); orange=(214,108,40)
f1=ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Black.otf',112)
f2=ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf',44)
t1,t2='NOCTO','E X P L I C A'
b1=d.textbbox((0,0),t1,font=f1); b2=d.textbbox((0,0),t2,font=f2)
h1=b1[3]-b1[1]; h2=b2[3]-b2[1]; gap=14; tot=h1+gap+h2
ty=by+(bh-tot)//2
d.text((cx-(b1[2]-b1[0])//2-b1[0],ty-b1[1]),t1,font=f1,fill=navy)
d.text((cx-(b2[2]-b2[0])//2-b2[0],ty+h1+gap-b2[1]),t2,font=f2,fill=orange)
img.save('canal/portada_2560x1440.png')
# preview with safe zones
p=img.copy(); pd=ImageDraw.Draw(p)
pd.rectangle(((W-1546)//2,(H-423)//2,(W+1546)//2,(H+423)//2),outline=(255,0,0),width=4)
pd.rectangle((0,(H-423)//2,W,(H+423)//2),outline=(0,255,0),width=4)
p.resize((1280,720)).save('/tmp/claude-0/-home-user-game-/f12941d7-e2e9-587e-98f3-dafbf737581f/scratchpad/banner_prev.png')
print(w,x0,y0)
