"""Groove (dark narrow valley) and crest (bright ridge) lines in reference/2.webp: Hessian eigenvalues at scale SIG,
non-maximum suppression across the line, inside the eroded silhouette."""
import os, numpy as np, cv2
from skimage.feature import hessian_matrix, hessian_matrix_eigvals
from skimage.morphology import skeletonize
HERE = os.path.dirname(os.path.abspath(__file__))
im = cv2.imread(os.path.join(HERE, '..', '..', '..', 'reference', '2.webp'), cv2.IMREAD_UNCHANGED)
mask = cv2.erode((im[..., 3] > 128).astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)
g = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2GRAY).astype(float) / 255


def lines(sig, dark=True, q=80):
    Hm = hessian_matrix(g, sigma=sig, order='rc', use_gaussian_derivatives=False)
    l1, l2 = hessian_matrix_eigvals(Hm)                       # l1 >= l2
    resp = (l1 if dark else -l2) * sig ** 2
    resp[~mask] = 0; resp[resp < 0] = 0
    thr = np.percentile(resp[mask], q)
    return skeletonize(resp > thr), resp


if __name__ == '__main__':
    for sig in (1.5, 2.5):
        gr, rg = lines(sig, True); cr, rc = lines(sig, False)
        np.save(os.path.join(HERE, f'groove_s{sig}.npy'), gr); np.save(os.path.join(HERE, f'crest_s{sig}.npy'), cr)
        vis = cv2.cvtColor((g * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR); vis[gr] = (0, 0, 255); vis[cr] = (255, 120, 0)
        cv2.imwrite(os.path.join(HERE, f'grooves_s{sig}.png'), vis)
        print(sig, 'groove px', gr.sum(), 'crest px', cr.sum())
    c = cv2.imread(os.path.join(HERE, 'grooves_s1.5.png'))
    cv2.imwrite(os.path.join(HERE, 'grooves_crop.png'), c[400:700, 500:900])
    cv2.imwrite(os.path.join(HERE, 'photo_crop.png'), im[400:700, 500:900, :3])
