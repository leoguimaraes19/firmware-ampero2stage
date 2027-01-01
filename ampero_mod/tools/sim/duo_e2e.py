"""Bloco 2 em 1 no simulador contra T1meL1ne -> B1gSky no computador, com contagem de ciclos (nucleo 1).
uso: python -I duo_e2e.py <image.bin> <pasta> <1|2> [sync]      ou      ... ciclos <cat> <idx> <n_botoes>   (so mede outro efeito)"""
import json, os, struct, sys
img, work, nuc = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), int(sys.argv[3]); extra = sys.argv[4:]
os.makedirs(work, exist_ok=True); N = 192
ciclos = extra[:1] == ['ciclos']; sync = extra[:1] == ['sync']
if ciclos:
    cat, idx, nb = map(int, extra[1:4]); N = 24
    P = [[50.0] * nb] * N
else:
    cat, idx = 10, 8
    #      Mix   Time                   Fb    tipo              tone  mod   tipo rev               rmix  decay tone  sync             trail
    P = [[80.0, 10.0 if sync else 40.0, 60.0, float(b // 32), 70.0, 40.0, float((b // 16) % 6), 60.0, 55.0, 65.0, 1.0 if sync else 0.0, 1.0] for b in range(N)]
arq = os.path.join(work, 'painel.json'); json.dump(P, open(arq, 'w'))
os.environ.update(CAT=str(cat), IDX=str(idx), PAINEL=arq, RAW='1')
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import vfx_e2e as V
RAIZ = os.path.dirname(os.path.dirname(H))
V.C = V.C.replace('#include <stdlib.h>', '#include <stdlib.h>\n#include <cycle_count.h>', 1)
V.C = V.C.replace('real(inst,desc);', '{ cycle_t c0,c1; START_CYCLE_COUNT(c0); real(inst,desc); STOP_CYCLE_COUNT(c1,c0); printf("ciclos %%d %%.0f\\n",calls,(double)c1); }', 1).replace(
    '#include <cycle_count.h>', '#define DO_CYCLE_COUNTS\n#include <cycle_count.h>')
V.EFEITO = os.path.join(RAIZ, 'efeitos', 'delay6.c')
import io, contextlib, re
buf = io.StringIO()
try:
    with contextlib.redirect_stdout(buf): V.main(img, work, nuc)
except Exception as x: buf.write('\n(ref ignorada) %r' % x)
txt = buf.getvalue(); cy = [int(x) for x in re.findall(r'ciclos \d+ (\d+)', txt)]
print([l for l in txt.splitlines() if 'malloc' in l or 'free' in l or 'instancia' in l or 'Error' in l or 'ignorada' in l][:12])
if cy: print('CICLOS cat %d idx %d: media %d, maximo %d em %d blocos' % (cat, idx, sum(cy) // len(cy), max(cy), len(cy)))
if ciclos: raise SystemExit
sys.path.insert(0, os.path.join(V.SPEC, 'tools')); import vfxhost
os.chdir(work); d = vfxhost.Host(vfxhost.build([V.EFEITO], 'hd')).instance(rate=44100)
r = vfxhost.Host(vfxhost.build([os.path.join(RAIZ, 'efeitos', 'B1gSky.c')], 'hr')).instance(rate=44100)
cap = open('cap.bin', 'rb').read(); v = struct.unpack('<%df' % (len(cap) // 4), cap); assert len(v) == 128 * N, len(v)
ex = tot = 0; pior = 0.0; efeito = 0.0
for b in range(N):
    k = P[b]; on = b < N - 2; ent = v[128*b:128*b+64]; sai = v[128*b+64:128*b+128]
    d.set({0: k[0], 1: 125.0 if sync else k[1], 2: k[2], 3: k[3], 4: k[5], 5: k[4], 6: k[10], 7: k[11]})
    r.set({0: k[7], 1: 20.0, 2: k[8], 3: k[6], 4: k[9], 5: k[5], 6: k[11]})
    y = r.process(list(d.process(list(ent), enabled=on)), enabled=on)
    for a, e, s0 in zip(y, sai, ent):
        tot += 1; ex += a == e; pior = max(pior, abs(a - e)); efeito = max(efeito, abs(e - s0))
print('NUCLEO %d%s: amostras %d, identicas %d, maior diferenca %.3g (o efeito muda o som em ate %.3g)' % (nuc, ' sync' if sync else '', tot, ex, pior, efeito))
