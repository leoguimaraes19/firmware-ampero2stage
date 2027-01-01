import sys; sys.path.insert(0,sys.argv[1])
from ut import *; import ut
img,nome=sys.argv[2:4]; b=Path(T+'/'+img).read_bytes(); ut.ini(None,b); e=liga(T+'/'+img,T+'/emu',nome=nome,flash=Path(T+'/fB2.flash').read_bytes())
s=abre(e); ini=bloco(e,s); e.set_touch(110,159,True); roda(e,14); e.set_touch(110,159,False); roda(e,30); foto(e,'r'+nome)
if nome=='_C':
    e.set_touch(620,111,True); roda(e,14); e.set_touch(620,111,False); roda(e,35); foto(e,'r2'+nome); print('linhas',u8(e,P(e)+0x2b3),'abriu',bloco(e,s)[:2],bloco(e,s)[2][:2])
print(nome,'inicial',ini[:2],'faltas',e.faults)
