"""Frase longa de corda dedilhada (Karplus-Strong) por um modo do efeitos/delay6.c.
uso: python -I tools/amostra_longa.py <pasta_saida> [tipo 0..5, padrao 3 = Reverse]"""
import array, os, random, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, '..', '_vfx_spec', 'vfx-guitar-plugin-spec', 'tools'))
import vfxhost
R, SEG = 44100, 36
NOMES = ['digital', 'tape', 'analog', 'reverse', 'ducking', 'dual']
out = os.path.abspath(sys.argv[1]); tipo = int(sys.argv[2]) if len(sys.argv) > 2 else 3
random.seed(7)
seco = [0.0] * (SEG * R)

def nota(t0, midi, dur, vol=0.22):
    n = int(R / (440.0 * 2 ** ((midi - 69) / 12.0)))
    c = [random.uniform(-1, 1) for _ in range(n)]
    for _ in range(3):                                  # palheta mais macia
        c = [0.5 * (c[i] + c[i - 1]) for i in range(n)]
    i0, total = int(t0 * R), int(dur * R)
    for i in range(total):
        k = i % n; v = c[k]
        c[k] = 0.498 * (v + c[(k + 1) % n])
        if i0 + i < len(seco):
            seco[i0 + i] += v * vol * min(1.0, (total - i) / (0.03 * R))

# notas soltas com espaco | melodia | acordes abertos | silencio para ouvir a cauda
for t, m in ((0.5, 57), (3.0, 64), (5.5, 69)):
    nota(t, m, 1.6, 0.3)
for i, m in enumerate((57, 60, 64, 67, 69, 67, 64, 60, 55, 59, 62, 67, 71, 67, 62, 59)):
    nota(8.5 + 0.5 * i, m, 0.9)
for t, acorde in ((18.0, (45, 52, 57, 60, 64)), (22.0, (41, 48, 53, 57, 60)), (26.0, (43, 50, 55, 59, 62))):
    for j, m in enumerate(acorde):
        nota(t + 0.03 * j, m, 2.6, 0.13)

def gravar(nome, y):
    pico = max(abs(v) for v in y); g = 0.85 / pico
    with wave.open(os.path.join(out, nome), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(R)
        w.writeframes(array.array('h', (int(v * g * 32767) for v in y)).tobytes())
    print(nome, 'duracao %.0f s, pico antes de normalizar %.3f' % (len(y) / 2 / R, pico))

x = [v for v in seco for _ in (0, 1)]
gravar('longo-seco.wav', x)
h = vfxhost.Host(vfxhost.build([os.path.join(ROOT, 'efeitos', 'delay6.c')], os.path.join(out, 'pc')))
for tempo in (600, 1200):
    inst = h.instance(rate=R, knobs={0: 80, 1: tempo, 2: 35, 3: tipo, 4: 30, 5: 70, 6: 0, 7: 1}); y = []
    for b in range(0, len(x), 64):
        bloco = x[b:b + 64]
        y += inst.process(bloco + [0.0] * (64 - len(bloco)), enabled=True)
    gravar('longo-%s-%dms.wav' % (NOMES[tipo], tempo), y)
