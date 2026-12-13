"""Photo check (reference/2.webp, calibrated camera camera_2.json): model groove CENTRE lines (t = 0) rendered through the photo
camera vs photo groove lines (Hessian, grooves.py). Per 10 mm segment: recall (photo groove px within TOL of a model groove
line), precision (reverse), phase offset photo - model (ribs, circular mean of the model surface coordinate at photo groove
pixels; + = model valleys must move +), coherence R, photo grooves per rib along image rows.
Models: M14 (its own layout, sharp teeth) and M15b (icp_field_pen146.json, cubic field, smooth tooth)."""
import os, sys, json, numpy as np, cv2, warnings
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); LN = os.path.join(HERE, '..', 'lines'); sys.path.insert(0, LN)
for k, v in dict(ICP_INTERP='cubic', ICP_SIGMA='0.06', ICP_ROUND='0.3,4.0', ICP_GFIELD='1').items(): os.environ.setdefault(k, v)
import icp_field as IF, rounded as RD
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'models', '_common')); import score as SC
cam = json.load(open(os.path.join(HERE, 'camera_2.json')))['cam']
im = cv2.imread(os.path.join(HERE, '..', '..', '..', 'reference', '2.webp'), cv2.IMREAD_UNCHANGED)
gray = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2GRAY)
az, el = np.radians(cam[0]), np.radians(cam[1])
V = dict(img=gray, proj=lambda P: SC.project(P, cam), mm_per_px=1.0 / cam[2], z_of_row=None,
         depth=lambda P: (P[..., 0] * np.sin(az) + P[..., 1] * np.cos(az)) * np.cos(el) - (P[..., 2] - 95) * np.sin(el))
GR = np.load(os.path.join(HERE, 'groove_s1.5.npy')); TOL = float(os.environ.get('PH_TOL', 0.7)); K = RD.K


def render(name):
    if name == 'M14':
        pr = dict(RD.SHARP, creases=('bottom',), contours=False)
        return RD.render(IF.SH, IF.ST, 'v34', IF.cam, pr, V=V, phase=0.0)
    e = json.load(open(os.path.join(LN, 'icp_field_pen146.json')))
    pr = dict(IF.prof(e['g'], GW=np.array(e['GW'])), creases=('bottom',), contours=False)
    return RD.render(IF.SH, IF.ST, 'v34', IF.cam, pr, V=V, teeth=IF.teeth(np.array(e['F']), 0.0))


def check(Rr):
    ml = Rr['inner_img'].astype(bool); mmpx = V['mm_per_px']
    zb = Rr['zbuf'][::K, ::K]; sb = Rr['sbuf'][::K, ::K]
    vis = np.isfinite(zb)
    gr = GR & vis
    dm = cv2.distanceTransform((~ml).astype(np.uint8), cv2.DIST_L2, 3) * mmpx
    dg = cv2.distanceTransform((~GR).astype(np.uint8), cv2.DIST_L2, 3) * mmpx
    yy, xx = np.nonzero(gr); z = zb[yy, xx]; s = sb[yy, xx].astype(float)
    my, mx = np.nonzero(ml & vis); mz = zb[my, mx]
    out = []
    for j in range(19):
        a = (z >= 10 * j) & (z < 10 * j + 10); b = (mz >= 10 * j) & (mz < 10 * j + 10)
        if a.sum() < 50: out.append(None); continue
        rec = np.mean(dm[yy[a], xx[a]] <= TOL) * 100; pre = np.mean(dg[my[b], mx[b]] <= TOL) * 100 if b.any() else np.nan
        ph = np.exp(2j * np.pi * (s[a] % 1.0)).mean()
        out.append(dict(rec=rec, pre=pre, phase=np.angle(ph) / (2 * np.pi), R=abs(ph), n=int(a.sum())))
    return out


def grooves_per_rib(Rr):
    """along image rows: photo groove crossings per model rib crossed (visible, jumps excluded)."""
    zb = Rr['zbuf'][::K, ::K]; sb = Rr['sbuf'][::K, ::K].astype(float); res = {j: [] for j in range(19)}
    for r in range(0, GR.shape[0], 4):
        c = np.nonzero(np.isfinite(sb[r]))[0]
        if len(c) < 50: continue
        lo, hi = c.min() + 20, c.max() - 20
        if hi - lo < 100: continue
        mid = (lo + hi) // 2; hw = (hi - lo) // 2; lo, hi = mid - int(0.6 * hw), mid + int(0.6 * hw)
        s = sb[r, lo:hi]; ds = np.abs(np.diff(s)); ds = ds[np.isfinite(ds) & (ds < 1)]; ribs = ds.sum()
        idx = np.nonzero(GR[r, lo:hi])[0]; n = 1 + np.sum(np.diff(idx) > 3) if len(idx) else 0
        z = np.nanmedian(zb[r, lo:hi])
        if ribs > 3 and np.isfinite(z) and 0 <= z < 190: res[int(z // 10)].append(n / ribs)
    return [np.median(v) if v else np.nan for _, v in sorted(res.items())]


if __name__ == '__main__':
    summary = {}
    for name in ('M14', 'M15b'):
        Rr = render(name); out = check(Rr); gpr = grooves_per_rib(Rr); summary[name] = dict(seg=out, grooves_per_rib=gpr)
        print(f"\n{name}: seg  recall  precision  phase(photo-model, rib)  R     grooves/rib  n")
        for j, o in enumerate(out):
            if o is None: print(f"  S{j+1:02d}   --"); continue
            print(f"  S{j+1:02d}  {o['rec']:5.1f}   {o['pre']:5.1f}       {o['phase']:+.3f}             {o['R']:.2f}   {gpr[j]:.2f}   {o['n']}")
        np.save(os.path.join(HERE, f'model_lines_{name}.npy'), Rr['inner_img'].astype(bool))
        vis = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR); vis[GR] = (0, 0, 255); vis[Rr['inner_img'].astype(bool)] = (0, 170, 0)
        H = vis.shape[0]
        zb = Rr['zbuf'][::K, ::K]
        for band, (z0, z1) in (('bottom', (0, 40)), ('waist', (80, 120)), ('top', (150, 190))):
            rr = np.nonzero(np.any((zb >= z0) & (zb < z1), axis=1))[0]
            cv2.imwrite(os.path.join(HERE, f'overlay_{name}_{band}.png'), vis[rr.min():rr.max() + 1, 150:1200])
    json.dump(summary, open(os.path.join(HERE, 'photo_check.json'), 'w'), indent=1, default=float)
