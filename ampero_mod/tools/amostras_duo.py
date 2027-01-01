"""WAVs do bloco 2 em 1: T1meL1ne -> B1gSky no computador (no simulador do pedal, o som e identico). uso: python -I tools/amostras_duo.py <pasta>"""
import math, os, struct, sys, wave
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, '..', '_vfx_spec', 'vfx-guitar-plugin-spec', 'tools')); import vfxhost
R = 44100; out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True); T = 9.0
hd, hr = (vfxhost.Host(vfxhost.build([os.path.join(RAIZ, 'efeitos', f)], os.path.join(out, 'pc', f[:2]))) for f in ('delay6.c', 'B1gSky.c'))
def frase():                                    # arpejo dedilhado de 3 s, depois silencio para ouvir a cauda
    n = int(T * R); x = [0.0] * n
    for k, f in enumerate((110.0, 164.8, 220.0, 277.2, 329.6, 277.2)):
        a = int((0.1 + 0.45 * k) * R)
        for i in range(a, min(n, a + int(1.3 * R))):
            t = (i - a) / R; x[i] += sum(math.sin(2 * math.pi * f * h * t) * math.exp(-2.2 * h * t) / h for h in range(1, 7)) * 0.16 * min(1, t * 400)
    return [v for s in x for v in (s, s)]
x = frase()
def grava(nome, y):
    p = max(map(abs, y)); assert p < 10 and p == p
    with wave.open(os.path.join(out, nome + '.wav'), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(R)
        w.writeframes(struct.pack('<%dh' % len(y), *(int(v / max(1, p) * 0.9 * 32767) for v in y)))
    print('%-28s pico %.2f' % (nome, p))
grava('0-sem-efeito', x)
for nome, dt, ms, fb, dm, rt, rm, dec in (('1-digital-room', 0, 337, 35, 40, 0, 35, 60), ('2-tape-hall', 1, 450, 45, 45, 2, 35, 50),
        ('3-analog-spring', 2, 300, 50, 45, 1, 35, 50), ('4-reverse-cloud', 3, 600, 30, 55, 4, 40, 40), ('5-dual-shimmer', 5, 450, 45, 45, 5, 40, 45)):
    d = hd.instance(rate=R, knobs={0: dm, 1: ms, 2: fb, 3: dt, 4: 30, 5: 60, 6: 0, 7: 1}); r = hr.instance(rate=R, knobs={0: rm, 1: 20, 2: dec, 3: rt, 4: 60, 5: 30, 6: 1})
    y = []
    for b in range(0, len(x) - 63, 64): y += r.process(list(d.process(x[b:b+64], enabled=True)), enabled=True)
    grava(nome, y)
