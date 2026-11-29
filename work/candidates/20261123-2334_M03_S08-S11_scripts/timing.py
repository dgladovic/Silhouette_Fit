import time, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ext, study, score as SC
import numpy as np
m = ext.Ext(['tw', 'c'])
t = time.time(); r = study._resid(m, m.P0); print(len(r), time.time() - t)
t = time.time(); ex, bu = study.evaluate_both(m, m.P0); print('eval', time.time() - t, bu['tot'])
