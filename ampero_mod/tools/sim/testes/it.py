# prova: a interrupcao entregue com ITSTATE sujo derruba o emulador do mesmo jeito que a falha de 31/12?
import sys; sys.path.insert(0,sys.argv[1]); from lf import *; import unicorn.arm_const as A
print('XPSR salvo?',[n for n in dir(A) if n.endswith(('REG_XPSR','REG_CPSR'))])
for nome,it in (('limpo',None),('EQ 1 instr',0x08),('NE 1 instr',0x18),('EQ 2',0x04),('NE 2',0x14)):
    e=novo(T/'a.snap'); an(e,.4); u=e.uc
    if it is not None:
        v=u.reg_read(A.UC_ARM_REG_CPSR); w=(v&~0x0600FC00)|((it&3)<<25)|((it>>2)<<10)
        u.reg_write(A.UC_ARM_REG_CPSR,w); print(nome,hex(v),'->',hex(u.reg_read(A.UC_ARM_REG_CPSR)))
    try: e._deliver_irq(150)
    except Exception as x: print('exc',x)
    print(nome,'->',e.faults or 'sem falha',flush=True)
