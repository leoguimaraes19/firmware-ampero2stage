import sys; par=int(sys.argv[2])
exec(open(sys.argv[1]+'/cab.py').read())
V=lambda s=9:bloco(e,s)[2][:12]; X=[100,220,340,460,580,700]; N=['Type A','Time A','Sync A','Type B','Time B','Sync B','Mix A','Fbk A','Tone','Mix B','Fbk B','Mod']
def toca(i): q(e,X[i%6],400 if i<6 else 452,1)
def grupo():
    a=V(); ks(1,1); d=V(); ks(1,0); m=[i for i in range(12) if a[i]!=d[i]]; return m[0] if m else None
def caso(seq):
    global e
    e=novo(T/'cad.snap'); an(e,.3); r=[]
    for i in seq: toca(i); v=V(); r.append((N[i],'grupo '+str((lambda g: 'nenhum' if g is None else N[g])(grupo())),'sync',v[2],v[5]))
    print(' | '.join('%s: %s %s %d%d'%x for x in r),flush=True)
L=[(0,3,0),(1,4,1),(2,5,2),(5,2,5),(5,5),(2,2),(4,5),(1,2,4,5),(5,1,4),(3,5,0,2),(2,8),(8,2),(6,0),(7,1),(9,3),(11,5)]
if par==0:
    for s in ((2,5,2),(5,5),(4,5),(5,1,4)): caso(s)
else:
    for s in ((2,8),(6,1),(9,4),(1,5),(2,4)): caso(s)
    for n,s in (('p1',(0,)),('p2',(0,0)),('p3',(3,)),('p4',(1,1))):
        e=novo(T/'cad.snap'); an(e,.3); [toca(i) for i in s]; f(n); print(n,[N[i] for i in s],'tela',u8(e,0x200047F1),V())
    fim('FP')
