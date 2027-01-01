"""Mede efeitos/julianna.c no computador e compara a qualidade com o tipo Vibrato de chorus.c.
uso: python tools/sim/mede_julianna.py <pasta>"""
import os, sys, numpy as np
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [os.path.join(R, 'patch')]
import patch_vfx_gain as g; sys.path.insert(0, os.path.join(g.SPEC, 'tools')); import vfxhost
H, C = (vfxhost.Host(vfxhost.build([os.path.join(R, 'efeitos', f)], os.path.join(sys.argv[1], f[:2]))) for f in ('julianna.c', 'chorus.c')); FS = 44100; ok = []
DCV, RATE, DEPTH, WAVE, LAG, SYNC, TONE, WIDTH, WARM, DRIFT, RATE2, FAST = range(12); W = ['Sine', 'Triangle', 'Random', 'Tape']
def roda(x, k={}, muda=None, liga=lambda b: True, h=H, n=32):
    if x.ndim == 1: x = np.stack([x, x], 1)
    i = h.instance(rate=FS, knobs=k); y = []
    for b in range(len(x) // n):
        if muda: i.set(muda(b))
        y.append(np.array(i.process(x[n * b:n * b + n].astype(np.float32).ravel().tolist(), enabled=liga(b))).reshape(-1, 2))
    assert i.guards_intact(); return np.concatenate(y)
def ck(n, c, *z): ok.append(bool(c)); print('ok   ' if c else 'FALHA', n, *z, flush=True)
db = lambda a: 20 * np.log10(max(a, 1e-12)); rms = lambda a: np.sqrt(np.mean(a ** 2))
t = np.arange(FS * 3) / FS
gt = sum(np.exp(-3 * np.maximum(t - a, 0)) * (t >= a) * sum(np.sin(2 * np.pi * f * n * (t - a)) / n ** 1.5 for n in range(1, 9)) for a, f in ((0, 110), (.5, 165), (1, 220), (1.5, 277), (2, 330))); gt *= .25 / abs(gt).max()
sen = lambda f, a=.25, s=3: a * np.sin(2 * np.pi * f * np.arange(int(FS * s)) / FS)
def cents(y, f0=1000):
    n = len(y); F = np.fft.fft(y); w = np.fft.fftfreq(n, 1 / FS); F[(w < f0 * .7) | (w > f0 * 1.3)] = 0
    f = np.diff(np.unwrap(np.angle(np.fft.ifft(F)))) * FS / 2 / np.pi; return 1200 * np.log2(f[FS // 2:-FS // 2] / f0)
LIMPO = {DCV: 100, WARM: 0, DRIFT: 0, TONE: 100, WIDTH: 0}
# transparencia
y = roda(gt, {DCV: 0}); ck('D-C-V 0 = entrada exata', abs(y - gt[:len(y), None]).max() < 1e-6)
y = roda(gt, {}, liga=lambda b: False); ck('desligado = entrada exata', (y == np.float32(gt[:len(y), None])).all())
# pureza: um tom com vibrato e so FM; fora da faixa do vibrato nao pode sobrar nada
def sujeira(f, k, h, a=.25):
    y = roda(sen(f, a), k, h=h)[FS // 2:, 0]; w = np.blackman(len(y)); m = abs(np.fft.rfft(y * w)) ** 2; fr = np.fft.rfftfreq(len(y), 1 / FS); return 10 * np.log10(m[(abs(fr - f) > f * .06 + 150)].sum() / m.sum())
def perda(f, k, h): return db(rms(roda(sen(f), k, h=h)[FS // 2:, 0]) / rms(sen(f)))
for f, teto in ((1000, -90), (5000, -90), (10000, -90)):
    a = sujeira(f, {**LIMPO, RATE: 5, DEPTH: 70}, H); b = sujeira(f, {0: 100, 1: 5, 2: 70, 3: 2, 4: 100, 5: 0, 7: 0}, C); ck('sujeira com vibrato, tom de %d Hz' % f, a < teto, '%.0f dB (Chorus atual: %.0f dB)' % (a, b))
for f in (100, 1000, 5000, 10000): print('     resposta em %5d Hz: Tone 100 %.2f dB | padrao %.2f dB | Chorus atual %.2f dB' % (f, perda(f, {**LIMPO, DEPTH: 30}, H), perda(f, {}, H), perda(f, {0: 100, 1: 5, 2: 30, 3: 2, 4: 100, 5: 0, 7: 0}, C)))
# afinacao e velocidade
for r in (.5, 2, 5, 10):
    c = cents(roda(sen(1000, s=5), {**LIMPO, RATE: r, DEPTH: 100, LAG: 60})[:, 0]); m = abs(np.fft.rfft((c - c.mean()) * np.hanning(len(c)), 1 << 21)); f = np.fft.rfftfreq(1 << 21, 1 / FS)[m.argmax()]; ck('Rate %s' % r, abs(f - r) < .1 and abs(c).max() < 110 and abs(c.mean()) < 2, 'medido %.2f Hz, ate %.0f cents, media %.1f' % (f, abs(c).max(), c.mean()))
print('     padroes: ate %.0f cents' % abs(cents(roda(sen(1000), {WARM: 0})[:, 0])).max())
for w in range(4): c = cents(roda(sen(1000, s=5), {**LIMPO, WAVE: w, DEPTH: 60})[:, 0]); ck('onda %-8s' % W[w], 10 < abs(c).max() < 60, 'ate %.0f cents' % abs(c).max())
a, b = ([rms(cents(roda(sen(1000, s=5), {**LIMPO, DRIFT: d})[:, 0])[i:i + FS // 2]) for i in range(0, FS * 4 - FS // 2, FS // 2)] for d in (0, 100)); a = roda(sen(1000), {**LIMPO, DRIFT: 0}); b = roda(sen(1000), {**LIMPO, DRIFT: 100}); ck('Drift muda o balanco', rms(a - b) > .02)
c = cents(roda(sen(1000, s=5), {**LIMPO, RATE: 1, RATE2: 8}, lambda b: {FAST: b > 2500})[:, 0]); ck('Fast acelera em rampa, sem salto', abs(np.diff(c)).max() < .5, 'maior passo %.3f cents por amostra' % abs(np.diff(c)).max())
# Warm: cor sem perder nivel
for a in (.02, .25, 1):
    y = roda(sen(200, a), {DEPTH: 0, WARM: 100, DRIFT: 0, TONE: 100})[FS:, 0]; m = abs(np.fft.rfft(y * np.blackman(len(y)))); k = lambda n: m[int(200 * n * len(y) / FS) - 8:int(200 * n * len(y) / FS) + 9].max(); th = 100 * np.sqrt(sum(k(n) ** 2 for n in range(2, 9))) / k(1); d = db(rms(y) / rms(sen(200, a))); ck('Warm 100, nivel %.2f' % a, th < 12 and abs(d) < 3, 'distorcao %.2f%%, nivel %.2f dB' % (th, d))
# nivel e limites
for w in range(4):
    for v in (50, 100): y = roda(gt, {DCV: v, WAVE: w, RATE: 1}); d = db(rms(y[4410:])) - db(rms(gt[4410:])); ck('nivel %-8s D-C-V %3d' % (W[w], v), abs(d) < 3.1, '%.2f dB' % d)
y = roda(gt * 3.9, {i: 100 if i not in (RATE, WAVE, RATE2) else 3 for i in range(12)}); ck('tudo no maximo: limitado', np.isfinite(y).all() and abs(y).max() < 6, round(abs(y).max(), 2))
c_ = lambda y: float(np.corrcoef(y[4410:, 0], y[4410:, 1])[0, 1]); y0, y1 = roda(gt, {WIDTH: 0}), roda(gt, {WIDTH: 100}); ck('Width 0 mono, 100 aberto', (y0[:, 0] == y0[:, 1]).all() and c_(y1) < .95, 'correlacao %.2f' % c_(y1))
# cliques: energia acima de 6 kHz num tom de 200 Hz
lo = sen(200, s=2)
def alto(y): n = 256; z = np.lib.stride_tricks.sliding_window_view(y[2048:-2048, 0], n)[::64] * np.blackman(n); return db(abs(np.fft.rfft(z))[:, 35:].max() / (n * .42 / 2 * .25))
for n, m in {'parado': None, 'D-C-V': lambda b: {0: b * 11 % 101}, 'Rate': lambda b: {1: .1 + b % 99 * .1}, 'Depth': lambda b: {2: b * 7 % 101}, 'Wave': lambda b: {3: b // 60 % 4}, 'Lag': lambda b: {4: b // 40 * 37 % 101}, 'Tone': lambda b: {6: b * 7 % 101}, 'Width': lambda b: {7: b * 13 % 101}, 'Warm': lambda b: {8: b * 9 % 101}, 'Fast': lambda b: {11: b // 200 % 2}}.items(): a = alto(roda(lo, {WARM: 0}, m)); ck('sem clique: ' + n, a < -55, '%.0f dB' % a)
a = alto(roda(lo, {WARM: 0}, None, lambda b: b // 150 % 2 == 0)); ck('sem clique: liga/desliga', a < -50, '%.0f dB' % a)
z = gt[:FS // 64 * 64]; ck('igual com blocos de 64', abs(roda(z, n=64) - roda(z)).max() < 1e-6)
print('RESULTADO:', 'tudo conferiu' if all(ok) else 'HOUVE FALHA', len(ok))
