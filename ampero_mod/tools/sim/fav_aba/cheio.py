# 30 favoritos: rolagem, limites, lista cheia, apagar abre vaga
import sys; sys.path.insert(0,sys.argv[1])
from ut import *; import ut
import emu.mcu.rt1052_emu as M
b=Path(T+'/fav.bin').read_bytes(); ut.ini(None,b); e=liga(T+'/fav.bin',T+'/emu',nome='_B'); ok=[]
def c(n,v,x=''): ok.append(bool(v)); print('ok  ' if v else 'ERRO',n,x)
def chama(fn,*a):
    sv=list(e.uc.reg_read_batch(M._IRQ_SAVE_CORE_REGS)); e._in_irq=True
    for i,v in enumerate(a[:4]): e.uc.reg_write(66+i,v)
    e.uc.reg_write(10,M.IRQ_TRAP_ADDR|1); e.uc.emu_start(fn|1,M.IRQ_TRAP_ADDR,count=20_000_000); r=e.uc.reg_read(66); e._in_irq=False
    if sv[M._IRQ_CPSR_IDX]&(1<<5): sv[M._IRQ_PC_IDX]|=1
    e.uc.reg_write_batch(list(zip(M._IRQ_SAVE_CORE_REGS,sv))); return r
cats=json.load(open(T+'/cats_A_0.json')); [cats.update(json.load(open(T+'/cats_A_%d.json'%i))) for i in (6,13)]
BUF=0x81112BE8+0x8000  # area livre depois do codigo
s=abre(e); p=P(e); usados=[]
for n in range(1,31):
    if n==7: continue                       # buraco no meio
    cat,id_,par=cats[str((n-1)%18+1)]; r=bytearray(539); r[3]=cat; struct.pack_into('<I',r,4,id_); struct.pack_into('<25f',r,8,*par)
    e.uc.mem_write(BUF,bytes(r)); x=chama(0x10914,7,n,BUF,539); usados.append((cat,id_,par)); assert x==539,x
def lin(e,col,r,dep=26): e.set_touch(X[col],87+24+48*r,True); roda(e,14); e.set_touch(X[col],87+24+48*r,False); roda(e,dep)
lin(e,'e',1); foto(e,'v1'); c('29 linhas',u8(e,p+0x2b3)==29,u8(e,p+0x2b3))
lin(e,'m',1); foto(e,'v2'); c('salvou no buraco (30) e marcou a linha 7',u8(e,p+0x2b3)==30 and u8(e,p+0x36e)==7,(u8(e,p+0x2b3),u8(e,p+0x36e)))
w=bytes(e.flash.data); lin(e,'m',1); foto(e,'v3'); c('lista cheia: nao grava nada',bytes(e.flash.data)==w and u8(e,p+0x2b3)==30)
# knob: foco na direita, ultima linha
for i in range(6):
    if u8(e,p+0x2aa)==3: break
    e.post_ui_event(3,0,1,1); roda(e,5)
e.post_ui_event(2,0xd,3); roda(e,12)
cur=u8(e,p+0x36e)-1; cur=0 if cur<0 else cur
for _ in range(29-cur): e.post_ui_event(3,0,1,1); roda(e,2)
roda(e,15); foto(e,'v4'); e.post_ui_event(2,0xd,3); roda(e,30); foto(e,'v5'); c('knob abre o favorito 30',list(bloco(e,s))==usados[-1] or bloco(e,s)==tuple(usados[-1]),bloco(e,s)[:2])
# limite de DSP: tela cinza e recusa
a=bloco(e,s); velho=r32(e,p+0x368); e.uc.mem_write(p+0x368,struct.pack('<I',0)); lin(e,'m',0); e.uc.mem_write(p+0x368,struct.pack('<I',0)); foto(e,'v6')
lin(e,'d',2); foto(e,'v7'); c('sem DSP livre recusa',bloco(e,s)==a and not e.faults)
folha(e,['v%d'%i for i in range(1,8)],'cheio'); print('RESULTADO',sum(ok),'de',len(ok),e.faults)
