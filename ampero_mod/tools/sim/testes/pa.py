# tela Split At / Parallel. uso: pa.py <pasta> <grupo>
from sys import argv; exec(open(argv[1]+'/li3.py').read().split("if K=='A':")[0])
CX=lambda i:40+120*i+60
def ks(i,d,n=1,s=.35):   # d: 1 aumenta, 0 diminui
    for _ in range(n): e.post_ui_event(3,i,d,1); an(e,s)
def desenho(nome,l):
    for s,p in l: ini(11 if s==6 else s,16+p); f('%d_%d'%(s,p))
    folha(ns,'V'+nome,800)
if K=='1': desenho('P1',((0,6),(4,1),(2,3)))
if K=='2': desenho('P2',((6,2),(8,1),(10,1)))
if K=='3': desenho('P3',((0,1),(3,2),(6,3)))
def nos(): q(e,688,128,1.5)
def cv(n,*m): ck(n,modo()==m,modo())
if K=='4':
    ini(6); nos(); ck('no Split aberto',r32(e,C+0x3f4)==0x812 and u8(e,C+0x3fc)==2); f('s0')
    ks(2,1); cv('Parallel 0->1',4,17); f('s1'); ks(2,1,3); cv('Parallel 4',4,20); ks(2,1); cv('limite de Parallel',4,20); f('s2')
    ks(1,1); cv('Split At 5 reduz Parallel',5,19); ks(1,1); cv('Split At 6 = 11',11,19); f('s3'); ks(1,0,6); cv('Split At 0',0,19); ks(1,0); cv('nao passa de 0',0,19); ks(2,1,4); cv('0/6',0,22); f('s4')
    ks(2,0,6); cv('Parallel 0 = serie',6,-1); f('s5'); folha(ns,'VP4',700)
if K=='5':
    ini(4,17); q(e,456,147,1.5); ck('no Split',r32(e,C+0x3f4)==0x812); print(hex(r32(e,C+0x3f4))); f('t0')
    ks(3,1); cv('Saidas A e B',4,-1); f('t1'); ks(1,1); cv('Dupla 5',5,-1); ks(3,0); cv('volta a uma saida',5,19); f('t2')
    q(e,CX(1)+30,430,.8); cv('toque direita no Parallel (ja no maximo)',5,19); q(e,CX(1)-30,430,.8); cv('toque esquerda no Parallel',5,18); q(e,CX(0)-30,430,.8); cv('toque esquerda no Split At',4,18)
    e.set_touch(CX(1),430,True); an(e,.3)
    for i in range(1,9): e.set_touch(CX(1)+12*i,430,True); an(e,.12)
    e.set_touch(CX(1)+96,430,False); an(e,.6); print('arraste',modo()); ck('arraste aumenta',modo()[1]>18,modo())
    m=modo(); q(e,CX(3),430,.8); f('t3'); cv('toque no cartao da fabrica',*m); ks(1,1); cv('knobs na fabrica',*m); f('t4'); q(e,CX(0),430,.8); cv('volta sem mudar',*m); ks(1,0); cv('knobs de volta',m[0]-1,m[1]); f('t5'); folha(ns,'VP5',700)
GX=lambda s,p:(54+s*95+22,54+s*95+48+p*95+15)   # so para t=6 (s+p<=6)
if K=='6':   # arrastar os nos
    ini(4,17); arr(456,147,GX(2,1)[0],147,meio='u0'); cv('Split arrastado para 2',2,17); f('u1')
    x=GX(2,1)[1]; arr(x,147,GX(2,3)[1],147,meio='u2'); cv('Mix arrastado para 3',2,19); f('u3')
    q(e,GX(2,3)[1],147,1.5); print('Mix aberto',hex(r32(e,C+0x3f4)),modo()); f('u4'); folha(ns,'VP6',700)
if K=='7':   # no movido pelo botao de girar, e os 12 blocos no lugar certo
    ini(4,17); q(e,456,147,1.5); o=ordem()
    e.set_touch(456,147,True); an(e,1.4); e.set_touch(456,147,False); an(e,.8); print('modo',u8(e,C+0x3fc),hex(r32(e,C+0x430)),modo())
    for i in range(3): ks(0,0)
    f('v0'); print(u8(e,C+0x3fc),modo()); b(e,0,.8); print('solta',u8(e,C+0x3fc),modo()); f('v1')
if K in 'ABC':  # toque em cada posicao
    s_,p_={'A':(4,1),'B':(0,6),'C':(8,1)}[K]; ini(s_,16+p_)
    from pathlib import Path
    ids=[r32(e,0x812680D8+4*i) for i in range(12)]; o=ordem()
    P_={'A':[(98+95*i,147) for i in range(4)]+[(434+48+43,114),(525,178),(434+48+95+36+43,147)]+[(98+101*i,263) for i in range(5)],
        'B':[(54+48+i*95+43,128) for i in range(6)]+[(145+i*95,262) for i in range(6)],
        'C':[(98+101*i,128) for i in range(6)]+[(98+95*i,244) for i in range(2)]}[K]
    if K=='C': P_+=[(54+190+48+43,212),(335,277),(54+190+48+95+36+43,244),(561,244)]
    for i,(x,y) in enumerate(P_):
        q(e,x,y,.9)
        if u8(e,0x200047F1)!=3: print('tela',u8(e,0x200047F1),i); break
        ck('posicao %d'%(i+1),sel()==o[i],sel(),o[i])
    f('w')
print(K,'RESULTADO',ok,e.faults)
