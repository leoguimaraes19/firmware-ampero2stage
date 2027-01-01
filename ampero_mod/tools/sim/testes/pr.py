# religa com a flash salva e confere. uso: pr.py <pasta> <split> <mixer>
import sys,time; sys.path.insert(0,sys.argv[1]); from lf import *; import emu_rapido as E
s_,m_=int(sys.argv[2]),int(sys.argv[3]); e=novo(); d=(T/('ps%d_%d.flash'%(s_,m_))).read_bytes(); e.flash.data[:]=d; e.uc.mem_write(E.M.FLASH_AHB_BASE,d); t=time.time()
while time.time()-t<100:
    e.step(5_000_000)
    if e.faults or (e.in_app_loop and e.periph.gt911_read_count>=120): break
m=struct.unpack('<bb',bytes(e.uc.mem_read(0x20008EC4,2))); print('religado',e.in_app_loop,m,e.faults,'ok' if m==(s_,m_) else 'ERRO')
