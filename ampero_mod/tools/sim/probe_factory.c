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


static int curpos;
static void patch(uint32_t sw, void *fn){ volatile uint16_t *p=(uint16_t*)(0x80A00000u+(sw-0x800000u)*2); uint32_t a=(uint32_t)fn;
  p[0]=0x063E; p[1]=(a>>16)&0xff; p[2]=a&0xffff; }
static int t0(void **i,const void *c){ printf("   inst=%p -> table 8061dc88 other index\n",(void*)i); fflush(stdout); return 0; }
static int x0(void **i,const void *c){ printf("   inst=%p -> table 8061dc88 entry 7\n",(void*)i); fflush(stdout); return 0; }
static int t1(void **i,const void *c){ printf("   inst=%p -> table 8061dd78 other index\n",(void*)i); fflush(stdout); return 0; }
static int x1(void **i,const void *c){ printf("   inst=%p -> table 8061dd78 entry 7\n",(void*)i); fflush(stdout); return 0; }
static int t2(void **i,const void *c){ printf("   inst=%p -> table 8061dfd0 other index\n",(void*)i); fflush(stdout); return 0; }
static int x2(void **i,const void *c){ printf("   inst=%p -> table 8061dfd0 entry 7\n",(void*)i); fflush(stdout); return 0; }
static int t3(void **i,const void *c){ printf("   inst=%p -> table 8061e078 other index\n",(void*)i); fflush(stdout); return 0; }
static int x3(void **i,const void *c){ printf("   inst=%p -> table 8061e078 entry 7\n",(void*)i); fflush(stdout); return 0; }
static int t4(void **i,const void *c){ printf("   inst=%p -> table 8061e258 other index\n",(void*)i); fflush(stdout); return 0; }
static int x4(void **i,const void *c){ printf("   inst=%p -> table 8061e258 entry 7\n",(void*)i); fflush(stdout); return 0; }
static int t5(void **i,const void *c){ printf("   inst=%p -> table 8061e6c0 other index\n",(void*)i); fflush(stdout); return 0; }
static int x5(void **i,const void *c){ printf("   inst=%p -> table 8061e6c0 entry 7\n",(void*)i); fflush(stdout); return 0; }
static int t6(void **i,const void *c){ printf("   inst=%p -> table 8061eb58 other index\n",(void*)i); fflush(stdout); return 0; }
static int x6(void **i,const void *c){ printf("   inst=%p -> table 8061eb58 entry 7\n",(void*)i); fflush(stdout); return 0; }
static int t7(void **i,const void *c){ printf("   inst=%p -> table 8061ee88 other index\n",(void*)i); fflush(stdout); return 0; }
static int x7(void **i,const void *c){ printf("   inst=%p -> table 8061ee88 entry 7\n",(void*)i); fflush(stdout); return 0; }
static int t8(void **i,const void *c){ printf("   inst=%p -> table 8061ef00 other index\n",(void*)i); fflush(stdout); return 0; }
static int x8(void **i,const void *c){ printf("   inst=%p -> table 8061ef00 entry 7\n",(void*)i); fflush(stdout); return 0; }
static int t9(void **i,const void *c){ printf("   inst=%p -> table 8061f068 other index\n",(void*)i); fflush(stdout); return 0; }
static int x9(void **i,const void *c){ printf("   inst=%p -> table 8061f068 entry 7\n",(void*)i); fflush(stdout); return 0; }
static int t10(void **i,const void *c){ printf("   inst=%p -> table 8061f1e8 other index\n",(void*)i); fflush(stdout); return 0; }
static int x10(void **i,const void *c){ printf("   inst=%p -> table 8061f1e8 entry 7\n",(void*)i); fflush(stdout); return 0; }
static int fA(void **i,const void *c){ printf("   inst=%p -> fixed 81B480\n",(void*)i); fflush(stdout); return 0; }
static int fB(void **i,const void *c){ printf("   inst=%p -> fixed 87CF04\n",(void*)i); fflush(stdout); return 0; }
int main(void){
  char path[256]; unsigned i; int pos,run,k;
  for(i=0;i<sizeof seg/sizeof seg[0];i++){ FILE *f; sprintf(path,DIR "%s.bin",seg[i].name);
    f=fopen(path,"rb"); if(!f){printf("open fail %s\n",path);return 1;} fread((void*)seg[i].addr,1,0x400000,f); fclose(f); }
  for(k=0;k<20;k++) ((void**)0x8061dc88)[k]=(void*)t0;
  ((void**)0x8061dc88)[7]=(void*)x0;
  for(k=0;k<20;k++) ((void**)0x8061dd78)[k]=(void*)t1;
  ((void**)0x8061dd78)[7]=(void*)x1;
  for(k=0;k<20;k++) ((void**)0x8061dfd0)[k]=(void*)t2;
  ((void**)0x8061dfd0)[7]=(void*)x2;
  for(k=0;k<20;k++) ((void**)0x8061e078)[k]=(void*)t3;
  ((void**)0x8061e078)[7]=(void*)x3;
  for(k=0;k<20;k++) ((void**)0x8061e258)[k]=(void*)t4;
  ((void**)0x8061e258)[7]=(void*)x4;
  for(k=0;k<20;k++) ((void**)0x8061e6c0)[k]=(void*)t5;
  ((void**)0x8061e6c0)[7]=(void*)x5;
  for(k=0;k<20;k++) ((void**)0x8061eb58)[k]=(void*)t6;
  ((void**)0x8061eb58)[7]=(void*)x6;
  for(k=0;k<20;k++) ((void**)0x8061ee88)[k]=(void*)t7;
  ((void**)0x8061ee88)[7]=(void*)x7;
  for(k=0;k<20;k++) ((void**)0x8061ef00)[k]=(void*)t8;
  ((void**)0x8061ef00)[7]=(void*)x8;
  for(k=0;k<20;k++) ((void**)0x8061f068)[k]=(void*)t9;
  ((void**)0x8061f068)[7]=(void*)x9;
  for(k=0;k<20;k++) ((void**)0x8061f1e8)[k]=(void*)t10;
  ((void**)0x8061f1e8)[7]=(void*)x10;
  patch(0x81b480,(void*)fA); patch(0x87cf04,(void*)fB);
  for(run=0;run<2;run++){
    memset((void*)0x25d4a0,0,12*0x14); for(pos=0;pos<12;pos++) *(uint32_t*)(0x25d4b0+pos*0x14)=1;
    for(pos=0;pos<12;pos++){ uint32_t *e=(uint32_t*)(0x25c724+pos*0x7c); memset(e,0,0x7c);
      ((uint16_t*)e)[0]=pos; ((uint16_t*)e)[1]=1;
      e[1]=(uint32_t)(run==0? pos-1 : (pos<7? pos+11 : -1)); e[2]=7; *(uint16_t*)((char*)e+0x76)=1; }
    for(pos=0;pos<12;pos++) printf("pos %d category %d\n",pos,(int)*(uint32_t*)(0x25c728+pos*0x7c));
    printf("calling factory loop, run %d\n",run); fflush(stdout);
    ((void(*)(void))0x8f0185)();
    printf("returned\n"); fflush(stdout);
  }
  return 0;
}
