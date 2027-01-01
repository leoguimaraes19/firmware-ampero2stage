exec(open(__import__('sys').argv[1]+'/cab.py').read())
V=lambda s=9:bloco(e,s)[2][:12]
X=[100,220,340,460,580,700]
def sel(c,y,c2,y2):       # escolhe (c,y), depois toca (c2,y2) e gira os tres knobs: quais botoes mexem?
    global e
    e=novo(T/'cad.snap'); an(e,.3); q(e,X[c],y,1); q(e,X[c2],y2,1); a=V(); ks(1,1); ks(2,1); ks(3,1); d=V(); return [i for i in range(12) if a[i]!=d[i]], a[10:]
for c in (1,3,4):
    for c2 in (0,1,2): print('2a linha',c+1,'-> 1a linha',c2+1,sel(c,452,c2,400),flush=True)
# figura pelo Sync, escolhendo o grupo pelo Dly Mix
e=novo(T/'cad.snap'); an(e,.3); q(e,X[4],452,1); ks(2,1); ck('Sync on',V()[10]==1 and V()[1]==4); q(e,X[0],400,1); ks(2,1,2); ck('figura 1/4T',V()[1]==6,V()); ks(2,1,8); ck('limite 1/16',V()[1]==10); f('d1')
q(e,X[4],452,1); ks(2,0); ck('Sync off volta a ms',V()[10]==0 and V()[1]>=40,V()); fim('FT2')
