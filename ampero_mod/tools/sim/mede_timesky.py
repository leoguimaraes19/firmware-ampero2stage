"""Confere efeitos/timesky.c no computador contra delay6.c -> B1gSky.c em serie (os dois blocos que ele junta), e mede nivel e cliques.
uso: python tools/sim/mede_timesky.py <pasta>"""
import os, sys, numpy as np
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [os.path.join(R, 'patch')]
import patch_vfx_gain as g; sys.path.insert(0, os.path.join(g.SPEC, 'tools')); import vfxhost
H = [vfxhost.Host(vfxhost.build([os.path.join(R, 'efeitos', f)], os.path.join(sys.argv[1], f[:2]))) for f in ('timesky.c', 'delay6.c', 'B1gSky.c')]
FS = 44100; ok = []
def ck(n, c, *z): ok.append(bool(c)); print('ok   ' if c else 'FALHA', n, *z)
PAD = [35, 380, 35, 0, 60, 30, 2, 25, 50, 60, 0, 1]
par = lambda k: ({0: k[0], 1: k[1], 2: k[2], 3: k[3], 4: k[5], 5: k[4], 6: k[10], 7: k[11]}, {0: k[7], 1: 20, 2: k[8], 3: k[6], 4: k[9], 5: k[5], 6: k[11]})
def roda(x, k, muda=None, liga=lambda b: True, serie=True):
    i, d, r = (h.instance(rate=FS) for h in H); a, c = [], []
    for b in range(len(x) // 32):
        q = list(k)
        for j, v in (muda(b) if muda else {}).items(): q[j] = v
        z = x[32 * b:32 * b + 32].astype(np.float32).ravel().tolist(); on = liga(b); i.set(dict(enumerate(q)))
        a.append(np.array(i.process(list(z), enabled=on)))
        if serie:
            kd, kr = par(q); d.set(kd); r.set(kr); c.append(np.array(r.process(list(d.process(list(z), enabled=on)), enabled=on)))
    assert i.guards_intact(); a = np.concatenate(a).reshape(-1, 2); return (a, np.concatenate(c).reshape(-1, 2)) if serie else a
t = np.arange(FS * 2) / FS
gt = sum(np.exp(-4 * np.maximum(t - a, 0)) * (t >= a) * sum(np.sin(2 * np.pi * f * n * (t - a)) / n ** 1.5 for n in range(1, 7)) for a, f in ((0, 110), (.3, 165), (.6, 220), (.9, 277))); gt *= .25 / abs(gt).max()
x = np.stack([gt, .8 * np.roll(gt, 90)], 1)
pior = 0; iguais = 0
for dt in range(6):
    for rt in range(6):
        a, c = roda(x, [60, 90 + 37 * rt, 50, dt, 70, 40, rt, 50, 60, 65, 0, 1]); pior = max(pior, abs(a - c).max()); iguais += (a == c).all()
ck('36 combinacoes de tipos iguais aos dois efeitos em serie', pior < 1e-6, 'identicas %d, maior diferenca %.2g' % (iguais, pior))
for tr in (0, 1):
    a, c = roda(x, PAD[:11] + [tr], lambda b: {1: 40 + b % 1100, 3: b // 200 % 6, 6: b // 150 % 6, 8: b % 101}, lambda b: b // 300 % 2 == 0); ck('girando botoes, ligando e desligando, Trail %d' % tr, abs(a - c).max() < 1e-6, abs(a - c).max())
a, _ = roda(x, [0, 380, 35, 0, 60, 30, 2, 0, 50, 60, 0, 1]); ck('Dly Mix 0 e Rev Mix 0 = entrada', abs(a - x[:len(a)]).max() < 1e-6)
a = roda(x, PAD, serie=False); rms = lambda v: np.sqrt(np.mean(v ** 2)); ck('nivel com os padroes (dB)', abs(20 * np.log10(rms(a) / rms(x))) < 3, round(20 * np.log10(rms(a) / rms(x)), 2), 'pico', round(abs(a).max() / abs(x).max(), 2))
for dt in range(6):
    p = max(abs(roda(x * 3.9, [100, 120, 100, dt, 100, 100, rt, 100, 100, 100, 0, 1], serie=False)).max() for rt in (2, 4, 5)); ck('tudo no maximo, tipo de delay %d: limitado' % dt, np.isfinite(p) and p < 12, 'pico %.1f' % p)
print('RESULTADO:', 'tudo conferiu' if all(ok) else 'HOUVE FALHA', len(ok))
