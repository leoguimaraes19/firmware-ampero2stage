import sys; sys.path.insert(0,sys.argv[1]); from lf import *
from unicorn import UC_HOOK_CODE; import unicorn.arm_const as A,time
e=novo(T/'cad.snap'); u=e.uc; c={}; lr={}
for n,a in (('total',0x80E22138),('leflash',0x105A0),('laco',None)):
    if a:
        def h(uc,ad,sz,_,n=n): c[n]=c.get(n,0)+1; k=(n,hex(uc.reg_read(A.UC_ARM_REG_LR))); lr[k]=lr.get(k,0)+1
        u.hook_add(UC_HOOK_CODE,h,None,a,a)
an(e,.5); c.clear(); lr.clear(); t=time.time(); an(e,2); print(c,round(time.time()-t,2),'s'); print(sorted(lr.items(),key=lambda x:-x[1])[:12])
