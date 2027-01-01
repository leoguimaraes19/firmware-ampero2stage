"""Ponta a ponta no simulador. Nucleo 1: carrega a imagem JA CORRIGIDA, deixa a fabrica original criar o drive e o
laco de audio original processar 6 blocos (os 2 ultimos com o efeito desligado), e compara bit a bit com o mesmo efeito compilado para o computador.
Os alocadores do firmware e as sub-rotinas do laco que nao importam aqui sao substituidos por stubs.
Nucleo 2: create/process/destroy chamados pelos ponteiros das tabelas corrigidas (sem a fabrica e o laco).
uso: python -I vfx_e2e.py <image_corrigida.bin> <pasta_de_trabalho> [efeito.c]
"""
import json, os, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import chip
from chip import CCES
ROOT = os.path.dirname(os.path.dirname(HERE))
SPEC = os.path.join(ROOT, '..', '_vfx_spec', 'vfx-guitar-plugin-spec')
EFEITO = os.path.join(SPEC, 'examples', 'portable', 'gain.c')

BLOCOS = int(os.environ.get('BLOCOS', 6))       # blocos de 32 quadros; os 2 ultimos com o efeito desligado

RAW = os.environ.get('RAW') == '1'              # efeito em categoria propria: o painel manda as unidades do efeito
CAT, IDX = int(os.environ.get('CAT', 3)), int(os.environ.get('IDX', os.environ.get('DRIVE', 8)))
TAB = {3: (0x8061E078, 0x8061E118, 0x8061E1B8), 9: (0x8061EF00, 0x8061EF78, 0x8061EFF0),
       10: (0x8061F068, 0x8061F0E8, 0x8061F168), 11: (0x8061F1E8, 0x8061F220, 0x8061F258)}

PAINEL = json.load(open(os.environ['PAINEL'])) if os.environ.get('PAINEL') else None     # botoes por bloco
if PAINEL:
    BLOCOS = len(PAINEL)

def botoes(b):
    """botoes do painel no bloco b"""
    if PAINEL:
        return tuple(PAINEL[b])
    if RAW:     # Mix, Pre Delay, Decay, Type, Tone, Mod, Trail
        return (80.0, 1.0, 50.0, float(b * 6 // BLOCOS), 60.0, 80.0, 0.0 if b == BLOCOS - 1 else 1.0)
    if BLOCOS == 6:
        return (50.0 if b < 2 else 75.0, 80.0, 0.0 if b < 2 else 100.0, 30.0)
    return ((0.0, 20.0, 40.0, 60.0, 80.0, 100.0)[b * 6 // BLOCOS], 80.0, 50.0, 60.0)     # percorre o 1o botao

def memoria(path, ini=0x2928, fim=0x5e5c78):
    s3 = open(path, 'rb').read()[0x5117c0:]; o = ini; seq = []
    while o < fim:
        code, t, cnt, arg = struct.unpack_from('<4I', s3, o); k = 0 if code & 0x100 else cnt
        if not code & 0x1000 and cnt:
            seq.append((t, s3[o+16:o+16+k] if k else struct.pack('<I', arg) * (cnt // 4)))
        o += 16 + k
    out = []
    for t, d in sorted(seq, key=lambda x: x[0]):
        if out and out[-1][0] + len(out[-1][1]) == t: out[-1][1].extend(d)
        else: out.append([t, bytearray(d)])
    return out

C = r'''
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
%(segs)s
static FILE *lg;
#define printf(...) (fprintf(lg,__VA_ARGS__), fflush(lg))
static uint32_t brk_=0x84000000u;
static void *my_malloc(int n){ void *p=(void*)brk_; memset(p,0,n); brk_+=(n+63)&~63; printf("  malloc(0x%%x) -> %%p\n",n,p); return p; }
static void my_free(void *p){ printf("  free(%%p)\n",p); }
static void patch(uint32_t sw, void *fn){ volatile uint16_t *p=(uint16_t*)(0x80A00000u+(sw-0x800000u)*2); uint32_t a=(uint32_t)fn;
  p[0]=0x063E; p[1]=(a>>16)&0xff; p[2]=a&0xffff; }
static int stub(int a,int b,int c){ return 0; }
/* envolve o process do drive: guarda o que entrou e o que saiu, sem alterar nada */
typedef void (*proc_t)(void*,uint32_t*);
static float (*const cap)[64]=(float(*)[64])0x86000000u; static int calls;   /* SDRAM livre */ static proc_t real;
static void done(int k);
static void wrap(void *inst, uint32_t *desc){ int n; float *a=(float*)desc[0];
  desc[5]=(desc[5]&0xffff0000u)|(calls<BLOCOS-2);
  memcpy((void*)desc[4],kn[calls],sizeof kn[0]);
  for(n=0;n<64;n++){ a[n]=0.001f*(n+1)+0.01f*calls; cap[2*calls][n]=a[n]; }
  real(inst,desc); for(n=0;n<64;n++) cap[2*calls+1][n]=a[n];
  if(++calls==BLOCOS) done(calls); }
#define M(pos) ((uint32_t*)(0x25d4a0+(pos)*0x14))
#define E(pos) ((uint32_t*)(0x25c724+(pos)*0x7c))
static void chain(int cat0, int idx0){
  int pos;
  for(pos=0;pos<12;pos++){ uint32_t *e=E(pos); memset(e,0,0x7c); ((uint16_t*)e)[0]=pos; ((uint16_t*)e)[1]=1;
    e[1]=pos? 0xffffffffu : (uint32_t)cat0; e[2]=pos? 0 : idx0; *(uint16_t*)((char*)e+0x76)=1; M(pos)[4]=1; }
}
/* depois do quarto bloco: grava as capturas, pede a fabrica para tirar o drive (chama destroy) e sai */
static void done(int k){
  FILE *f=fopen("%(bin)s","wb"); int j, w=0; if(f){ for(j=0;j<k;j++) w+=fwrite(cap[2*j],1,512,f); fclose(f); }
  printf("captura: %%d de %%d bytes\n",w,k*512);
  printf("factory: replace drive by empty slot\\n");
  chain(-1,0); M(0)[4]=1;
  ((void(*)(void))0x8f0185)();
  printf("done\\n");
  exit(0);
}
int main(void){
  lg=fopen("%(log)s","w"); if(!lg) return 2;
  unsigned i;  static const uint32_t stubs[]={0x8f0b54,0x8f23fc,0x8f0d6e,0x8f0479,0x8f014a,0x8f06d9,0x8f29dc,0x8f2b7d,0x8f2d04,0x8e987d};
  
  for(i=0;i<sizeof seg/sizeof seg[0];i++){ FILE *f=fopen(seg[i].path,"rb"); if(!f){printf("open fail\n");return 1;}
    fread((void*)seg[i].addr,1,seg[i].size,f); fclose(f); }
  patch(0x8f70c0,(void*)my_malloc); patch(0x8f6a2a,(void*)my_free);
  *(uint32_t*)0x2c4c7c=32;
  memset((void*)0x25d4a0,0,12*0x14); chain(%(cat)d,%(drive)d);
  printf("factory: create chain\n"); 
  ((void(*)(void))0x8f0185)();
  printf("pos0 module: %%08lx %%08lx %%08lx %%08lx\n",(unsigned long)M(0)[0],(unsigned long)M(0)[1],(unsigned long)M(0)[2],(unsigned long)M(0)[3]); 
  for(i=0;i<sizeof stubs/sizeof stubs[0];i++) patch(stubs[i],(void*)stub);
  real=(proc_t)M(0)[3]; M(0)[3]=(uint32_t)wrap;
  for(i=0;i<BLOCOS && calls<BLOCOS;i++) ((void(*)(void))0x8f3036)();
  printf("o laco retornou, chamadas %%d\\n",calls);
  return 0;
}
'''

# Nucleo 2: a fabrica e o laco dele nao foram localizados; aqui as tres funcoes sao chamadas pelos ponteiros das tabelas.
C2 = r'''
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
%(segs)s
static uint32_t brk_=0x84000000u;
static void *my_malloc(int n){ void *p=(void*)brk_; memset(p,0,n); brk_+=(n+63)&~63; return p; }
static int frees;
static void my_free(void *p){ frees++; }
static void patch(uint32_t sw, void *fn){ volatile uint16_t *p=(uint16_t*)(0x80A00000u+(sw-0x800000u)*2); uint32_t a=(uint32_t)fn;
  p[0]=0x063E; p[1]=(a>>16)&0xff; p[2]=a&0xffff; }
static float cap[2*BLOCOS][64], audio[64], knob[25];
int main(void){
  unsigned i; int b,n; void *inst=0, *desc[16]={0}; FILE *f;
  for(i=0;i<sizeof seg/sizeof seg[0];i++){ f=fopen(seg[i].path,"rb"); if(!f) return 1;
    fread((void*)seg[i].addr,1,seg[i].size,f); fclose(f); }
  patch(0xa83bf2,(void*)my_malloc); patch(0xa83584,(void*)my_free);
  desc[0]=audio; desc[3]=(void*)44100; desc[4]=knob;
  if(!((int(*)(void**,const void*))(*(uint32_t*)(%(t0)du+4*%(drive)d)))(&inst,0)) return 3;
  for(b=0;b<BLOCOS;b++){
    desc[5]=(void*)(b<BLOCOS-2);
    memcpy(knob,kn[b],sizeof kn[0]);
    for(n=0;n<64;n++) cap[2*b][n]=audio[n]=0.001f*(n+1)+0.01f*b;
    ((void(*)(void*,void**))(*(uint32_t*)(%(t2)du+4*%(drive)d)))(inst,desc);
    for(n=0;n<64;n++) cap[2*b+1][n]=audio[n];
  }
  ((void(*)(void*))(*(uint32_t*)(%(t1)du+4*%(drive)d)))(inst);
  f=fopen("%(bin)s","wb"); fwrite(cap,1,sizeof cap,f); fclose(f);
  f=fopen("%(log)s","w"); fprintf(f,"nucleo 2: instancia %%p, %%d chamadas a free\\n",inst,frees); fclose(f);
  return 0;
}
'''

def main(image, work, nucleo=1):
    os.makedirs(work, exist_ok=True); segs = []
    mem = memoria(image) if nucleo == 1 else [x for x in memoria(image, 0x5e5c78, 0xb14cdc) if x[0] >= 0x80000000]
    for t, d in mem:
        p = os.path.join(work, '%08X.bin' % t); open(p, 'wb').write(d)
        segs.append('{0x%08Xu,%du,"%s"}' % (t, len(d), p.replace('\\', '/')))
    decl = '#define BLOCOS %d\nstatic const float kn[BLOCOS][%d]={%s};\n' % (
        BLOCOS, len(botoes(0)), ','.join('{%s}' % ','.join('%sf' % v for v in botoes(b)) for b in range(BLOCOS)))
    decl += 'static const struct { uint32_t addr, size; const char *path; } seg[] = {\n ' + ',\n '.join(segs) + '};'
    open(os.path.join(work, 'e2e.c'), 'w').write((C if nucleo == 1 else C2) % dict(segs=decl, drive=IDX, cat=CAT, t0=TAB[CAT][0] + 0x07fef928, t1=TAB[CAT][1] + 0x07fef928, t2=TAB[CAT][2] + 0x07fef928, bin=os.path.abspath(os.path.join(work, 'cap.bin')).replace('\\', '/'), log=os.path.abspath(os.path.join(work, 'sim.txt')).replace('\\', '/')))
    dxe = chip.compila('e2e.c', work)
    for f in ('sim.txt', 'cap.bin'):
        if os.path.exists(os.path.join(work, f)): os.remove(os.path.join(work, f))
    chip.roda(dxe, work, 600000)
    out = open(os.path.join(work, 'sim.txt')).read().splitlines()
    for l in out:
        print(l)
    # referencia no computador
    sys.path.insert(0, os.path.join(SPEC, 'tools'))
    import vfxhost
    os.chdir(work)
    host = vfxhost.Host(vfxhost.build([EFEITO], 'host'))
    inst, inst_params = host.instance(rate=44100), host.params()
    f32 = lambda v: struct.unpack('<f', struct.pack('<f', v))[0]
    cap = open(os.path.join(work, 'cap.bin'), 'rb').read()
    vals = struct.unpack('<%df' % (len(cap) // 4), cap)
    ins = [vals[128*k:128*k+64] for k in range(len(vals) // 128)]
    blocks = [vals[128*k+64:128*k+128] for k in range(len(vals) // 128)]
    if len(blocks) != BLOCOS: raise SystemExit('captura incompleta: %d de %d blocos' % (len(blocks), BLOCOS))
    exact = total = 0; worst = 0.0
    for b, hexes in enumerate(blocks):
        painel = botoes(b)
        inst.set({i: f32(max(p.min, min(p.max, painel[i]))) if RAW else f32(p.min + f32(f32(painel[i] * f32(0.01)) * f32(p.max - p.min)))
                  for i, p in enumerate(inst_params)})
        ref = inst.process(list(ins[b]), enabled=b < BLOCOS - 2)
        for x, y in zip(ref, hexes):
            total += 1; exact += y == x; worst = max(worst, abs(y - x) / max(abs(x), 1e-9))
        if BLOCOS <= 6 or b % 32 == 0:
            print('bloco %d: entrada[0..1] %.6g %.6g -> saida %.6g %.6g' % ((b,) + ins[b][:2] + hexes[:2]))
    print('blocos %d, amostras %d, identicas bit a bit %d, maior erro relativo %.3g' % (len(blocks), total, exact, worst))

if __name__ == '__main__':
    img, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    if len(sys.argv) > 3:
        EFEITO = os.path.abspath(sys.argv[3])
    cwd = os.getcwd()
    for n in (1, 2):
        print('=== nucleo %d' % n); sys.stdout.flush()
        main(img, os.path.join(work, 'n%d' % n), n); os.chdir(cwd)
