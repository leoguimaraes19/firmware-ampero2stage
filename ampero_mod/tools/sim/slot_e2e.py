"""Carregador de efeitos por slot (Sound Clone), no simulador CCES, um nucleo por vez.
A imagem de entrada ja passou por patch/patch_slot.py: a memoria e montada a partir dos blocos de boot dela.
A fabrica original do DSP cria os modulos a partir da tabela de arquivos, como faria depois de receber o preset:
  1. sem o carregador: guarda o som de um Sound Clone comum (dados sinteticos);
  2. com o carregador: gain, tremolo, gain com outros botoes e delay em posicoes diferentes, ao mesmo tempo, mais o mesmo Sound Clone;
  3. containers ruins, um por vez: recusa e som intacto;
  4. trocas repetidas: janelas e memoria devolvidas;
  5. sequencia de escritas nos registradores do cache, capturada no lugar da rotina de fabrica da L1.
O som dos efeitos e comparado com o mesmo codigo compilado no computador.
Nao cobre: chegada dos dados pela SPI, cache, tempo de processamento, tela.
uso: python -I tools/sim/slot_e2e.py <image.bin> <pasta_de_trabalho> <nucleo 1 ou 2>"""
import os, random, struct, subprocess, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, 'plataforma')]
os.environ.setdefault('ZIG', r'C:\Tools\zig-x86_64-windows-0.14.1\zig.exe')
import vfx_e2e as v, slot, clo
from chip import compila, roda
BLOCOS, CONT = int(os.environ.get('BLOCOS', 72)), os.path.join(v.SPEC, 'examples', 'portable')
N = [dict(fab=0x8f0185, M=0x25d4a0, E=0x25c724, tab=0x806CF9D0, malloc=0x8f70c0, free=0x8f6a2a, ldr=(0x2928, 0x5e5c78)),
     dict(fab=0xa8078a, M=0x259d58, E=0x2c1410, tab=0x88621E98, malloc=0xa83bf2, free=0xa83584, ldr=(0x5e5c78, 0xb14cdc))]
C = r'''
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
%(decl)s
static FILE *lg;
#define P(...) (fprintf(lg,__VA_ARGS__), fflush(lg))
static uint32_t brk_=0x84000000u; static int na,nf;
static void *my_malloc(int n){ void *p=(void*)brk_; memset(p,0,n); brk_+=(n+63)&~63; na++; if(na<9) P("  malloc %%x -> %%p\n",n,p); return p; }
static void my_free(void *p){ if(p) nf++; }
static uint16_t *hw(uint32_t sw){ return (uint16_t*)(0x80A00000u+(sw-0x800000u)*2); }
static void patch(uint32_t sw, void *fn){ volatile uint16_t *p=hw(sw); uint32_t a=(uint32_t)fn; p[0]=0x063E; p[1]=(a>>16)&0xff; p[2]=a&0xffff; }
#define M(pos) ((uint32_t*)(MB+(pos)*0x14))
#define E(pos) ((uint32_t*)(EB+(pos)*0x7c))
#define FILES ((const uint8_t*)0x87000000u)
static void arq(int pos,int k){ memcpy((void*)(TAB+pos*0x6288),FILES+k*8840,8840); }
static void fabrica(int n){ int pos;     /* as n primeiras posicoes com Sound Clone (categoria 16), as outras vazias */
  for(pos=0;pos<12;pos++){ uint32_t *e=E(pos); memset(e,0,0x7c); ((uint16_t*)e)[0]=pos; ((uint16_t*)e)[1]=1;
    e[1]=pos<n?16u:0xffffffffu; *(uint16_t*)((char*)e+0x76)=NUCLEO;     /* bit 0 = nucleo 1 cria o modulo, bit 1 = nucleo 2 */
    M(pos)[4]=1; }
  ((void(*)(void))FAB)(); }
static uint32_t reg[600][2]; static int nr; static void grava(uint32_t r,uint32_t v){ if(nr<600){ reg[nr][0]=r; reg[nr][1]=v; } nr++; }
static float audio[64], knob[25]; static uint32_t desc[16], status[16];
static FILE *cap;
static void bloco(int pos,int b,const float *kn){ int n;
  memcpy(knob,kn,8*sizeof(float)); memset(desc,0,sizeof desc);
  desc[0]=(uint32_t)audio; desc[1]=desc[2]=32; desc[3]=44100; desc[4]=(uint32_t)knob; desc[5]=b<BLOCOS-2; desc[9]=(uint32_t)status;
  for(n=0;n<64;n++) audio[n]=0.001f*(n+1)+0.002f*b;
  ((void(*)(void*,uint32_t*))M(pos)[3])((void*)M(pos)[0],desc);
  fwrite(audio,1,256,cap); }
int main(void){ unsigned i; int b,p,r0; FILE *f;
  lg=fopen(LOG,"w"); cap=fopen(CAP,"wb");
  for(i=0;i<sizeof seg/sizeof seg[0];i++){ f=fopen(seg[i].path,"rb"); if(!f){P("open fail\n");return 1;} fread((void*)seg[i].addr,1,seg[i].size,f); fclose(f); }
  P("memoria carregada\n");
  patch(MALLOC,(void*)my_malloc); patch(FREE,(void*)my_free);
  memset((void*)MB,0,12*0x14); 
  for(p=0;p<5;p++) arq(p,p);
  for(i=0;i<9;i++) if(((uint16_t*)GANCHO)[i]!=depois[i]){ P("gancho nao confere\n"); return 1; }
  memcpy((void*)GANCHO,antes,18);
  arq(0,4); fabrica(1); P("sem carregador: process %%lx instancia %%lx\n",(unsigned long)M(0)[3],(unsigned long)M(0)[0]);
  for(b=0;b<BLOCOS;b++) bloco(0,b,kn[4]);
  if(M(0)[0]) P("fabrica: arquivo em uso %%lx\n",(unsigned long)*(uint32_t*)(M(0)[0]+0x9cd0));
  fabrica(0); P("alocados %%d devolvidos %%d\n",na,nf);
  memcpy((void*)GANCHO,depois,18);
  arq(0,0); na=nf=0; fabrica(5);
  for(p=0;p<5;p++) P("pos %%d create %%lx process %%lx instancia %%lx\n",p,(unsigned long)M(p)[1],(unsigned long)M(p)[3],(unsigned long)M(p)[0]);
  for(b=0;b<BLOCOS;b++) for(p=0;p<5;p++) bloco(p,b,kn[p]);
  fabrica(0); P("alocados %%d devolvidos %%d\n",na,nf);
  for(i=0;i<RUINS;i++){ na=0; arq(0,5+i); fabrica(1); r0=M(0)[0]==RECUSA; bloco(0,0,kn[0]); P("ruim %%d recusado %%d alocados %%d\n",i,r0,na); }
  fabrica(0); na=nf=0;
  for(i=0;i<30;i++){ arq(0,0); arq(1,1); fabrica(2); if(M(0)[0]==RECUSA||M(1)[0]==RECUSA) P("troca %%d recusada\n",i); }
  bloco(0,0,kn[0]); fabrica(0); P("trocas: alocados %%d devolvidos %%d\n",na,nf);
  { volatile uint16_t *q=(uint16_t*)(0x240000u+(POKE-0x120000u)*2); uint32_t a=(uint32_t)grava; q[0]=0x063E; q[1]=(a>>16)&0xff; q[2]=a&0xffff; }
  arq(0,0); fabrica(1); P("cache %%lx %%d",(unsigned long)M(0)[0],nr); for(i=0;i<nr;i++) P(" %%lx:%%lx",(unsigned long)reg[i][0],(unsigned long)reg[i][1]); P("\n");
  P("fim\n"); fclose(cap); return 0; }
'''
def refaz(c):
    c = bytearray(c); c[12:16] = bytes(4); struct.pack_into('<I', c, 12, zlib.crc32(c)); return bytes(c)
def muda(c, fmt, o, val, crc=True):
    c = bytearray(c); struct.pack_into(fmt, c, o, val); return refaz(c) if crc else bytes(c)
def ruins(c):
    im = struct.unpack_from('<I', c, 64 + 12)[0]; rel0 = 64 + 32 + im; b = bytearray(c); b[200] ^= 1
    return [('versao 4', muda(c, '<H', 4, 4), 1), ('cabecalho 60', muda(c, '<H', 6, 60), 2), ('tamanho 8708', muda(c, '<I', 8, 8708), 3),
            ('tamanho 0xFFFFFFFC', muda(c, '<I', 8, 0xFFFFFFFC), 3), ('tamanho 68', muda(c, '<I', 8, 68), 3), ('outro aparelho', muda(c, '<4s', 16, b'gp20'), 4),
            ('ABI 2', muda(c, '<H', 32, 2), 5), ('bloco 9', muda(c, '<B', 34, 9), 6), ('flags 1', muda(c, '<B', 35, 1), 6),
            ('um bit trocado', bytes(b), 7), ('cortado na metade', c[:len(c) // 2], 7), ('id diferente', muda(c, '<I', 36, 5), 8),
            ('bloco diferente', muda(c, '<B', 34, 7), 8), ('imagem maior que o arquivo', muda(c, '<I', 76, 0x3000), 9), ('imagem vazia', muda(c, '<I', 76, 0), 9),
            ('realocacoes demais', muda(c, '<I', 80, 0x7fffffff), 10), ('create fora', muda(c, '<I', 84, im // 2), 11),
            ('process fora', muda(c, '<I', 92, 0xFFFFFFF0), 11), ('realocacao fora', muda(c, '<H', rel0, 0x1fff), 12), ('realocacao bit 15', muda(c, '<H', rel0, 0x8001), 12)]

def main(image, work, n):
    os.makedirs(work, exist_ok=True); k = N[n]; c = slot.NUCLEOS[n]
    fontes = [os.path.join(CONT, 'gain.c'), os.path.join(CONT, 'tremolo.c'), os.path.join(CONT, 'gain.c'), os.path.join(ROOT, 'efeitos', 'delay6.c')]
    cs = [slot.empacotar(f, os.path.join(work, 'e%d' % i), 0x56460001 + i)[0] for i, f in enumerate(fontes)]
    rnd = random.Random(1); clone = b''.join(struct.pack('<f', rnd.uniform(-.05, .05)) for _ in range(2210))
    # palavras 30 a 33: posicao (bytes) e quantidade dos dois blocos de coeficientes; com quantidade zero a fabrica ignora o arquivo
    clone = clone[:120] + struct.pack('<4I', 0, 256, 1024, 512) + clone[136:]
    rs = ruins(cs[0]); cru = lambda x: bytes(clo.INICIO) + x.ljust(clo.LIMITE, b'\0')[:clo.LIMITE]     # os ruins nao passam por clo.embrulha
    arqs = b''.join([clo.embrulha(x) for x in cs] + [clone] + [cru(r[1]) for r in rs])
    base, img, nucleos = slot.carregador(os.path.join(work, 'carregador')); trocas = nucleos[n][1]
    outro = [(t, d) for t, d in v.memoria(image, *N[1 - n]['ldr']) if t < base + 0x1000 and t + len(d) > base]      # parte do carregador que viaja no fluxo do outro nucleo
    mem = v.memoria(image, *k['ldr']) + [(max(t, base), d[max(0, base - t):]) for t, d in outro]
    juntos = bytearray(len(img))
    for t, d in mem:
        for i in range(max(t, base), min(t + len(d), base + len(img))): juntos[i - base] = d[i - t]
    assert bytes(juntos) == img, 'o carregador na imagem nao confere'
    segs = []
    # o codigo do nucleo 2 enxerga a propria L1 em 0x24....; no simulador ele roda no primeiro SHARC
    for t, d in [(t - 0x800000 if 0x28a00000 <= t < 0x29000000 else t, d) for t, d in mem] + [(0x87000000, arqs)]:
        p = os.path.join(work, '%08X.bin' % t); open(p, 'wb').write(d); segs.append('{0x%08Xu,%du,"%s"}' % (t, len(d), p.replace('\\', '/')))
    lixo = [1e9] * 3                       # o que vier depois do quinto botao nao pode ser usado
    kn = [[50, 80, 0, 30, 60], [40, 70, 0, 50, 50], [75, 20, 100, 60, 10], [50, 0, 35, 0, 50], [50, 50, 50, 50, 50]]; kn = [x + lixo for x in kn]
    h9 = lambda i: ','.join('0x%04x' % x for t in trocas for x in struct.unpack('<3H', t[i])); q = lambda x: os.path.abspath(os.path.join(work, x)).replace('\\', '/')
    decl = ''.join('#define %s %s\n' % x for x in [('BLOCOS', BLOCOS), ('RUINS', len(rs)), ('NUCLEO', n + 1), ('FAB', hex(k['fab'])), ('MB', hex(k['M'])), ('EB', hex(k['E'])),
        ('TAB', hex(k['tab']) + 'u'), ('MALLOC', hex(k['malloc'])), ('FREE', hex(k['free'])), ('GANCHO', hex(c['gancho']) + 'u'), ('RECUSA', hex(c['tabela'] + slot.JANELAS * 12) + 'u'), ('POKE', hex(c['poke']) + 'u'),
        ('LOG', '"%s"' % q('sim.txt')), ('CAP', '"%s"' % q('cap.bin'))])
    decl += 'static const uint16_t antes[9]={%s}, depois[9]={%s};\nstatic const float kn[5][8]={%s};\n' % (h9(1), h9(2), ','.join('{%s}' % ','.join('%.1ff' % x for x in r) for r in kn))
    decl += 'static const struct { uint32_t addr, size; const char *path; } seg[] = {' + ',\n'.join(segs) + '};'
    open(os.path.join(work, 't.c'), 'w').write(C % dict(decl=decl))
    dxe = compila('t.c', work)
    for f in ('sim.txt', 'cap.bin'):
        if os.path.exists(os.path.join(work, f)): os.remove(os.path.join(work, f))
    r = roda(dxe, work, os.environ.get('LIMITE', '45000'))
    print('\n'.join(l for l in (r.stdout + r.stderr).splitlines() if 'rror' in l))
    log = open(os.path.join(work, 'sim.txt')).read(); print(log)
    if 'fim' not in log: raise SystemExit('FALHOU: o simulador nao chegou ao fim')
    d = open(os.path.join(work, 'cap.bin'), 'rb').read(); bl = [struct.unpack_from('<64f', d, 256 * i) for i in range(len(d) // 256)]
    f32 = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]; falhas = []
    def diz(nome, ok, extra=''):
        print(('ok    ' if ok else 'FALHA ') + nome + extra); ok or falhas.append(nome)
    ent = lambda b: [f32(f32(f32(0.001) * (i + 1)) + f32(f32(0.002) * b)) for i in range(64)]
    sem, com = bl[:BLOCOS], bl[BLOCOS:6 * BLOCOS]; resto = bl[6 * BLOCOS:]
    diz('Sound Clone comum: som identico com e sem o carregador', all(com[5 * b + 4] == sem[b] for b in range(BLOCOS)) and any(abs(x - y) > 1e-4 for b in range(BLOCOS) for x, y in zip(sem[b], ent(b))), ', maior mudanca no sinal %.3g' % max(abs(x - y) for b in range(BLOCOS) for x, y in zip(sem[b], ent(b))))
    import vfxhost
    for p, f in enumerate(fontes):
        pasta = os.path.join(work, 'h%d' % p); os.makedirs(pasta, exist_ok=True); os.chdir(pasta)
        host = vfxhost.Host(vfxhost.build([f], 'host')); inst, ps = host.instance(rate=44100), host.params(); ig = tot = 0; pior = 0.0; muda_ = False
        for b in range(BLOCOS):
            inst.set({i: f32(q_.min + f32(f32(kn[p][i] * f32(0.01)) * f32(q_.max - q_.min))) if i < 5 else q_.def_ for i, q_ in enumerate(ps)})
            r = inst.process(ent(b), enabled=b < BLOCOS - 2)
            for x, y, z in zip(r, com[5 * b + p], ent(b)): tot += 1; ig += x == y; pior = max(pior, abs(x - y)); muda_ |= abs(y - z) > 1e-4
        diz('posicao %d, %s' % (p, os.path.basename(f)), pior < 2e-6 and muda_, ': %d de %d amostras identicas, maior diferenca %.2g, altera o sinal: %s' % (ig, tot, pior, muda_))
    os.chdir(ROOT); L = log.splitlines()
    for i, (nome, _, _) in enumerate(rs):
        diz('ruim: ' + nome, 'ruim %d recusado 1 alocados 11'     # 1 por posicao vazia, da fabrica
            % i in L and all(abs(x - y) < 1e-7 for x, y in zip(resto[i], ent(0))))
    a = [l.split() for l in L if 'alocados' in l and 'ruim' not in l]
    diz('memoria devolvida nas trocas', all(x[-1] == x[-3] for x in a[1:]) and int(a[-1][-1]) >= 120, ' ' + str([(x[-3], x[-1]) for x in a]))
    diz('30 trocas seguidas sem recusa', not any(l.startswith('troca ') for l in L))
    x = next(l for l in L if l.startswith('cache')).split(); w = [tuple(int(y, 16) for y in z.split(':')) for z in x[3:]]
    im = struct.unpack_from('<I', cs[0], 64 + 12)[0]; ini = min(b for a, b in w if a == 0x3e010); lin = list(range(ini, ini + im, 64)); esp = []
    for l in lin: esp += [(0x3e002, w[0][1]), (0x3e010, l), (0x3e011, l + 64), (0x3e002, w[3][1])]
    fim = w[len(esp):]
    diz('cache: todas as linhas do efeito gravadas, depois instrucoes e desvios invalidados', w[:len(esp)] == esp and w[0][1] == w[3][1] | 3 and ini in range(c['janelas'], c['janelas'] + slot.JANELAS * 0x4000, 0x4000)
        and [a for a, _ in fim] == [0x3e000, 0x31400, 0x31400] and fim[0][1] & 0x40 and fim[1][1] == (fim[2][1] | 0x80) & ~1, ', %d linhas' % len(lin))
    print('NUCLEO %d: %s' % (n + 1, 'tudo conferiu' if not falhas else '%d falhas' % len(falhas))); return not falhas
if __name__ == '__main__':
    os.chdir(ROOT); sys.exit(not main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), int(sys.argv[3]) - 1))
