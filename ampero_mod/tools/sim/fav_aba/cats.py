import sys; sys.path.insert(0,sys.argv[1])
from ut import *; import ut, json
img,nome,d,ini_,fim=sys.argv[2],sys.argv[3],int(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]); b=Path(T+'/'+img).read_bytes(); ut.ini(None,b); e=liga(T+'/'+img,T+'/emu',nome=nome)
t=time.time(); s=abre(e); p=P(e); out={}
def espera(f,m=60):
    for i in range(0,m,3):
        roda(e,3)
        if f(): return
def press(v): e.post_ui_event(2,0xd,3); espera(lambda: u8(e,p+0x2a8)==v)
for i in range(12):
    if u8(e,p+0x2aa)==1: break
    e.post_ui_event(3,0,int(u8(e,p+0x2aa)<1) if i<3 else 0,1); roda(e,6)
print('foco',u8(e,p+0x2aa),time.time()-t,flush=True)
def escolhendo():
    if not u8(e,p+0x2a8): e.post_ui_event(2,0xd,3); espera(lambda: u8(e,p+0x2a8)==1)
def vai(sent,n):
    for _ in range(n): e.post_ui_event(3,0,sent,1); roda(e,3)
escolhendo()
import collections
vai(0,1+d)
vai(1,ini_+(d if ini_>=1 else 0))
for cat in range(ini_,fim):          # 0 = None, n = categoria n-1
    if cat>ini_:
        escolhendo(); vai(1,2 if (d and cat==1) else 1)
    antes=bloco(e,s); e.post_ui_event(2,0xd,3); espera(lambda: bloco(e,s)!=antes,45); roda(e,8)
    out[cat]=bloco(e,s); 
    if cat in (0,6,12,18): foto(e,'c%s%d'%(nome,cat))
json.dump(out,open(T+'/cats%s_%d.json'%(nome,ini_),'w')); print(nome,[(k,v[0],v[1]) for k,v in out.items()],e.faults,round(time.time()-t))
