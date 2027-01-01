import sys; sys.path.insert(0,sys.argv[1]); from lf import *; K=sys.argv[2]; ok=[0,0]; ns=[]
def ck(n,c,*x): ok[0]+=bool(c); ok[1]+=1; print(K,'ok  ' if c else 'ERRO',n,*x,flush=True)
def f(n): foto(e,'M'+K+n); ns.append('M'+K+n)
PR=0x20006570
def ini(a,m=-1):
    global e,C
    e=novo(T/'a.snap'); an(e,.4); e.uc.mem_write(0x20008EC4,struct.pack('<bb',a,m)); b(e,7,2.2); C=r32(e,0x81268010)
modo=lambda:struct.unpack('<bb',e.uc.mem_read(0x20008EC4,2)); sel=lambda:struct.unpack('<h',e.uc.mem_read(C+0x358,2))[0]
lig=lambda s:u8(e,PR+0x272C+s); ordem=lambda:list(e.uc.mem_read(C+0x2EA,12))
def arr(x0,y0,x1,y1,n=10,meio=None):
    e.set_touch(x0,y0,True); an(e,1.3)
    for i in range(n+1): e.set_touch(x0+(x1-x0)*i//n,y0+(y1-y0)*i//n,True); an(e,.12)
    an(e,.4)
    if meio: f(meio)
    e.set_touch(x1,y1,False); an(e,1.5)

NX={7:157,8:258,9:359,10:460}
def geo(k):
    na,nb=(13-k)//2,(12-k)//2; xb=54+(k-6)*101+56; pl=(712-xb)//na
    P=[(100+i%6*101,128 if i<6 else 244) for i in range(k)]+[(xb+i*pl+pl//2-4,212) for i in range(na)]+[(xb+i*pl+pl//2-4,277) for i in range(nb)]
    return P
if K=='A':
    ini(2); at=(250,195)
    for alvo,x,y in ((8,258,244),(7,157,244),(10,460,244),(9,359,244),(6,700,244),(8,258,244),(0,500,195),(9,359,244),(3,303,195)):
        a=modo(); arr(at[0],at[1],x,y,meio='m8' if alvo==8 and at[0]==250 else None); ck('Split para %d'%alvo,modo()==(alvo,-1),a,modo()); f(str(alvo)); at=(688,128) if alvo==6 else (x,y)
        if alvo==0: at=(X:=54+6*(604//9)+24,195)
        if alvo==3: pass
if K in 'BCD':
    k={'B':8,'C':10,'D':7}[K]; ini(k); f('0'); P_=geo(k); o=ordem()
    for i,(x,y) in enumerate(P_):
        q(e,x,y,1.0)
        if u8(e,0x200047F1)!=3: print('saiu para tela',u8(e,0x200047F1),'no',i); break
        ck('posicao %d'%(i+1),sel()==o[i],sel(),o[i])
    f('1')
if K=='E':
    ini(8); P_=geo(8); cheios=[i for i,s in enumerate(ordem()) if u8(e,EST+0xb8d+s)!=255]; print('cheios',cheios,ordem())
    q(e,*P_[1]); s=sel(); v=lig(s); q(e,*P_[1]); ck('2o toque alterna',lig(s)!=v); q(e,*P_[1]); f('0')
    o=ordem(); arr(*P_[1],*P_[8]); print('arraste direto',modo(),o==ordem())
    e.set_touch(*P_[1],True); an(e,1.3); e.set_touch(*P_[1],False); an(e,1); f('1'); print('popup',u8(e,C+0x468),u8(e,C+0x3fc))
if K=='F':
    for k in (8,10): 
        ini(k); q(e,759,212,1.5); f('a%d'%k); ck('OUT A',r32(e,C+0x3f4)==0x810,hex(r32(e,C+0x3f4))); q(e,759,277,1.5); ck('OUT B',r32(e,C+0x3f4)==0x811,hex(r32(e,C+0x3f4))); f('b%d'%k)
        q(e,NX[k],244,1.5); ck('Split',r32(e,C+0x3f4)==0x812,hex(r32(e,C+0x3f4))); f('s%d'%k)
def lg(x,y): e.set_touch(x,y,True); an(e,1.5); e.set_touch(x,y,False); an(e,.8)
if K=='G':
    ini(8); P_=geo(8); o=ordem(); x,y=P_[2]; lg(x,y); f('0'); q(e,x+(140 if x<560 else -60),y+55); f('1'); m=u8(e,C+0x3fc); print('modo',m); q(e,*P_[10]); f('2'); ck('Mover p/ cadeia B',ordem()!=o,o,ordem())
    ini(8); o=ordem(); lg(x,y); q(e,x+140,y+117); print('modo',u8(e,C+0x3fc)); q(e,*P_[8]); f('3'); ck('Trocar com a A',ordem()!=o,o,ordem())
if K=='H':
    ini(6); 
    arr(688,128,258,244); ck('serie -> 8',modo()==(8,-1),modo()); q(e,759,277,1.5); f('0')
    for _ in range(3): e.post_ui_event(3,1,0,1); an(e,.4)
    f('1'); q(e,258,244,1.2); arr(258,244,460,244); ck('8 -> 10',modo()==(10,-1),modo()); f('2')
if K=='I':      # cena 2: blocos na mesma arrumacao, e pilha
    ini(8); q(e,771,36,1.5); q(e,240,290,1.2); q(e,130,378,1.8); f('0'); x,y=geo(8)[7]; q(e,x,y); a=e.uc.mem_read(PR+0x272C,28); q(e,x,y); b_=e.uc.mem_read(PR+0x272C,28); ck('2o toque na cena 2',a!=b_); f('1')
print(K,'RESULTADO',ok,e.faults); folha(ns,'VM'+K,600)
