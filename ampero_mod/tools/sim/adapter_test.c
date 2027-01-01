#include <stdio.h>
#include <stdint.h>
int vfx_create(void **out, const void *config);
void vfx_process(void *instance, void *const *desc);
void vfx_destroy(void *instance);
static float buf[64], params[25];
int main(void){
  void *inst=0, *desc[16]={0}; int b,i;
  desc[0]=buf; desc[3]=(void*)44100; desc[4]=params; desc[5]=(void*)1;   /* [8] is null in the factory descriptor */
  printf("rc=%d\n", vfx_create(&inst,0));
  if(!inst) return 1;
  for(b=0;b<4;b++){
    params[0] = (b<2)? 50.0f : 75.0f;   /* panel knob 0..100 -> -6 dB, +3 dB */
    for(i=0;i<64;i++) buf[i] = 0.001f*(i+1) + 0.01f*b;
    vfx_process(inst,desc);
    printf("B");
    for(i=0;i<64;i++){ union{float f;uint32_t u;}x; x.f=buf[i]; printf(" %08lx",(unsigned long)x.u); }
    printf("\n");
  }
  vfx_destroy(inst); puts("done"); return 0;
}
