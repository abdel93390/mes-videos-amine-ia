# Zones de la video nb10 (CH16 couleurs) : masques image par image (types 'M', 'V', 'L' de effacer_marque v2),
# calcules par faire_zones.py et ranges dans exemple_zones_video31_nonberry_cozykind.npz (meme dossier).
import numpy as np, os
_d = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'exemple_zones_video31_nonberry_cozykind.npz'))
Z = {}
for _k in _d.files:
    if _k.startswith('E'):
        _f = int(_k[1:]); _x0, _y0 = _d['O%d' % _f]
        _t = {0: 'M', 1: 'V', 2: 'L'}[int(_d['T%d' % _f])]
        Z[_f] = [(_t, (int(_x0), int(_y0), _d['E%d' % _f], _d['K%d' % _f]))]
