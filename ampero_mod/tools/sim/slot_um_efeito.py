"""Um efeito .clo do comeco ao fim, so no simulador: grava num slot pelo receptor USB original do pedal (Unicorn), le o slot
depois de religar e toca esses bytes no DSP simulado (CCES) com o firmware que tem o carregador, um modulo por ajuste de botoes.
O som e comparado com o mesmo codigo compilado no computador. Nao cobre cabo USB, importador do editor, SPI, cache real, tempo.
uso: python -I tools/sim/slot_um_efeito.py <image.bin> <efeito.c> <arquivo.clo> <pasta> <nucleo 1|2> <botoes;botoes;...>
     cada ajuste: cinco botoes de 0 a 100 e a duracao em blocos de 32 amostras, separados por virgula.
     TAP=500,350 no ambiente (arquivo feito com "tap"): ms por tempo na primeira e na segunda metade do teste.
     BOTOES=1 (arquivo feito com "botoes"): cada ajuste traz todos os botoes do efeito, em valores reais; com a chave Sync em 1,
     o tempo e a figura (0 = 1/1 ... 4 = 1/4 ... 10 = 1/16) e TAP da os ms por tempo.
     CICLOS=1: mostra os ciclos por bloco.
     a duracao precisa passar da linha de atraso mais curta do modo, senao a cauda ainda nao saiu."""
import os, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); os.chdir(ROOT); sys.path.insert(0, HERE)
image, fonte, arqclo, work, n = [os.path.abspath(x) for x in sys.argv[1:5]] + [int(sys.argv[5]) - 1]
kn = [[float(y) for y in x.split(',')] for x in sys.argv[6].split(';')]; RAW = os.environ.get('BOTOES') == '1'; assert 1 <= len(kn) <= 8 and all(len(x) == len(kn[0]) and (2 <= len(x) <= 13 if RAW else len(x) == 6) for x in kn); nb = [int(x.pop()) for x in kn]
os.makedirs(work, exist_ok=True); sys.argv = sys.argv[:1]
import slot_e2e as s
from slot_e2e import v, slot, clo, struct
arquivo = open(arqclo, 'rb').read(); assert clo.confere(arquivo)
usb = {'__name__': 'usb'}; exec(open(os.path.join(HERE, 'clo_usb_sim.py'), encoding='utf-8').read().split('\nok = []')[0], usb)
flash = bytearray(b'\xff' * usb['FS_SIZE']); reg = clo.registro('B1gSky' if 'B1gSky' in arqclo else 'VFX', arquivo)
assert usb['envia'](usb['boot'](flash), clo.mensagem(usb['SLOT'], reg), 1) == 1
tam, lido = usb['boot'](flash).read(5, usb['SLOT'], usb['REC']); lido = bytes(lido)
assert tam == 8864 and lido == reg; print('slot %d do pedal simulado: gravado, religado e lido, igual ao arquivo; nome %s' % (usb['SLOT'], lido[:20].rstrip(b'\0').decode()))
k, c = s.N[n], slot.NUCLEOS[n]; base, cimg, nucleos = slot.carregador(os.path.join(work, 'carregador')); trocas = nucleos[n][1]
outro = [(t, d) for t, d in v.memoria(image, *s.N[1 - n]['ldr']) if t < base + 0x1000 and t + len(d) > base]
mem = v.memoria(image, *k['ldr']) + [(max(t, base), d[max(0, base - t):]) for t, d in outro]; segs = []
for t, d in [(t - 0x800000 if 0x28a00000 <= t < 0x29000000 else t, d) for t, d in mem] + [(0x87000000, lido[24:])]:
    p = os.path.join(work, '%08X.bin' % t); open(p, 'wb').write(d); segs.append('{0x%08Xu,%du,"%s"}' % (t, len(d), p.replace('\\', '/')))
q = lambda x: os.path.join(work, x).replace('\\', '/')
decl = ''.join('#define %s %s\n' % x for x in [('BLOCOS', 'nb[pos]'), ('BMAX', max(nb)), ('NP', len(kn)), ('NUCLEO', n + 1), ('FAB', hex(k['fab'])), ('MB', hex(k['M'])), ('EB', hex(k['E'])),
    ('TAB', hex(k['tab']) + 'u'), ('MALLOC', hex(k['malloc'])), ('FREE', hex(k['free'])), ('GANCHO', hex(c['gancho']) + 'u'), ('RECUSA', hex(c['tabela'] + slot.JANELAS * 12) + 'u'),
    ('LOG', '"%s"' % q('sim.txt')), ('CAP', '"%s"' % q('cap.bin'))])
decl += 'static const int nb[NP]={%s};\n' % ','.join(map(str, nb))
decl += 'static const uint16_t depois[9]={%s};\nstatic const float kn[NP][12]={%s};\n' % (','.join('0x%04x' % x for t in trocas for x in struct.unpack('<3H', t[2])), ','.join('{%s}' % ','.join('%.4ff' % y for y in x + [1e9] * (12 - len(x))) for x in kn))
decl += 'static const struct { uint32_t addr, size; const char *path; } seg[] = {' + ',\n'.join(segs) + '};'
TAP = [int(x) for x in os.environ['TAP'].split(',')] if os.environ.get('TAP') else None; meio = max(nb) // 2
main = r'''int main(void){ unsigned i; int b,p; FILE *f;
  lg=fopen(LOG,"w"); cap=fopen(CAP,"wb");
  for(i=0;i<sizeof seg/sizeof seg[0];i++){ f=fopen(seg[i].path,"rb"); if(!f){P("open fail\n");return 1;} fread((void*)seg[i].addr,1,seg[i].size,f); fclose(f); }
  patch(MALLOC,(void*)my_malloc); patch(FREE,(void*)my_free); memset((void*)MB,0,12*0x14);
  for(i=0;i<9;i++) if(((uint16_t*)GANCHO)[i]!=depois[i]){ P("gancho nao confere\n"); return 1; }
  for(p=0;p<NP;p++) arq(p,0);
  fabrica(0); na=nf=0; fabrica(NP); for(p=0;p<NP;p++) P("pos %d %s\n",p,M(p)[0]==RECUSA?"RECUSADO":"aceito");
  for(b=0;b<BMAX;b++) for(p=0;p<NP;p++) if(b<nb[p]) bloco(p,b,kn[p]);
  fabrica(0); P("alocados %d devolvidos %d\nfim\n",na,nf); fclose(cap); return 0; }
'''
corpo = s.C.split('int main(void)')[0] % dict(decl=decl)
copia = 'memcpy(knob,kn,8*sizeof(float));'; assert corpo.count(copia) == 1; corpo = corpo.replace(copia, 'memcpy(knob,kn,12*sizeof(float));')     # ate 12 botoes
if TAP:
    a_ = 'desc[9]=(uint32_t)status;'; assert corpo.count(a_) == 1
    corpo = corpo.replace(a_, a_ + ' { static int beat; beat=b<%d?%d:%d; desc[6]=(uint32_t)&beat; }' % (meio, TAP[0], TAP[1]))
if os.environ.get('CICLOS'):      # ciclos do process, por bloco ligado (sem a espera real da memoria externa)
    a_ = '((void(*)(void*,uint32_t*))M(pos)[3])((void*)M(pos)[0],desc);'; assert corpo.count(a_) == 1
    corpo = '#define DO_CYCLE_COUNTS\n#include <cycle_count.h>\nstatic double cs[12],cm[12]; static int cn[12];\n' + corpo.replace(a_, '{ cycle_t c0,c1; START_CYCLE_COUNT(c0); ' + a_ + ' STOP_CYCLE_COUNT(c1,c0); if(desc[5]){ cs[pos]+=c1; cn[pos]++; if(c1>cm[pos]) cm[pos]=c1; } }')
    main = main.replace('fabrica(0); P("alocados', 'for(p=0;p<NP;p++) P("ciclos pos %d media %.0f maximo %.0f\\n",p,cs[p]/cn[p],cm[p]); fabrica(0); P("alocados')
open(os.path.join(work, 't.c'), 'w').write(corpo + main)
def ajusta(d, x, b, ps):
    if RAW:
        assert len(x) == len(ps); d = {i: f32(y) for i, y in enumerate(x)}
        for i, z in enumerate(ps):                       # cada tempo com a sua chave
            if not z.flags & 1 or x[z.sync_param] < .5: continue
            ms = f32(f32([48, 24, 36, 16, 12, 18, 8, 6, 9, 4, 3][int(x[i])] * TAP[b >= meio]) * f32(1 / 12))
            if z.unit == 4: ms = f32(1000 / ms)          # VFX_HZ: um ciclo por figura
            while ms > z.max: ms *= .5
            d[i] = ms
        return d
    if not TAP: return d
    i = next(i for i, z in enumerate(ps) if z.flags & 1); ms = f32(f32([3, 4, 6, 8, 9, 12, 16, 18, 24, 36, 48][int(x[i] / 10 + .5)] * TAP[b >= meio]) * f32(1 / 12))
    while ms > ps[i].max: ms *= .5
    return {**d, i: ms}
dxe = s.compila('t.c', work)
for f in ('sim.txt', 'cap.bin'):
    if os.path.exists(q(f)): os.remove(q(f))
r = s.roda(dxe, work, os.environ.get('LIMITE', '45000'))
log = open(q('sim.txt')).read(); print(log)
d = open(q('cap.bin'), 'rb').read(); print('blocos capturados: %d de %d' % (len(d) // 256, sum(nb)))
if 'fim' not in log: print(r.stdout[-800:], r.stderr[-800:]); raise SystemExit('FALHOU: o simulador nao chegou ao fim')
f32 = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]
ent = lambda b: [f32(f32(f32(0.001) * (i + 1)) + f32(f32(0.002) * b)) for i in range(64)]
import vfxhost
blocos = iter(struct.unpack_from('<64f', d, 256 * i) for i in range(len(d) // 256)); som = [[] for _ in kn]
for b in range(max(nb)):
    for p in range(len(kn)):
        if b < nb[p]: som[p].append(next(blocos))
os.chdir(work); host = vfxhost.Host(vfxhost.build([fonte], 'host')); falhas = 'RECUSADO' in log or len(d) != 256 * sum(nb); saidas = []
a = log.split('alocados ')[1].split(); falhas |= a[0] != a[2]
for p, x in enumerate(kn):
    inst, ps = host.instance(rate=44100), host.params(); B = nb[p]; ig = tot = 0; pior = efeito = molhado = 0.0
    for b in range(B):
        inst.set(ajusta({i: f32(z.min + f32(f32(x[i] * f32(0.01)) * f32(z.max - z.min))) if i < 5 else z.def_ for i, z in enumerate(ps)}, x, b, ps))
        r = inst.process(ent(b), enabled=b < B - 2); y = som[p][b]
        for r_, y_, e in zip(r, y, ent(b)): tot += 1; ig += r_ == y_; pior = max(pior, abs(r_ - y_)); efeito = max(efeito, abs(y_ - e)); molhado = max(molhado, abs(y_ - e * (1 - .5 * x[0] / 100)) if 0 < b < B - 2 else 0)     # so com o bloco ligado: tirando o som direto, sobra a cauda
    saidas.append(som[p]); ok = pior < 1e-4 and efeito > 1e-3 and molhado > 1e-3; falhas |= not ok
    print('%s ajuste %d %s: %d de %d amostras identicas, maior diferenca %.2g; mudanca total %.3g, cauda %.3g' % ('ok   ' if ok else 'FALHA', p, x, ig, tot, pior, efeito, molhado))
dif = all(a[:min(len(a), len(b)) - 2] != b[:min(len(a), len(b)) - 2] for i, a in enumerate(saidas) for b in saidas[:i]); falhas |= not dif; print('todos os ajustes soam diferentes entre si:', dif)
print('NUCLEO %d: %s' % (n + 1, 'HOUVE FALHA' if falhas else 'tudo conferiu')); sys.exit(bool(falhas))
