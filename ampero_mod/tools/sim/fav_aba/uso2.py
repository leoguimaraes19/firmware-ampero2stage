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
A=bloco(e,s); print(A[:2]); lin(e,'e',1); lin(e,'m',1); lin(e,'e',3); D=bloco(e,s); lin(e,'e',1); lin(e,'m',1); lin(e,'d',0); foto(e,'u3c'); c('abre favorito 1',bloco(e,s)==A); c('dois salvos',A!=D)
lin(e,'d',1,90); c('abre favorito 2',bloco(e,s)==D)
lin(e,'m',2); foto(e,'u4'); lin(e,'d',0,90); foto(e,'u5'); c('apagar nao muda o efeito',bloco(e,s)==D and u8(e,P(e)+0x35f)==1)
lin(e,'d',0,90); c('linha 1 agora e o antigo 2',bloco(e,s)==D)
lin(e,'d',3); lin(e,'d',1); c('toque em area vazia nao faz nada',bloco(e,s)==D)
e.post_ui_event(3,1,1,5); roda(e,20); D=bloco(e,s); lin(e,'e',3); c('categoria do efeito atual so sai do Favorites',bloco(e,s)==D and u8(e,P(e)+0x35f)==0)
lin(e,'e',1); lin(e,'e',0,90); foto(e,'u6'); c('None apaga o modulo',bloco(e,s)[0]==-1)
lin(e,'e',1); lin(e,'m',1,90); foto(e,'u7'); lin(e,'d',0,90); c('favorito em posicao vazia',bloco(e,s)[:2]==D[:2])
c('copia do usuario intacta no fim',bytes(e.uc.mem_read(CL,539))==pad and u8(e,0x20010988+646)==av)
e.set_touch(48,40,True); roda(e,40); e.set_touch(48,40,False); roda(e,80); foto(e,'u8'); print('faltas',e.faults)
Path(T+'/fB2.flash').write_bytes(bytes(e.flash.data)); folha(e,['u%d'%i for i in range(4,9)],'uso'); print('RESULTADO',sum(ok),'de',len(ok))
