"""Confere efeitos/dual.c no computador contra dois delay6.c em paralelo, mede os tempos dos ecos, o nivel e os limites.
uso: python tools/sim/mede_dual.py <pasta>"""
import os, sys, numpy as np
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [os.path.join(R, 'patch')]
import patch_vfx_gain as g; sys.path.insert(0, os.path.join(g.SPEC, 'tools')); import vfxhost
H = [vfxhost.Host(vfxhost.build([os.path.join(R, 'efeitos', f)], os.path.join(sys.argv[1], f[:2]))) for f in ('dual.c', 'delay6.c')]
FS = 44100; ok = []
def ck(n, c, *z): ok.append(bool(c)); print('ok   ' if c else 'FALHA', n, *z)
PAD = [0, 500, 0, 1, 375, 0, 35, 30, 60, 30, 30, 30]; TIPOS = ['Digital', 'Tape', 'Analog', 'Reverse', 'Ducking']
ck('padroes', [p.def_ for p in H[0].params()] == PAD)
um = lambda k, v: {0: k[6 + 3 * v], 1: k[1 + 3 * v], 2: k[7 + 3 * v], 3: k[3 * v], 4: k[11], 5: k[8], 6: 0, 7: 1}
def roda(x, k, muda=None, liga=lambda b: True, ref=True):
    i, a_, b_ = H[0].instance(rate=FS), H[1].instance(rate=FS), H[1].instance(rate=FS); a, c = [], []
    for b in range(len(x) // 32):
        q = list(k)
        for j, v in (muda(b) if muda else {}).items(): q[j] = v
        z = x[32 * b:32 * b + 32].astype(np.float32).ravel(); on = liga(b); i.set(dict(enumerate(q))); a.append(np.array(i.process(z.tolist(), enabled=on)))
        if ref:
            a_.set(um(q, 0)); b_.set(um(q, 1)); c.append(np.array(a_.process(z.tolist(), enabled=on)) + np.array(b_.process(z.tolist(), enabled=on)) - z)
    assert i.guards_intact(); a = np.concatenate(a).reshape(-1, 2); return (a, np.concatenate(c).reshape(-1, 2)) if ref else a
t = np.arange(FS * 2) / FS
gt = sum(np.exp(-4 * np.maximum(t - a, 0)) * (t >= a) * sum(np.sin(2 * np.pi * f * n * (t - a)) / n ** 1.5 for n in range(1, 7)) for a, f in ((0, 110), (.3, 165), (.6, 220), (.9, 277))); gt *= .25 / abs(gt).max()
x = np.stack([gt, .8 * np.roll(gt, 90)], 1); cedo = tarde = 0
for A in range(5):
    for B in range(5):
        a, c = roda(x, [A, 150 + 41 * B, 0, B, 520 - 60 * A, 0, 60, 50, 70, 45, 65, 40]); d = abs(a - c).max(1); cedo = max(cedo, d[:55000].max()); tarde = max(tarde, d.max())
ck('25 pares de tipos = dois T1meL1ne em paralelo', cedo < 1e-6 and tarde < 1e-3, 'maior diferenca %.2g antes de a linha dar a volta, %.2g depois' % (cedo, tarde))
a, c = roda(x, PAD, lambda b: {0: b // 200 % 5, 1: 40 + b % 1100, 3: b // 150 % 5, 4: 1200 - b % 1100, 6: b % 101, 10: b % 90}, lambda b: b // 300 % 2 == 0); ck('girando botoes, ligando e desligando', abs(a - c).max() < 2e-3, '%.2g' % abs(a - c).max())
a = roda(x, [0, 500, 0, 1, 375, 0, 0, 30, 60, 0, 30, 30], ref=False); ck('Mix A e B em 0 = entrada', (a == x[:len(a)].astype(np.float32)).all())
# clique: cada delay no seu tempo e so nele
imp = np.zeros((FS * 5 // 2, 2)); imp[100] = .5
def ecos(k):
    y = abs(roda(imp, k, ref=False)[:, 0]); y[:200] = 0; w = np.array([y[j:j + 220].max() for j in range(0, len(y) - 220, 220)]); pk = [j for j in range(1, len(w) - 1) if w[j] > w[j - 1] and w[j] >= w[j + 1] and w[j] > .02 * w.max()]
    return [round((220 * j + int(y[220 * j:220 * j + 220].argmax()) - 100) / FS * 1000) for j in pk]
e = ecos([0, 500, 0, 1, 375, 0, 50, 0, 100, 50, 0, 0]); ck('Digital 500 ms + Tape 375 ms: ecos em', len(e) == 2 and abs(e[0] - 375) < 3 and abs(e[1] - 500) < 3, e)
e = ecos([0, 500, 0, 1, 375, 0, 50, 0, 100, 0, 0, 0]); ck('so o A: eco em', len(e) == 1 and abs(e[0] - 500) < 3, e)
e = ecos([0, 500, 0, 1, 375, 0, 0, 0, 100, 50, 50, 0]); ck('so o B, com repeticoes: ecos em', all(abs(v - 375 * (n + 1)) < 4 * (n + 1) for n, v in enumerate(e)) and len(e) >= 3, e)
e = ecos([0, 1200, 0, 0, 40, 0, 50, 0, 100, 50, 0, 0]); ck('limites 40 e 1200 ms: ecos em', len(e) == 2 and abs(e[0] - 40) < 3 and abs(e[1] - 1200) < 3, e)
rms = lambda v: np.sqrt(np.mean(v ** 2)); a = roda(x, PAD, ref=False); ck('nivel com os padroes (dB)', abs(20 * np.log10(rms(a) / rms(x))) < 3, round(20 * np.log10(rms(a) / rms(x)), 2))
for A in range(5):
    p = abs(roda(np.tile(x, (4, 1)) * 3.9, [A, 120, 0, (A + 1) % 5, 90, 0, 100, 100, 100, 100, 100, 100], ref=False)).max(); ck('tudo no maximo, A %s e B %s: limitado' % (TIPOS[A], TIPOS[(A + 1) % 5]), np.isfinite(p) and p < 12, 'pico %.1f' % p)
print('RESULTADO:', 'tudo conferiu' if all(ok) else 'HOUVE FALHA', len(ok))
