import os, sys, json, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lines as L
m, p, cam = L.S.load_E0(os.path.join(L.ROOT, 'models', 'M11_rhino_nurbs')); sh = m.shape(p)
res = {}
for view in ('front', 'v34'):
    t = time.time()
    R = L.render(sh, m.SETTINGS, view, cam); D = L.drawn(view, R['V']); M = L.metric(R, D)
    res[view] = dict(tot=M['tot'], seg=M['seg'])
    print(f"{view}: render+metric {time.time()-t:.0f} s | drawn->model {M['tot']['drawn_to_model']:.2f} mm, model->drawn {M['tot']['model_to_drawn']:.2f} mm, contained (<=0.3 mm) {M['tot']['contained']:.0f} %")
    print('   per segment drawn->model:', ' '.join('—' if s['drawn_to_model'] is None else f"{s['drawn_to_model']:.2f}" for s in M['seg']))
    print('   per segment contained %:  ', ' '.join('—' if s['contained'] is None else f"{s['contained']:.0f}" for s in M['seg']))
    L.overlay(R, D, os.path.join(HERE, f'M11_{view}_lines_full.png'), f'M11 {view}')
    if view == 'front':
        col, row = L.PL._front_px()[1:]
        for name, (x0, x1, z0, z1) in {'foot_z0-45': (-60, 60, 0, 45), 'waist_z75-115_right': (20, 115, 75, 115), 'neck_z145-190': (-55, 55, 145, 190)}.items():
            cx0, cx1 = sorted([float(col(x0)), float(col(x1))]); r0, r1 = sorted([float(row(z1)), float(row(z0))])
            L.overlay(R, D, os.path.join(HERE, f'M11_front_{name}.png'), f'M11 front {name}', crop=(cx0, r0, cx1, r1))
json.dump(res, open(os.path.join(HERE, 'M11_line_metric.json'), 'w'), indent=1)
