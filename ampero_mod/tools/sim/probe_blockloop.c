#include <stdio.h>
#include <stdint.h>
#include <string.h>
static const struct { uint32_t addr; const char *name; } seg[] = {
 {0x20010000,"20010000"},{0x28240000,"28240000"},{0x282403F0,"282403F0"},{0x2825DDE4,"2825DDE4"},
 {0x282C0000,"282C0000"},{0x282C2804,"282C2804"},{0x28300000,"28300000"},
 {0x80600000,"80600000"},{0x8072D340,"8072D340"},{0x80A00000,"80A00000"}};
#ifndef DIR
#define DIR "dsp/stream0_sigAC/"      /* rode a partir de ampero_mod/, ou defina DIR com o caminho completo */
#endif

static int calls;
static void probe(void *inst, uint32_t *desc, uint32_t r12){
  int i; if(calls++>=4) return;
  printf("PROBE inst=%p desc=%p r12=%08lx\n",inst,(void*)desc,(unsigned long)r12);
  for(i=0;i<14;i++) printf("  desc[%d]=%08lx\n",i,(unsigned long)desc[i]);
  if(desc[4]>=0x240000 && desc[4]<0x90000000){ uint32_t *p=(uint32_t*)desc[4];
    for(i=0;i<8;i++) printf("  *desc4[%d]=%08lx\n",i,(unsigned long)p[i]); }
  if(desc[8]>=0x240000 && desc[8]<0x90000000) printf("  *desc8=%08lx\n",(unsigned long)*(uint32_t*)desc[8]);
  fflush(stdout);
}

static int ncall, ret0b54=0;
static void patch(uint32_t sw, void *fn){ volatile uint16_t *p=(uint16_t*)(0x80A00000u+(sw-0x800000u)*2); uint32_t a=(uint32_t)fn;
  p[0]=0x063E; p[1]=(a>>16)&0xff; p[2]=a&0xffff; }
#define STUB(n,ret) static int s_##n(int a,int b,int c){ if(ncall++<40){ printf("  call " #n "(%x,%x,%x)\n",a,b,c); fflush(stdout);} return ret; }
STUB(0b54,ret0b54) STUB(23fc,0) STUB(0d6e,0) STUB(0479,0) STUB(014a,0) STUB(06d9,0) STUB(29dc,0) STUB(2b7d,0) STUB(2d04,0) STUB(e987d,0)
int main(void){
  char path[256]; unsigned i; int pos;
  for(i=0;i<sizeof seg/sizeof seg[0];i++){ FILE *f; sprintf(path,DIR "%s.bin",seg[i].name);
    f=fopen(path,"rb"); if(!f){printf("open fail %s\n",path);return 1;} fread((void*)seg[i].addr,1,0x400000,f); fclose(f); }
  printf("loaded\n"); fflush(stdout);
  printf("state ptr=%08lx [38]=%08lx\n",(unsigned long)*(uint32_t*)0x8061f290,(unsigned long)*(uint32_t*)0x20000038);
  for(pos=0;pos<12;pos++){
    uint32_t *m=(uint32_t*)(0x25d4a0+pos*0x14), *e=(uint32_t*)(0x25c724+pos*0x7c); int k;
    for(k=0;k<31;k++) e[k]=0xE0000000u|(pos<<8)|k;
    *(uint16_t*)((char*)e+0x76)=1;
    m[0]=0x1234000u+pos; m[1]=0; m[2]=0; m[3]=(uint32_t)probe; m[4]=0;
  }
  *(uint32_t*)0x2c4c7c=32;
  patch(0x8f0b54,(void*)s_0b54); patch(0x8f23fc,(void*)s_23fc); patch(0x8f0d6e,(void*)s_0d6e); patch(0x8f0479,(void*)s_0479);
  patch(0x8f014a,(void*)s_014a); patch(0x8f06d9,(void*)s_06d9); patch(0x8f29dc,(void*)s_29dc); patch(0x8f2b7d,(void*)s_2b7d);
  patch(0x8f2d04,(void*)s_2d04); patch(0x8e987d,(void*)s_e987d);
  printf("calling block loop\n"); fflush(stdout);
  ((void(*)(void))0x8f3036)();
  printf("returned calls=%d\n",calls);
  return 0;
}
