"""Gera um WAV por modo do efeitos/delay6.c e confere o tempo das repeticoes. uso: python -I tools/amostras_delay.py <pasta_saida>"""
import math, os, struct, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, '..', '_vfx_spec', 'vfx-guitar-plugin-spec', 'tools'))
import vfxhost
R = 44100
out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
h = vfxhost.Host(vfxhost.build([os.path.join(ROOT, 'efeitos', 'delay6.c')], os.path.join(out, 'pc')))
names = ['Digital', 'Tape', 'Analog', 'Reverse', 'Ducking', 'Dual']

def guitar(n):      # duas notas dedilhadas (A2 e E3) com harmonicos e queda exponencial
    x = [0.0] * (2 * n)
    for t0, f in ((0.10, 110.0), (1.60, 164.8)):
        for i in range(int(t0 * R), min(n, int((t0 + 1.2) * R))):
            t = (i - t0 * R) / R
            v = sum(math.sin(2 * math.pi * f * k * t) / k for k in (1, 2, 3, 4)) * 0.18 * math.exp(-3.0 * t)
            x[2 * i] += v; x[2 * i + 1] += v
    return x

def render(tipo, tempo=380, fb=45, mix=60, secs=6.0, entrada=None):
    inst = h.instance(rate=R, knobs={0: mix, 1: tempo, 2: fb, 3: tipo, 4: 30, 5: 60, 6: 0, 7: 1})
    n = int(secs * R); x = entrada or guitar(n); y = []
    for b in range(0, n, 32):
        y += inst.process(x[2 * b:2 * b + 64], enabled=True)
    return x, y

for t, nome in enumerate(names):
    x, y = render(t)
    peak = max(abs(v) for v in y)
    with wave.open(os.path.join(out, '%d-%s.wav' % (t + 1, nome.lower())), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(R)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, v / max(1, peak) * 0.9)) * 32767)) for v in y))
    print('%-8s pico %.3f' % (nome, peak))

# repeticoes de um impulso: onde aparecem
imp = [0.0] * (2 * R * 3); imp[2 * 1000] = imp[2 * 1000 + 1] = 0.5
for t in (0, 1, 2, 4, 5, 3):
    _, y = render(t, tempo=300, fb=50, mix=100, secs=3.0, entrada=list(imp))
    for c in (0, 1):
        ch = [abs(v) for v in y[c::2]]
        thr = 0.02
        eco = [i for i in range(1100, len(ch)) if ch[i] > thr and ch[i] >= max(ch[max(0, i - 300):i + 300])]
        picos = []
        for i in eco:
            if not picos or i - picos[-1] > 300: picos.append(i)
        print(names[t], 'canal', 'LR'[c], 'primeiras repeticoes (ms apos o impulso):', [round((p - 1000) * 1000 / R) for p in picos[:4]])
# estabilidade com realimentacao maxima
for t in range(6):
    _, y = render(t, tempo=200, fb=100, mix=100, secs=8.0)
    print(names[t], 'fb 100: pico', round(max(abs(v) for v in y), 3), 'finito', all(abs(v) < 1e6 for v in y))
