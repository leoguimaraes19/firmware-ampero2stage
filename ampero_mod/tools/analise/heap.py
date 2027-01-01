"""run(nome, programa_C, nucleo): roda C no simulador com a imagem carregada. IMAGEM=<image.bin>; TRABALHO=<pasta>."""
import os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sim'))
import vfx_e2e as e
import tempfile
S = os.environ.get('TRABALHO', os.path.join(tempfile.gettempdir(), 'ampero_heap'))
def run(name, csrc, core=1, image=os.environ.get('IMAGEM')):
    work = os.path.join(S, 'heap', name); os.makedirs(work, exist_ok=True); segs = []
    mem = e.memoria(image) if core == 1 else [x for x in e.memoria(image, 0x5e5c78, 0xb14cdc) if x[0] >= 0x80000000]
    for t, d in mem:
        p = os.path.join(work, '%08X.bin' % t); open(p, 'wb').write(d); segs.append('{0x%08Xu,%du,"%s"}' % (t, len(d), p.replace('\\', '/')))
    head = '''#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
static const struct { uint32_t addr, size; const char *path; } seg[] = {%s};
static FILE *lg;
#define printf(...) (fprintf(lg,__VA_ARGS__), fflush(lg))
static void patch(uint32_t sw, void *fn){ volatile uint16_t *p=(uint16_t*)(0x80A00000u+(sw-0x800000u)*2); uint32_t a=(uint32_t)fn;
  p[0]=0x063E; p[1]=(a>>16)&0xff; p[2]=a&0xffff; }
static int load(void){ unsigned i; lg=fopen("log.txt","w"); for(i=0;i<sizeof seg/sizeof seg[0];i++){ FILE *f=fopen(seg[i].path,"rb"); if(!f) return 0;
  fread((void*)seg[i].addr,1,seg[i].size,f); fclose(f); } return 1; }
''' % ',\n'.join(segs)
    open(os.path.join(work, 'e.c'), 'w').write(head + csrc)
    dxe = e.chip.compila('e.c', work)
    if os.path.exists(os.path.join(work, 'log.txt')): os.remove(os.path.join(work, 'log.txt'))
    e.chip.roda(dxe, work, 60000)
    print(open(os.path.join(work, 'log.txt')).read())
