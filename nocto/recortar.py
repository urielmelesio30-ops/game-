from PIL import Image, ImageFilter
import numpy as np, os
from scipy import ndimage as nd
U='/root/.claude/uploads/f12941d7-e2e9-587e-98f3-dafbf737581f/'
jobs={'principal':('76d62f89-image.jpg',['nocto_frente']),
 'expresiones':('c24d80bc-image.jpg',['curioso','feliz','sorprendido','asustado','pensativo','misterioso','riendo','confundido']),
 'pico':('dbe1843d-image.jpg',['pico_0_cerrado','pico_1_poco','pico_2_medio','pico_3_abierto']),
 'poses':('6dc3f902-image.jpg',['senalando','linterna_arriba','pensando','asustado_alas','explicando','volando'])}
for folder,(fn,names) in jobs.items():
    os.makedirs('personaje/'+folder,exist_ok=True)
    im=np.array(Image.open(U+fn).convert('RGB')).astype(int)
    white=(im.min(2)>222)
    lab,_=nd.label(white)
    border=set(np.unique(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]]))-{0}
    bg=np.isin(lab,list(border))
    fg=~bg
    fg=nd.binary_opening(fg,iterations=2)
    fg=nd.binary_fill_holes(fg)
    if folder=='expresiones': fg[1195:,:2338]=False
    cl,n=nd.label(fg)
    objs=nd.find_objects(cl)
    areas=nd.sum(fg,cl,range(1,n+1))
    big=[i for i in range(n) if areas[i]>fg.size*0.008]
    boxes=[list(objs[i]) for i in big]
    # merge small comps that sit inside/next to a big comp bbox (sweat drops etc.), skip text below
    keep={i:[i] for i in big}
    for i in range(n):
        if i in big or areas[i]<30: continue
        sy,sx=objs[i]
        for b in big:
            by,bx=objs[b]
            if sy.start>=by.start-40 and sy.stop<=by.stop+5 and sx.start>=bx.start-60 and sx.stop<=bx.stop+60:
                keep[b].append(i); break
    order=sorted(big,key=lambda b:(round(objs[b][0].start/350),objs[b][1].start))
    print(folder,len(order),'objetos para',len(names))
    alpha_full=nd.gaussian_filter(nd.binary_erosion(fg,iterations=1).astype(float),0.7)
    for name,b in zip(names,order):
        m=np.isin(cl,[x+1 for x in keep[b]])
        ys,xs=np.where(m); y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1
        pad=10
        y0,x0=max(0,y0-pad),max(0,x0-pad); y1,x1=min(im.shape[0],y1+pad),min(im.shape[1],x1+pad)
        a=(alpha_full*nd.binary_dilation(m,iterations=3))[y0:y1,x0:x1]
        rgba=np.dstack([im[y0:y1,x0:x1],(a*255)]).astype(np.uint8)
        Image.fromarray(rgba,'RGBA').save(f'personaje/{folder}/{name}.png')

# pico sheet: owls touch each other, split by fixed columns
im=np.array(Image.open(U+'dbe1843d-image.jpg').convert('RGB')).astype(int)
white=(im.min(2)>222); lab,_=nd.label(white)
border=set(np.unique(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]]))-{0}
fg=nd.binary_fill_holes(nd.binary_opening(~np.isin(lab,list(border)),iterations=2))
alpha_full=nd.gaussian_filter(nd.binary_erosion(fg,iterations=1).astype(float),0.7)
cuts=[0,683,1294,1906,im.shape[1]]
for k,name in enumerate(jobs['pico'][1]):
    m=fg.copy(); m[:,:cuts[k]]=0; m[:,cuts[k+1]:]=0
    l2,_=nd.label(m); m=l2==np.argmax(np.bincount(l2.ravel())[1:])+1
    ys,xs=np.where(m); y0,y1,x0,x1=ys.min()-10,ys.max()+10,xs.min(),xs.max()
    a=(alpha_full*m)[y0:y1,x0:x1]
    Image.fromarray(np.dstack([im[y0:y1,x0:x1],a*255]).astype(np.uint8),'RGBA').save(f'personaje/pico/{name}.png')
