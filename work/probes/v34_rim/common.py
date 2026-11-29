"""Shared helpers for the M11 3/4 rim probe (imports the study kernel, writes nothing outside work/)."""
import os, sys, json
import numpy as np
ROOT = r'c:\Users\Dimi\Desktop\Lamp_scripts\Silhouette_Fit'
sys.path.insert(0, os.path.join(ROOT, 'models', '_common'))
import study as S, score as SC, targets as T, geometry as G, plots as PL
MDIR = os.path.join(ROOT, 'models', 'M11_rhino_nurbs')
model, P_E0, CAM_E0 = S.load_E0(MDIR)
ST = model.SETTINGS
V = T.view34()

def evalp(p, cam=None, fit_cam=True, st=None):
    return SC.evaluate(model.shape(p), st or ST, built=True, camera=cam or CAM_E0, fit_cam=fit_cam)
