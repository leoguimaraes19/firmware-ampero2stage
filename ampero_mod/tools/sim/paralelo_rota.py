"""Prova do roteamento Split At / Parallel: roda a rotina das marcas (MCU, Unicorn) e o caminho do som nos dois nucleos (simulador SHARC).
Cada bloco p soma 2^p. Um modelo ideal calcula todos os buffers; o nucleo testado faz a sua metade, com cada corte possivel.
uso: python -I paralelo_rota.py <image.bin> <pasta> <1|2>"""
import os, struct, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace('\\', '/'); sys.path.insert(0, R + '/tools/sim')
from vfx_e2e import memoria, CCES
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB; import unicorn.arm_const as A
img, work, nuc = sys.argv[1], sys.argv[2], int(sys.argv[3]); os.makedirs(work, exist_ok=True)
I = open(img, 'rb').read()
def marcas(s, m):
    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB); u.mem_map(0, 0x100000); u.mem_map(0x20000000, 0x100000); u.mem_write(0, I[0x1C:0x4C38C])
    u.mem_write(0x4A4DC, b'\x70\x47')                           # o resto (custos, envio) nao interessa aqui
    B = 0x20009C48; u.mem_write(B + 0x604, struct.pack('<h', s)); u.mem_write(B + 0x620, struct.pack('<h', m))
    u.reg_write(A.UC_ARM_REG_SP, 0x200F0000); u.reg_write(A.UC_ARM_REG_LR, 0x90001)
    u.emu_start(0x4BE0D, 0x90000, count=200000); assert u.reg_read(A.UC_ARM_REG_PC) == 0x90000
    r = [struct.unpack('<4h', u.mem_read(B + 128 + 124 * p, 8)) for p in range(12)]
    n = u.mem_read(0x20001A80 - 0x1A80 + 0, 1) and 0
    return [x[0] for x in r], [x[2] for x in r], [x[3] for x in r], struct.unpack('<h', u.mem_read(B + 0x604, 2))[0], struct.unpack('<h', u.mem_read(B + 0x620, 2))[0]
def esperado(s, m):                                             # comuns, A, B, resto, entrada separada na B
    if m > 6:
        q = 6 if s == 11 else s; p = min(m - 16, (12 - q) // 2); return list(range(q)), list(range(q, q + p)), list(range(q + p, q + 2 * p)), list(range(q + 2 * p, 12)), True
    if s == 6: return list(range(12)), [], [], [], None
    if m < 0 and s >= 0: k = s or 6; b = (k + 13) // 2; return list(range(k)), list(range(k, b)), list(range(b, 12)), [], False
    if m < 0: return [], list(range(6)), list(range(6, 12)), [], False
    k = max(s, 0); return list(range(k)), list(range(k, m)), list(range(6, 12)), list(range(m, 6)), True
CASOS = [(s if s != 6 else 11, 16 + p) for s in range(11) for p in range(1, (12 - s) // 2 + 1)] + [(k, -1) for k in range(0, 11)] \
      + [(s, m) for s in range(-1, 6) for m in range(max(s, 0) + (s >= 0), 7)] + [(9, 22), (11, 22)]
T = []
for s, m in CASOS:
    o, mk, ty, campo, mx = marcas(s, m); c, a, b, r, junta = esperado(s, m)
    assert sorted(o) == list(range(12)), (s, m, o)
    seq = c + a + b + r
    assert [o[p] for p in seq] == list(range(12)), ('ordem', s, m, o)
    T.append((s, m, o, mk, ty, campo, mx, c, a, b, r, junta))
P = {1: dict(f=0x8f23fc, proc=0x8f2d04, cls=0x8f0dbc, mix=0x8f29dc, buf=0x2c5c98, split=0x25cd1c, inp=0x25ccf4, ent=0x25c724, n=0x2c4c7c, vo=0x80BFBCF8),
     2: dict(f=0xa8158d, proc=0xa81e95, cls=0xa81197, mix=0xa81b6d, buf=0x2c2a08, split=0x2c1a08, inp=0x2c19e0, ent=0x2c1410, n=0x2c1b04, vo=0x80F10DC8)}[nuc]
segs = []
for t, d in (memoria(img) if nuc == 1 else [((t - 0x28800000 if 0x28A00000 <= t < 0x28C00000 else t), d) for t, d in memoria(img, 0x5e5c78, 0xb14cdc) if t >= 0x80000000 or 0x28AC0000 <= t < 0x28AD0000]):
    p = os.path.join(work, '%08X.bin' % t).replace('\\', '/'); open(p, 'wb').write(d); segs.append('{0x%08Xu,%du,"%s"}' % (t, len(d), p))
lin = ',\n'.join('{%d,%d,%d,%d,{%s},{%s},{%s},%d,%d,%d,%d,%d}' % (s, m, campo, mx, ','.join(map(str, o)), ','.join(map(str, mk)), ','.join(map(str, ty)),
      len(c), a[-1] if a else 11, b[0] if b else -1, r[0] if r else -1, {True: 1, False: 0, None: 2}[j]) for s, m, o, mk, ty, campo, mx, c, a, b, r, j in T)
C = r'''
#include <stdio.h>
#include <stdint.h>
#include <string.h>
static const struct {uint32_t addr,size; const char*path;} seg[]={SEGS};
static const struct {int s,m,campo,mx,o[12],mk[12],ty[12],nc,fa,ib,r0,junta;} T[]={CASOS};
#define BUF(p) ((volatile float*)(BUF0+(p)*0x100))
#define E(p,o) (*(volatile int16_t*)(ENT+(p)*0x7c+(o)))
static float X[12],gA,gB; static int igual(int p){int j; for(j=0;j<64;j+=(j&1)?6:1) if(BUF(p)[j]>X[p]*1.0001f+.001f||BUF(p)[j]<X[p]*.9999f-.001f) return 0; return 1;}
static void poe(int p,float v){int j; for(j=0;j<64;j++) BUF(p)[j]=v;}
int main(void){ int i,k,p,q,n,lado,cut; int certos=0,total=0; FILE*lg=fopen("LOG","w");
 for(i=0;i<sizeof seg/sizeof seg[0];i++){FILE*f=fopen(seg[i].path,"rb"); if(!f)return 1; fread((void*)seg[i].addr,1,seg[i].size,f); fclose(f);}
 *(volatile uint32_t*)NFR=64; *(volatile int16_t*)(SPL+2)=0; *(volatile float*)(SPL+0xc)=.5f; *(volatile float*)(SPL+0x10)=.25f;
 *(volatile int16_t*)INP=0; *(volatile int16_t*)(INP+2)=0; *(volatile float*)(INP+4)=1;
 *(volatile int16_t*)(INP+8)=6; *(volatile int16_t*)(INP+10)=0; *(volatile float*)(INP+12)=1; *(volatile int16_t*)(INP+0x10)=3; *(volatile float*)(INP+0x14)=1; *(volatile float*)(INP+0x18)=.5f;
 for(i=0;i<8;i++) *(volatile float*)(SPL+0x28+4*i)=i<2?.5f:0; *(volatile float*)(SPL+0x30)=1; *(volatile float*)(SPL+0x34)=.75f; *(volatile float*)(SPL+0x3c)=1; *(volatile int32_t*)(SPL+0x40)=0;
 { memset((void*)ENT,0,12*0x7c); E(0,0x7a)=4; E(1,0x7a)=5; E(2,0x7a)=6; ((void(*)(void))CLS)();
   poe(0,1);poe(1,0);poe(2,0);((void(*)(int))PROC)(2); gA=BUF(2)[0]; fprintf(lg,"calibra A %g %g",gA,BUF(2)[1]);
   poe(0,0);poe(1,1);poe(2,0);((void(*)(int))PROC)(2); gB=BUF(2)[0]; fprintf(lg," B %g %g\n",gB,BUF(2)[1]); }
 for(k=0;k<sizeof T/sizeof T[0];k++){ int ruim=0;
  *(volatile int16_t*)SPL=T[k].campo; *(volatile int16_t*)(SPL+0x1c)=T[k].mx; *(volatile int16_t*)(INP+8)=T[k].junta==2?5:6;
  memset((void*)ENT,0,12*0x7c); for(p=0;p<12;p++){E(p,0x74)=T[k].o[p];E(p,0x78)=T[k].mk[p];E(p,0x7a)=T[k].ty[p];}
  ((void(*)(void))CLS)();
  { float v=1000,cm=1000,fa=0;                                 /* modelo ideal */
    for(n=0;n<12;n++){ for(p=0;T[k].o[p]!=n;p++); 
      if(p==T[k].nc&&T[k].junta!=2&&T[k].s>=0){cm=v; v*=.5f;} 
      if(p==T[k].ib){ fa=v; v=T[k].s>=0?cm*.25f:0; }
      if(p==T[k].r0) v=fa*gA+v*gB;
      v+=(float)(1<<p); X[p]=v; } }
  for(lado=0;lado<2;lado++) for(cut=0;cut<=12;cut++){ int ok=1; if(k%4&&cut%3&&cut!=11) continue;
   for(p=0;p<12;p++) poe(p,-5000);
   if(!lado) for(n=0;n<cut;n++){ for(p=0;T[k].o[p]!=n;p++); if(T[k].mk[p]==1){ poe(6,p?X[p-1]:1000);} poe(p,X[p]); }
   for(n=0;n<12;n++){ for(p=0;T[k].o[p]!=n;p++); if((n<cut)==!lado) continue; int j;
     if(p)((void(*)(int))FN)(p); else poe(0,1000);
     if(E(p,0x7a)==6||E(p,0x78)==1||E(p,0x78)==2)((void(*)(int))PROC)(p);
     for(j=0;j<64;j++) BUF(p)[j]+=(float)(1<<p); if(!igual(p)){ if(ok) fprintf(lg,"  s=%d m=%d lado %d corte %d: posicao %d deu %g, esperado %g\n",T[k].s,T[k].m,lado,cut,p,BUF(p)[0],X[p]); ok=0;} }
   if(!lado||cut==12){ uint32_t vo; 
     if(T[k].mx==6){ float a=X[T[k].fa],b=X[11],e=a*gA+b*gB; int j,mau=0; ((void(*)(void))MIX)(); for(j=0;j<64;j++) if(BUF(5)[j]>e*1.0001f||BUF(5)[j]<e*.9999f) mau=1; if(mau){ok=0; fprintf(lg,"  s=%d m=%d corte %d: saida %g %g, esperado %g\n",T[k].s,T[k].m,cut,BUF(5)[0],BUF(5)[1],e);} }
     else if(cut<11||lado){ vo=(*(volatile uint32_t*)VOA-BUF0)/256; n=T[k].junta==1?(T[k].m>6?11:5):T[k].junta==2?8:T[k].fa; if((int)vo!=n){ok=0; fprintf(lg,"  s=%d m=%d corte %d: saida A no buffer %d, esperado %d\n",T[k].s,T[k].m,cut,(int)vo,n);} } }
   total++; certos+=ok; ruim+=!ok; }
  fprintf(lg,"s=%d m=%d %s\n",T[k].s,T[k].m,ruim?"ERRO":"ok"); fflush(lg); }
 fprintf(lg,"RESULTADO %d de %d\n",certos,total); fclose(lg); return 0; }
'''
log = os.path.join(work, 'log.txt').replace('\\', '/')
for a, b in (('SEGS', ',\n'.join(segs)), ('CASOS', lin), ('LOG', log), ('BUF0', '%#xu' % P['buf']), ('NFR', '%#xu' % P['n']), ('SPL', '%#xu' % P['split']), ('INP', '%#xu' % P['inp']),
             ('ENT', '%#xu' % P['ent']), ('VOA', '%#xu' % P['vo']), ('FN', '%#xu' % P['f']), ('PROC', '%#xu' % P['proc']), ('CLS', '%#xu' % P['cls']), ('MIX', '%#xu' % P['mix'])): C = C.replace(a, b)
open(os.path.join(work, 'r.c'), 'w').write(C)
r = subprocess.run([CCES + r'\cc21k.exe', '-proc', 'ADSP-SC589', '-si-revision', 'any', '-O', '-c99', '-char-size-8', 'r.c', '-o', 'r.dxe', '-T', R + '/tools/sim/harness.ldf'], cwd=work, capture_output=True, text=True)
if r.returncode: raise SystemExit(r.stdout + r.stderr)
if os.path.exists(log): os.remove(log)
subprocess.run([CCES + r'\CCES_runner.exe', '--target', 'ChipFactory Simulator', '--platform', 'ADSP-SC589 Functional-Sim', '--processor', 'ADSP-SC589', '-c', '1,RUN_AFTER_LOAD,' + os.path.abspath(os.path.join(work, 'r.dxe')), '--timeout', '100000'], cwd=work, capture_output=True, text=True)
print(open(log).read() if os.path.exists(log) else 'SEM LOG')
