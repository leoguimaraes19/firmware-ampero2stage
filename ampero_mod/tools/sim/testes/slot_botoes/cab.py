import sys; sys.path.insert(0,sys.argv[1]); from lf import *
from unicorn import UC_HOOK_CODE
ok=[]; ns=[]
def ck(n,c,*x): ok.append(bool(c)); print('ok  ' if c else 'ERRO',n,*x,flush=True)
def f(n): foto(e,n); ns.append(n)
def ks(i,d,n=1):
    for _ in range(n): e.post_ui_event(3,i,d,1); an(e,.3)
V=lambda s=9:bloco(e,s)[2][:9]
def liga_tx(e):
    tx=[]
    def d(uc,*_): c,p,n=(uc.reg_read(r)&0xffffffff for r in(66,67,68)); tx.append((c,bytes(uc.mem_read(p,min(n,4096)))))
    e.uc.hook_add(UC_HOOK_CODE,d,None,0x5300,0x5300); return tx
def fim(n): folha(ns,n,600); print('RESULTADO',all(ok),len(ok),e.faults)
