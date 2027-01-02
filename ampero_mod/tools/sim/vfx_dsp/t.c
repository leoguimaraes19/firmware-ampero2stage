/* Roda no nucleo simulado: chama a fabrica de modulos do firmware com a mensagem de um preset (categoria e indice de cada posicao),
 * toca os modulos e guarda a saida. O programa do PC poe tudo na memoria e le a captura. */
#include <stdint.h>
#include "cfg.h"
#define CAP ((float*)0x86000000u)
#define INFO ((volatile uint32_t*)0x87F00000u)
#define KN ((const float*)0x87E00000u)
#define FILES ((const uint8_t*)0x87000000u)
#define M(pos) ((uint32_t*)(MB+(pos)*0x14))
#define E(pos) ((uint32_t*)(EB+(pos)*0x7c))
static const uint32_t CATS[13]={1,CATLIST}, IDX[13]={1,IDXLIST};
static uint32_t brk_=0x84000000u; static int na=1,nf=1;
static void *my_malloc(int n){ uint32_t i,p=brk_; for(i=0;i<(uint32_t)(n+3)/4;i++)((uint32_t*)p)[i]=0; brk_+=(n+63)&~63; na++; return (void*)p; }
static void my_free(void *p){ if(p) nf++; }
static void patch(uint32_t sw, uint32_t a){ volatile uint16_t *p=(volatile uint16_t*)(0x80A00000u+(sw-0x800000u)*2); p[0]=0x063E; p[1]=(a>>16)&0xff; p[2]=a&0xffff; }
static void fabrica(int n){ int pos,i; for(pos=0;pos<12;pos++){ uint32_t *e=E(pos); for(i=0;i<31;i++)e[i]=0;
  ((uint16_t*)e)[0]=pos; ((uint16_t*)e)[1]=1; e[1]=pos<n?CATS[pos+1]:0xffffffffu; e[2]=pos<n?IDX[pos+1]:0; *(uint16_t*)((char*)e+0x76)=NUCLEO; M(pos)[4]=1; }
  ((void(*)(void))FAB)(); }
static float audio[64]={1}, knob[25]={1}; static uint32_t desc[16]={1}, status[16]={1}; static int beat=500;
int main(void){ int b,p,i,n; float *cap=CAP;
  INFO[0]=1; patch(MALLOC,(uint32_t)my_malloc); patch(FREE,(uint32_t)my_free);
  for(i=0;i<60;i++)((uint32_t*)MB)[i]=0;
  for(p=0;p<NP;p++) for(i=0;i<2210;i++)((uint32_t*)(TAB+p*0x6288))[i]=((const uint32_t*)(FILES+p*8840))[i];
  INFO[0]=2; fabrica(0); na=nf=0; INFO[0]=3; fabrica(NP); INFO[0]=4; INFO[1]=na;
  for(p=0;p<NP;p++){ INFO[8+2*p]=M(p)[0]; INFO[9+2*p]=M(p)[3]; }
  for(b=0;b<NB;b++) for(p=0;p<NP;p++){ INFO[2]=b; INFO[3]=p;
    for(i=0;i<12;i++)knob[i]=KN[p*12+i]; for(i=0;i<16;i++)desc[i]=0;
    desc[0]=(uint32_t)audio; desc[1]=desc[2]=32; desc[3]=44100; desc[4]=(uint32_t)knob; desc[5]=b<NB-2; desc[6]=(uint32_t)&beat; desc[9]=(uint32_t)status;
    for(n=0;n<64;n++) audio[n]=0.001f*(float)(n+1)+0.002f*(float)b;
    INFO[4]=1+p; ((void(*)(void*,uint32_t*))M(p)[3])((void*)M(p)[0],desc); INFO[4]=0;
    for(n=0;n<64;n++) *cap++=audio[n]; }
  INFO[0]=5; fabrica(0); INFO[5]=na; INFO[6]=nf; INFO[0]=6;
  for(;;) asm volatile("IDLE;"); return 0; }
