import numpy as np, sys
# usage : controle_fond_trous.py c.npy [seuil=300] [images/s=24] (30 pour MYBEET)
t, f = np.load(sys.argv[1]); seuil = int(sys.argv[2]) if len(sys.argv) > 2 else 300
I = float(sys.argv[3]) if len(sys.argv) > 3 else 24
sans = (f < 2000) & (t > seuil)
runs = []; n = 0
while n < len(t):
    if sans[n]:
        m = n
        while m + 1 < len(t) and (sans[m + 1] or (m + 2 < len(t) and sans[m + 2] and f[m + 1] < 2000)): m += 1
        if m - n + 1 >= 3: runs.append((n, m))
        n = m + 1
    else: n += 1
for a, b in runs: print('%d:%05.2f - %d:%05.2f  (%d images)  texte~%d' % (a / I // 60, a / I % 60, b / I // 60, b / I % 60, b - a + 1, int(np.median(t[a:b + 1]))))
print(len(runs), 'moments')
