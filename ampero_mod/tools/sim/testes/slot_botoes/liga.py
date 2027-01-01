# 1a ligada formata a flash; grava os .clo nos slots com o codigo do pedal; liga de novo e guarda a.snap
import sys,time,struct; sys.path.insert(0,sys.argv[1]); from lf import *
import emu_rapido as E
t=time.time(); monta(); W=str(R/'ampero_mod')
def sobe(e,lim=70):
    while not e.in_app_loop and not e.faults and time.time()-t<lim: e.step(300_000)
    an(e,4); print('laco',e.in_app_loop,e.faults,'tela',u8(e,0x200047F1),round(time.time()-t,1),flush=True)
f1=T/'virgem.flash'
if not f1.exists():
    e=novo(); sobe(e); f1.write_bytes(bytes(e.flash.data)); foto(e,'b0')
import os; os.chdir(W); sys.path.insert(0,W+'/tools'); a=sys.argv; sys.argv=['x']; import fs_sim as F; sys.argv=a
fl=bytearray(f1.read_bytes()); o=F.FS_BASE-0x60000000 if F.FS_BASE>=0x60000000 else F.FS_BASE; reg=bytearray(fl[o:o+F.FS_SIZE]); print(hex(F.FS_BASE),hex(o),reg[:16].hex())
p=F.Pedal(reg)
for s,n,arq in ((0,'T1meL1ne','T1meL1ne Botoes'),(1,'B1gSky','B1gSky Botoes'),(2,'VFX Gain','VFX Gain')):
    d=n.encode().ljust(20,b'\0')+struct.pack('<I',1)+open('efeitos/clo/%s.clo'%arq,'rb').read(); p.u.mem_write(0x20090000,d); print('grava',s,p.call(F.WRITE,5,s,0x20090000,8864),p.read(5,s,8864)==(8864,d))
fl[o:o+F.FS_SIZE]=p.flash; t=time.time()
e=novo(); e.flash.data[:]=fl; e.uc.mem_write(0x60000000,bytes(fl)); sobe(e); foto(e,'b1'); e.save_snapshot(T/'a.snap')
