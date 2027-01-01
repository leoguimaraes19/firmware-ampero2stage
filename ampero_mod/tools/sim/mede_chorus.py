"""Mede o chorus (efeitos/chorus.c) no computador: nivel, picos, afinacao, frequencia da modulacao, cliques, largura, desligar.
uso: python tools/sim/mede_chorus.py <pasta>"""
import os, sys, numpy as np
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [os.path.join(R, 'patch')]
import patch_vfx_gain as g; sys.path.insert(0, os.path.join(g.SPEC, 'tools')); import vfxhost
h = vfxhost.Host(vfxhost.build([os.path.join(R, 'efeitos', 'chorus.c')], sys.argv[1])); FS = 44100; ok = []
T = ['Chorus', 'Ensemble', 'Vibrato', 'Flanger']
def roda(x, k, muda=None, liga=lambda b: True):
    if x.ndim == 1: x = np.stack([x, x], 1)
    i = h.instance(rate=FS, knobs=k); y = []
    for b in range(len(x) // 32):
        if muda: i.set(muda(b))
        y.append(np.array(i.process(x[32 * b:32 * b + 32].astype(np.float32).ravel().tolist(), enabled=liga(b))).reshape(-1, 2))
    assert i.guards_intact(); return np.concatenate(y)
def ck(n, c, *z): ok.append(bool(c)); print('ok   ' if c else 'FALHA', n, *z)
db = lambda a: 20 * np.log10(max(a, 1e-12)); rms = lambda a: np.sqrt(np.mean(a ** 2))
t = np.arange(FS * 3) / FS; rng = np.random.default_rng(1)
# guitarra de mentira: notas dedilhadas com harmonicos
gt = sum(np.exp(-3 * ((t - a) % 9)) * (t >= a) * sum(np.sin(2 * np.pi * f * n * (t - a)) / n ** 1.5 for n in range(1, 9)) for a, f in ((0, 110), (.5, 165), (1, 220), (1.5, 277), (2, 330))); gt *= .25 / abs(gt).max()
tom = .25 * np.sin(2 * np.pi * 1000 * t)
def freq(y):                                # desvio de afinacao em cents, por fase analitica
    n = len(y); F = np.fft.fft(y * 1.0); F[n // 2:] = 0; w = np.fft.fftfreq(n, 1 / FS); F[(w < 700) | (w > 1300)] = 0
    f = np.diff(np.unwrap(np.angle(np.fft.ifft(F)))) * FS / 2 / np.pi; return 1200 * np.log2(f[FS // 2:-FS // 2] / 1000)
for ty in range(4):
    y = roda(gt, {3: ty}); s = slice(FS // 10, None); d = db(rms(y[s])) - db(rms(gt[s]))
    ck('%-8s nivel com os padroes (dB)' % T[ty], abs(d) < 2, round(d, 2), 'pico', round(abs(y).max() / .25, 2), 'correlacao E/D', round(float(np.corrcoef(y[s, 0], y[s, 1])[0, 1]), 2))
    y = roda(gt * 3.9, {0: 100, 1: 3, 2: 100, 3: ty, 4: 100, 5: 100}); ck('%-8s extremo limitado' % T[ty], np.isfinite(y).all() and abs(y).max() < 4, round(abs(y).max(), 2))
for ty in (0, 2, 3):
    for r in (.8, 5, 10):
        c = freq(roda(tom, {0: 100, 1: r, 2: 100, 3: ty, 4: 100, 5: 0})[:, 0]); m = abs(np.fft.rfft((c - c.mean()) * np.hanning(len(c)), 1 << 21)); f = np.fft.rfftfreq(1 << 21, 1 / FS)[m.argmax()]
        ck('%-8s Rate %-4s' % (T[ty], r), abs(f - r) < .15 and abs(c).max() < 75, 'medido %.2f Hz, desvio %.0f cents' % (f, abs(c).max()))
y = roda(gt, {0: 0}); ck('Mix 0 = entrada', abs(y - gt[:len(y), None]).max() < 1e-6)
y = roda(gt, {}, liga=lambda b: False); ck('desligado = entrada exata', (y == np.float32(gt[:len(y), None])).all())
y = roda(gt, {7: 0}); ck('Width 0 = mono', (y[:, 0] == y[:, 1]).all())
# cliques: energia acima de 6 kHz num tom de 200 Hz, mexendo nos botoes, comparada com parado
lo = .25 * np.sin(2 * np.pi * 200 * t[:FS * 2])
def alto(y):
    n = 256; z = np.lib.stride_tricks.sliding_window_view(y[2048:-2048, 0], n)[::64] * np.blackman(n); return db(abs(np.fft.rfft(z))[:, 35:].max() / (n * .42 / 2 * .25))
cs = {'parado': None, 'Depth': lambda b: {2: (b * 7) % 101}, 'Rate': lambda b: {1: .1 + b % 99 * .1}, 'Mix': lambda b: {0: (b * 11) % 101}, 'Width': lambda b: {7: (b * 13) % 101}, 'Type': lambda b: {3: b // 60 % 4}, 'Feedback': lambda b: {5: b * 9 % 101}}
for n, m in cs.items(): a = alto(roda(lo, {}, m)); ck('sem clique: ' + n, a < -55, '%.0f dB' % a)
a = alto(roda(lo, {}, None, lambda b: b // 150 % 2 == 0)); ck('sem clique: liga/desliga', a < -55, '%.0f dB' % a)
# 32 em 32 e 64 em 64 dao o mesmo
i = h.instance(rate=FS); z = np.stack([gt, gt], 1)[:FS // 64 * 64].astype(np.float32); y = np.concatenate([np.array(i.process(z[b:b + 64].ravel().tolist())).reshape(-1, 2) for b in range(0, len(z), 64)])
ck('igual com blocos de 64', abs(y - roda(gt[:len(z)], {})).max() < 1e-6)
print('RESULTADO:', 'tudo conferiu' if all(ok) else 'HOUVE FALHA', len(ok))
