"""O que um firmware SEM carregador faz com um .clo que leva um efeito dentro: a fabrica original do DSP cria e roda o modulo Sound Clone.
Sequencia: nosso .clo, Sound Clone comum, nosso .clo de novo, posicao vazia. Um nucleo por vez.
Nao cobre: tela, importador do editor, SPI.
uso: python -I tools/sim/clo_fabrica_sim.py <image.bin sem carregador> <arquivo.clo> <pasta> <nucleo 1 ou 2>"""
import math, os, random, struct, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slot_e2e as e
from slot_e2e import v, slot, clo
image, arq, work = map(os.path.abspath, sys.argv[1:4]); n = int(sys.argv[4]) - 1
os.makedirs(work, exist_ok=True); k, c = e.N[n], slot.NUCLEOS[n]; B = 24
a = open(arq, 'rb').read(); assert clo.confere(a), '.clo invalido'
rnd = random.Random(1); com = b''.join(struct.pack('<f', rnd.uniform(-.05, .05)) for _ in range(2210))
com = com[:120] + struct.pack('<4I', 0, 256, 1024, 512) + com[136:]
main = r'''int main(void){ unsigned i; int b,t; FILE *f; static const int seq[3]={0,1,0};
  lg=fopen(LOG,"w"); cap=fopen(CAP,"wb");
  for(i=0;i<sizeof seg/sizeof seg[0];i++){ f=fopen(seg[i].path,"rb"); if(!f){P("open fail\n");return 1;} fread((void*)seg[i].addr,1,seg[i].size,f); fclose(f); }
  patch(MALLOC,(void*)my_malloc); patch(FREE,(void*)my_free); memset((void*)MB,0,12*0x14);
  for(i=0;i<9;i++) if(((uint16_t*)GANCHO)[i]!=antes[i]){ P("gancho nao confere\n"); return 1; }
  fabrica(0); na=nf=0;
  for(t=0;t<3;t++){ arq(0,seq[t]); fabrica(1); P("passo %%d instancia %%lx\n",t,(unsigned long)M(0)[0]); for(b=0;b<BLOCOS;b++) bloco(0,b,kn[0]); }
  fabrica(0); P("alocados %%d devolvidos %%d\nfim\n",na,nf); fclose(cap); return 0; }
'''
mem = v.memoria(image, *k['ldr'])
segs = []
for t, d in [(t - 0x800000 if 0x28a00000 <= t < 0x29000000 else t, d) for t, d in mem] + [(0x87000000, a + com)]:
    p = os.path.join(work, '%08X.bin' % t); open(p, 'wb').write(d); segs.append('{0x%08Xu,%du,"%s"}' % (t, len(d), p.replace('\\', '/')))
q = lambda x: os.path.join(work, x).replace('\\', '/')
ins = lambda op, x: struct.pack('<3H', op, x >> 16, x & 0xffff)
orig = b''.join(ins(op, x) for op, x in zip((0x0f1c, 0x0f1d, 0x0f2c), c['fab']))
decl = ''.join('#define %s %s\n' % x for x in [('BLOCOS', B), ('NUCLEO', n + 1), ('FAB', hex(k['fab'])), ('MB', hex(k['M'])), ('EB', hex(k['E'])), ('TAB', hex(k['tab']) + 'u'),
    ('MALLOC', hex(k['malloc'])), ('FREE', hex(k['free'])), ('GANCHO', hex(c['gancho']) + 'u'), ('LOG', '"%s"' % q('sim.txt')), ('CAP', '"%s"' % q('cap.bin'))])
decl += 'static const uint16_t antes[9]={%s};\nstatic const float kn[1][8]={{50,50,50,50,50}};\n' % ','.join('0x%04x' % x for x in struct.unpack('<9H', orig))
decl += 'static const struct { uint32_t addr, size; const char *path; } seg[] = {' + ',\n'.join(segs) + '};'
open(q('t.c'), 'w').write((e.C[:e.C.index('int main(void)')] + main) % dict(decl=decl))
dxe = e.compila('t.c', work)
for f in ('sim.txt', 'cap.bin'):
    if os.path.exists(q(f)): os.remove(q(f))
e.roda(dxe, work, '45000')
log = open(q('sim.txt')).read(); print(log)
if 'fim' not in log: raise SystemExit('FALHOU: o simulador nao chegou ao fim')
d = open(q('cap.bin'), 'rb').read(); bl = [struct.unpack_from('<64f', d, 256 * i) for i in range(len(d) // 256)]
ent = lambda b: [0.001 * (i + 1) + 0.002 * b for i in range(64)]
falhas = 0
for t, nome in enumerate(('nosso .clo', 'Sound Clone comum', 'nosso .clo de novo')):
    s = bl[B * t:B * t + B]; fin = all(math.isfinite(x) for y in s for x in y); pico = max(abs(x) for y in s for x in y)
    dif = max(abs(x - y) for b in range(B) for x, y in zip(s[b], ent(b)))
    print('%-20s finito %s, pico %.4f (entrada %.4f), diferenca da entrada %.2g' % (nome, fin, pico, max(ent(B - 1)), dif)); falhas += not fin or (t != 1 and pico > 1.01 * max(ent(B - 1)))
igual = bl[:B] == bl[2 * B:3 * B]; dev = [l.split() for l in log.splitlines() if 'devolvidos' in l][0]
print('mesma saida nas duas vezes:', igual, '| memoria:', dev[1], dev[3])
print('NUCLEO %d: %s' % (n + 1, 'tudo conferiu' if igual and not falhas and dev[1] == dev[3] else 'HOUVE FALHA'))
