"""Cut characters/objects from a white-background sheet into transparent PNGs (sorted left to right)."""
from PIL import Image
import numpy as np
from scipy import ndimage as nd


def cortar(path, min_frac=0.004, pad=10):
    im = np.array(Image.open(path).convert('RGB')).astype(int)
    white = im.min(2) > 222
    lab, _ = nd.label(white)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    fg = nd.binary_fill_holes(nd.binary_opening(~np.isin(lab, list(border)), iterations=2))
    cl, n = nd.label(fg)
    objs = nd.find_objects(cl)
    sizes = nd.sum(fg, cl, range(1, n + 1))
    big = [i for i in range(n) if sizes[i] > fg.size * min_frac]
    alpha = nd.gaussian_filter(nd.binary_erosion(fg, iterations=1).astype(float), 0.7)
    out = []
    for i in sorted(big, key=lambda i: objs[i][1].start):
        sy, sx = objs[i]
        ids = [i + 1] + [j + 1 for j in range(n) if j not in big and sizes[j] > 20 and
                         objs[j][0].start >= sy.start - 20 and objs[j][0].stop <= sy.stop + 20 and
                         objs[j][1].start >= sx.start - 20 and objs[j][1].stop <= sx.stop + 20]
        m = np.isin(cl, ids)
        m = nd.binary_dilation(m, iterations=2)
        y0, y1 = max(0, sy.start - pad), min(im.shape[0], sy.stop + pad)
        x0, x1 = max(0, sx.start - pad), min(im.shape[1], sx.stop + pad)
        a = (alpha * m)[y0:y1, x0:x1]
        out.append((Image.fromarray(np.dstack([im[y0:y1, x0:x1], a * 255]).astype(np.uint8), 'RGBA'), (x0, y0)))
    return out
