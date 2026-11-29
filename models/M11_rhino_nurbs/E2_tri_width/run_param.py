"""One-off E2 extension for M11 (docs/05 §5.13): the kernel's E2 sweeps fill x {arc, angle_half}; this adds the model's
own placement 'param' (kernel v4) at the same fill levels, against the same E0 baseline and camera.
Writes E2_tri_width/results_param.json + summary_param.md and a PROGRESS entry. Run after run.py."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '_common'))
import study as S, score as SC

MD = os.path.dirname(HERE)
model, p, cam = S.load_E0(MD); sh = model.shape(p); st0 = model.SETTINGS
base = SC.evaluate(sh, st0, built=True, camera=cam)
var = [(f"{pl} f={f}" + (' (own)' if pl == st0['placement'] and f == st0.get('fill', 1.0) else ''), sh,
        dict(st0, placement=pl, fill=f)) for pl in ('param', 'angle_half', 'arc') for f in (0.5, 0.7, 0.85, 1.0)]
rows = S._levels(model, sh, cam, base, var)
lines = [S._tot_line(r) for r in rows]
json.dump(S.jsonable(dict(model=model.ID, levels=rows)), open(os.path.join(HERE, 'results_param.json'), 'w'), indent=1)
open(os.path.join(HERE, 'summary_param.md'), 'w', encoding='utf-8').write(
    f"# {model.ID} — E2 incl. placement 'param' (one-off extension)\n\n" + "\n".join(f"- {l}" for l in lines) + "\n")
S.log(MD, "E2 extension: fill x {param, angle_half, arc}", lines + [f"command: python models/{os.path.basename(MD)}/E2_tri_width/run_param.py"])
print("\n".join(lines))
