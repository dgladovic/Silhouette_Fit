"""Block shift search against ICP aliasing (layout half a line spacing out). Blocks of 4 ribs x 20 mm with many missed
front points: try shifting the layout field there by -0.25 / +0.25 / +0.5 rib; keep a shift if front F1@0.5 improves
(3/4 must not drop by more than 0.5). Input/output: icp_field json (2 x 10 knots, with groove-width field)."""
import os, sys, json, time, warnings, numpy as np, cv2
warnings.filterwarnings('ignore')
os.environ.setdefault('ICP_DU', '2'); os.environ.setdefault('ICP_DZ', '10'); os.environ.setdefault('ICP_ROUND', '0.3,4.0')
os.environ.setdefault('ICP_GFIELD', '1')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import icp_field as I, rounded as RD
from scan_rounded import views

SRC, DST = sys.argv[1], sys.argv[2]
r = json.load(open(os.path.join(HERE, SRC))); F0 = np.array(r['F']); GW = np.array(r['GW']); g, d34 = r['g'], r['d34']


def bump(F, u0, z0, d):
    F = F.copy(); iu = (np.arange(u0, u0 + 4, I.DU) / I.DU).astype(int) % len(I.UK)
    iz = [j for j, z in enumerate(I.ZK) if z0 <= z <= z0 + 20]
    F[np.ix_(iu, iz)] += d; return F


def score(F):
    Rr, m = I.run_view('front', F, g, 0.0, GW)
    return fit_f1(Rr) if I.HOLD else m['f1']


def fit_f1(Rr, part='fit'):
    """F1@0.5 on the fitted (or held-out) blocks only: drawn points and model line pixels split by block."""
    V, D, th = views()['front']; K = RD.K; mmpx = V['mm_per_px']
    dt_m = cv2.distanceTransform(1 - Rr['lines_img'].astype(np.uint8), cv2.DIST_L2, 3) * mmpx
    dt_d = cv2.distanceTransform(1 - D['dark'].astype(np.uint8), cv2.DIST_L2, 3) * mmpx
    simg = Rr['sbuf'][::K, ::K]
    dp = D['points']; r_ = dp[:, 1].astype(int); c_ = dp[:, 0].astype(int)
    sd = simg[r_, c_].astype(float); zd = V['z_of_row'](r_)
    yy, xx = np.nonzero(Rr['inner_img']); sm = simg[yy, xx].astype(float); zm = V['z_of_row'](yy)
    want = (lambda h: h) if part == 'held' else (lambda h: ~h)
    a = np.isfinite(sd) & want(I.held(np.nan_to_num(sd), zd)); b = np.isfinite(sm) & want(I.held(np.nan_to_num(sm), zm)) & (zm > 0.5) & (zm < 189.5)
    rec = np.mean(dt_m[r_[a], c_[a]] <= 0.5) * 100; pre = np.mean(dt_d[yy[b], xx[b]] <= 0.5) * 100
    return 2 * rec * pre / (rec + pre)


def job(args):
    F, u0, z0 = args
    return u0, z0, [(d, score(bump(F, u0, z0, d))) for d in (-0.25, 0.25, 0.5)]


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); F = F0.copy()
    for rnd in range(2):
        Rf, mf = I.run_view('front', F, g, 0.0, GW); base = fit_f1(Rf) if I.HOLD else mf['f1']
        V, D, th = views()['front']; K = RD.K; dp = D['points']
        rr = np.clip((dp[:, 1] * K).astype(int), 0, Rf['sbuf'].shape[0] - 1); cc = np.clip((dp[:, 0] * K).astype(int), 0, Rf['sbuf'].shape[1] - 1)
        s = Rf['sbuf'][rr, cc].astype(float); z = V['z_of_row'](dp[:, 1].astype(int))
        dt = cv2.distanceTransform(1 - Rf['lines_img'].astype(np.uint8), cv2.DIST_L2, 3) * V['mm_per_px']
        miss = dt[dp[:, 1].astype(int), dp[:, 0].astype(int)] > 0.5; ok = np.isfinite(s)
        blocks = []
        for u0 in range(0, I.R, 4):
            for z0 in range(0, 180, 10):                       # blocks overlap in z (step 10, height 20)
                m = ok & (s >= u0) & (s < u0 + 4) & (z >= z0) & (z < z0 + 20)
                if I.HOLD: m &= ~I.held(np.nan_to_num(s), z)
                if m.sum() > 150 and miss[m].mean() > 0.35: blocks.append((u0, z0, miss[m].mean()))
        print(f"round {rnd}: front F1 {base:.1f}; {len(blocks)} blocks with > 35 % missed", flush=True)
        with ProcessPoolExecutor(4) as ex:
            res = list(ex.map(job, [(F, u0, z0) for u0, z0, _ in blocks]))
        gains = sorted([(sc - base, u0, z0, d) for u0, z0, tr in res for d, sc in tr if sc - base > 0.05], reverse=True)
        used = []
        for gain, u0, z0, d in gains:                          # apply non-overlapping best shifts, check each
            if any(abs(u0 - a) < 4 and abs(z0 - b) < 20 for a, b in used): continue
            Fn = bump(F, u0, z0, d); sc = score(Fn)
            if sc > base:
                F, base = Fn, sc; used.append((u0, z0)); print(f"   block u {u0}-{u0 + 4} z {z0}-{z0 + 20}: shift {d:+.2f} -> front F1 {sc:.1f}", flush=True)
    m3 = I.run_view('v34', F, g, d34, GW)[1]['f1']
    if I.HOLD:
        Rf = I.run_view('front', F, g, 0.0, GW)[0]
        print(f"F1 on fitted blocks {fit_f1(Rf, 'fit'):.1f}, on HELD-OUT blocks {fit_f1(Rf, 'held'):.1f}")
    print(f"after block search: front F1 {base:.1f}, 3/4 F1 {m3:.1f}  ({time.time() - t0:.0f} s)")
    out = dict(r); out['F'] = F.tolist(); json.dump(out, open(os.path.join(HERE, DST), 'w'), indent=1)
