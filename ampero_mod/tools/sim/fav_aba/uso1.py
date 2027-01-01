# salvar, abrir, apagar; area de copia intacta
import sys; sys.path.insert(0,sys.argv[1])
from ut import *; import ut
TQ=14
def lin(e,col,r,dep=26):
    e.set_touch(X[col],87+24+48*r,True); roda(e,TQ); e.set_touch(X[col],87+24+48*r,False); roda(e,min(dep,34))
b=Path(T+'/fav.bin').read_bytes(); ut.ini(None,b); e=liga(T+'/fav.bin',T+'/emu',nome='_B')
CL=0x20010C20; ok=[]
def c(n,v,x=''): ok.append(bool(v)); print('ok  ' if v else 'ERRO',n,x)
s=abre(e); print('slot',s,bloco(e,s)[:2])
pad=bytes((i*7+3)&255 for i in range(539)); e.uc.mem_write(CL,pad); av=u8(e,0x20010988+646)
lin(e,'e',4); r=bloco(e,s); c('toque na linha WAH abre WAH',r[0]==2,r[:2])
e.post_ui_event(3,1,1,9); roda(e,40); e.post_ui_event(3,2,0,14); roda(e,60); A=bloco(e,s); c('botoes mudaram',A[2]!=r[2],(r[2][:4],A[2][:4]))
w0=bytes(e.flash.data); lin(e,'e',1); c('abrir Favorites nao muda o efeito',bloco(e,s)==A)
lin(e,'m',1,90); foto(e,'u1'); c('salvar nao muda o efeito',bloco(e,s)==A); c('gravou na flash',bytes(e.flash.data)!=w0)
c('copia do usuario intacta',bytes(e.uc.mem_read(CL,539))==pad and u8(e,0x20010988+646)==av)
lin(e,'e',3); D=bloco(e,s); c('sai do Favorites para FREQ',D[0]==1 and u8(e,P(e)+0x35f)==0,D[:2])
lin(e,'e',1); lin(e,'m',1,90); foto(e,'u2')
lin(e,'d',0,90); c('abre favorito 1 com os ajustes',bloco(e,s)==A,bloco(e,s)[:2]); foto(e,'u3')
foto(e,'u3b'); print('faltas',e.faults); print('RESULTADO',sum(ok),'de',len(ok))
