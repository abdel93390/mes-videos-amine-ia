"""Habillage sonore fait maison (aucun droit à payer, aucune licence à vérifier : tout est synthétisé ici) :
musique de fond douce et entraînante + bruitages (whoosh aux grands changements de plan, pop quand le produit apparaît,
ding sur l'offre), mixés sous la voix (la musique baisse quand la voix parle).
Usage : python3 habillage_sonore.py travail/<REF> [--bpm 116] [--niveau -24] [--pop 58.3,63.0] [--ding 68.2,72.4] [--whoosh auto|t1,t2]
Lit mix.wav (voix finale) et analyse.json (coupes de plan, pour les whoosh) ; écrit mix_voix.wav (copie de la voix seule,
une seule fois) et réécrit mix.wav = voix + musique + bruitages."""
import argparse, json, os, shutil
import numpy as np, soundfile as sf

p = argparse.ArgumentParser(); p.add_argument('d'); p.add_argument('--bpm', type=float, default=116)
p.add_argument('--niveau', type=float, default=-24, help='niveau de la musique en dB sous la voix (crête)')
p.add_argument('--pop', default=''); p.add_argument('--ding', default=''); p.add_argument('--whoosh', default='auto')
p.add_argument('--fin-musique', type=float, default=0, help='secondes : la musique monte un peu à partir de là (carte de fin)')
A = p.parse_args(); d = A.d
src = os.path.join(d, 'mix_voix.wav')
if not os.path.exists(src): shutil.copy(os.path.join(d, 'mix.wav'), src)
voix, SR = sf.read(src, always_2d=True); N = len(voix); t = np.arange(N) / SR
rng = np.random.default_rng(7)


def env_adsr(n, a, r):
    e = np.ones(n); na = max(1, int(a * SR)); nr = max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr); return e


def note(f, dur, kind='pad'):
    n = int(dur * SR); tt = np.arange(n) / SR
    if kind == 'pad':  # accords doux : sinus + un peu de 2e et 3e harmonique, léger vibrato
        v = sum(a * np.sin(2 * np.pi * f * h * tt + 0.3 * np.sin(2 * np.pi * 5 * tt)) for h, a in ((1, 1), (2, 0.25), (3, 0.08)))
        return v * env_adsr(n, 0.25, 0.4)
    if kind == 'pluck':  # arpège : attaque nette, décroissance rapide
        v = np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)
        return v * np.exp(-tt * 9) * env_adsr(n, 0.004, 0.02)
    if kind == 'basse':
        return np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3) * env_adsr(n, 0.01, 0.05)


def ajoute(buf, x, start):
    a = int(start * SR)
    if a >= len(buf): return
    e = min(len(buf), a + len(x)); buf[a:e] += x[:e - a]


# ---------------------------------------------------------------- musique (Do majeur : Do - Sol - La m - Fa)
mus = np.zeros(N)
beat = 60 / A.bpm; mesure = 4 * beat
acc = [(261.63, [261.63, 329.63, 392.00]), (196.00, [246.94, 293.66, 392.00]), (220.00, [220.00, 261.63, 329.63]), (174.61, [220.00, 261.63, 349.23])]
k = 0; s = 0.0
while s < t[-1]:
    basse, ch = acc[k % 4]
    for f in ch: ajoute(mus, 0.10 * note(f, mesure + 0.3, 'pad'), s)
    for b in range(4): ajoute(mus, 0.22 * note(basse / 2, beat * 0.9, 'basse'), s + b * beat)
    arp = ch + [ch[1] * 2]
    for i in range(8): ajoute(mus, 0.07 * note(arp[i % 4] * 2, beat / 2, 'pluck'), s + i * beat / 2)
    for b in range(4):  # battement doux + charleston
        n = int(0.12 * SR); tt = np.arange(n) / SR
        ajoute(mus, 0.25 * np.sin(2 * np.pi * (110 * np.exp(-tt * 30) + 45) * tt) * np.exp(-tt * 25), s + b * beat)
        hh = rng.standard_normal(int(0.04 * SR)); hh = np.diff(hh, prepend=0) * np.exp(-np.arange(len(hh)) / SR * 90)
        ajoute(mus, 0.03 * hh, s + b * beat + beat / 2)
    s += mesure; k += 1
fi = int(1.5 * SR); mus[:fi] *= np.linspace(0, 1, fi); fo = int(1.2 * SR); mus[-fo:] *= np.linspace(1, 0, fo)

# baisse de la musique quand la voix parle (enveloppe lissée de la voix)
vm = np.abs(voix.mean(1)); w = int(0.15 * SR)
envv = np.convolve(vm, np.ones(w) / w, mode='same'); envv = envv / (envv.max() + 1e-9)
duck = 1 - 0.55 * np.clip(envv * 4, 0, 1)
duck = np.convolve(duck, np.ones(int(0.3 * SR)) / int(0.3 * SR), mode='same')
if A.fin_musique: duck = np.where(t >= A.fin_musique, np.maximum(duck, 1.0) * 1.6, duck)
mus *= duck
pv = np.abs(voix).max(); mus *= (pv * 10 ** (A.niveau / 20)) / (np.abs(mus).max() + 1e-9)

# ---------------------------------------------------------------- bruitages
fx = np.zeros(N)


def whoosh(start):
    n = int(0.45 * SR); tt = np.arange(n) / SR; x = rng.standard_normal(n)
    # bruit filtré dont la « couleur » monte puis descend (passe-bande glissant fait avec une moyenne mobile variable)
    out = np.zeros(n); y = 0.0
    for i in range(n):
        a = 0.02 + 0.35 * np.sin(np.pi * tt[i] / tt[-1]) ** 2; y = y + a * (x[i] - y); out[i] = y
    out = np.diff(out, prepend=0) * np.sin(np.pi * tt / tt[-1]) ** 2
    ajoute(fx, 0.9 * out / (np.abs(out).max() + 1e-9), start - 0.22)


def pop(start):
    n = int(0.14 * SR); tt = np.arange(n) / SR
    ajoute(fx, 0.8 * np.sin(2 * np.pi * (900 * np.exp(-tt * 28) + 250) * tt) * np.exp(-tt * 30), start)


def ding(start):
    n = int(1.1 * SR); tt = np.arange(n) / SR
    v = sum(a * np.sin(2 * np.pi * f * tt) * np.exp(-tt * dcy) for f, a, dcy in ((1318.5, 1, 4), (2637, 0.35, 6), (3951, 0.12, 9), (1975.5, 0.25, 5)))
    ajoute(fx, 0.6 * v * env_adsr(n, 0.003, 0.05), start)


an = json.load(open(os.path.join(d, 'analyse.json'))); fps = an['fps']
if A.whoosh == 'auto':  # grands changements de plan seulement, au moins 6 s d'écart
    cuts = [c / fps for c in an['plans'] if c > 0]; wt = []
    for c in cuts:
        if not wt or c - wt[-1] >= 6: wt.append(c)
else:
    wt = [float(x) for x in A.whoosh.split(',') if x]
for c in wt: whoosh(c)
for x in [float(v) for v in A.pop.split(',') if v]: pop(x)
for x in [float(v) for v in A.ding.split(',') if v]: ding(x)
fx *= (pv * 10 ** (-17 / 20)) / (np.abs(fx).max() + 1e-9)

out = voix + (mus + fx)[:, None]
pic = np.abs(out).max()
if pic > 0.98: out *= 0.98 / pic
sf.write(os.path.join(d, 'mix.wav'), out, SR)
print(f"mix.wav : voix + musique ({A.bpm:.0f} bpm, {A.niveau} dB) + {len(wt)} whoosh, pop {A.pop or '-'}, ding {A.ding or '-'}")
print('whoosh à', ', '.join(f'{c:.1f}' for c in wt))
