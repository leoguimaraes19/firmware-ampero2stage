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
typedef void *(*create_t)(int);
#include <stdlib.h>
typedef int (*create2_t)(void**,float*);
typedef void (*proc_t)(void*,float*,float*);
static uint32_t brk_=0x84000000u;
static void *arena(int n){ void *p=(void*)brk_; memset(p,0,n); brk_+=(n+63)&~63; return p; }
static void *my_malloc(int n){ void *p=arena(n); printf("  malloc(0x%x) -> %p\n",n,p); fflush(stdout); return p; }
static void *my_hmalloc(int h,int n){ void *p=arena(n); printf("  heap_malloc(%d,0x%x) -> %p\n",h,n,p); fflush(stdout); return p; }
static void my_free(void *p){ }
/* SHARC+ direct absolute jump (48 bit) written over a factory routine */
static void patch(uint32_t sw, void *fn){
  volatile uint16_t *p=(uint16_t*)(0x80A00000u+(sw-0x800000u)*2);
  uint32_t a=(uint32_t)fn;
  p[0]=0x063E; p[1]=(a>>16)&0xff; p[2]=a&0xffff;
}
static float cfg[256], params[64], buf[256], dry[256], shadow[256];
static void run(int blk){
  int i; for(i=0;i<256;i++) buf[i]= (i<64)? ((i&1)? -0.125f : 0.25f) : 0.0f;
  memcpy(shadow,buf,sizeof buf);
}
int main(void){
  char path[256]; unsigned i;
  for(i=0;i<sizeof seg/sizeof seg[0];i++){
    FILE *f; size_t n;
    sprintf(path,DIR "%s.bin",seg[i].name);
    f=fopen(path,"rb"); if(!f){printf("open fail %s\n",path);return 1;}
    n=fread((void*)seg[i].addr,1,0x400000,f); fclose(f);
    printf("loaded %s %u\n",seg[i].name,(unsigned)n); fflush(stdout);
  }

  patch(0x8F70C0,(void*)my_malloc);
  patch(0x8F6BF8,(void*)my_hmalloc);
  patch(0x8F6A2A,(void*)my_free);
  printf("frames global 0x2c4c7c = %d\n",*(int*)0x2c4c7c);
  if(*(int*)0x2c4c7c==0) *(int*)0x2c4c7c=32;
  for(i=0;i<256;i++){cfg[i]=0;} *(float**)&cfg[1]=cfg+16;
  for(i=0;i<64;i++) params[i]=50.0f;
  printf("calling category-8 create\n"); fflush(stdout);
  { void *inst=0; int rc=((create2_t)0x87CF04)(&inst,cfg); int b,j,changed;
    printf("rc=%d\n",rc);
    printf("create returned %p\n",inst); fflush(stdout);
    if(!inst) return 0;
    { static float bufs[16][256], ref[16][256]; static uint32_t desc[32]; static uint32_t fmt, status[16];
      int k,n;
      fmt = 32u | (2u<<8);
      for(k=0;k<16;k++) desc[k]=(uint32_t)bufs[k];
      desc[4]=(uint32_t)params; desc[8]=(uint32_t)&fmt; desc[9]=(uint32_t)status;
      for(b=0;b<8;b++){
        for(k=0;k<16;k++) for(n=0;n<256;n++) bufs[k][n]=(n<64)? 0.1f*(k+1)+0.001f*n : 0.0f;
        memcpy(ref,bufs,sizeof bufs);
        ((proc_t)0x87D15D)(inst,(float*)desc,buf);
        printf("block %d: status0=%g",b,*(float*)status);
        for(k=0;k<16;k++){ int c=0,first=-1,last=-1; for(n=0;n<256;n++) if(bufs[k][n]!=ref[k][n]){c++; if(first<0)first=n; last=n;}
          if(c) printf(" | buf%d changed=%d [%d..%d] v0=%g v1=%g",k,c,first,last,bufs[k][first],bufs[k][first+1]); }
        printf("\n"); fflush(stdout);
      }
    }
  }
  return 0;
}
