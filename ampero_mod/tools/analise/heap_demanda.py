"""Mede o heap de um nucleo. uso: IMAGEM=<image.bin> python -I tools/analise/heap_demanda.py 1"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from heap import run
C = r'''
int main(void){
  void *(*m)(unsigned)=(void*(*)(unsigned))0x8f70c0;
  void *(*hm)(int,unsigned)=(void*(*)(int,unsigned))0x8f6bf8;
  int h; if(!load()) return 1;
  ((void(*)(void))0x8f6c66)();
  printf("heaps %d, default id %d\n",*(int*)0x2c95f0,*(int*)0x2c8cf8);
  for(h=-1;h<6;h++){
    unsigned step=16u<<20, total=0; int n=0; uint32_t lo=0xffffffffu, hi=0;
    while(step>=256){ uint32_t p=(uint32_t)(h<0? m(step) : hm(h,step));
      if(p){ total+=step; if(p<lo)lo=p; if(p+step>hi)hi=p+step; if(++n>2000) break; } else step>>=1; }
    printf("heap %d (-1 = malloc): %u bytes in %d blocks, %08lx..%08lx\n",h,total,n,(unsigned long)lo,(unsigned long)hi);
  }
  return 0;
}'''
run('c%s' % sys.argv[1], C, int(sys.argv[1]))
