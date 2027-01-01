exec(open(__import__('sys').argv[1]+'/cab.py').read())
V=lambda s=9:bloco(e,s)[2][:12]; X=[100,220,340,460,580,700]
e=novo(T/'cad.snap'); an(e,.3)
ks(1,1,9); ck('Type A para no Ducking',V()[0]==4,V()); ks(3,1); ks(2,1,9); ck('Time A para em 1/16',V()[1]==10,V()); ks(3,0); ck('Sync A desliga: 500 ms',V()[1:3]==[500,0],V())
q(e,X[3],400,1); ks(1,1); ck('Type B',V()[3]==2,V()); ks(2,1,2); ck('Time B livre',V()[4]>375,V())
q(e,X[0],452,1); ks(1,1); ks(2,1); ks(3,1); ck('2a linha, A: Mix, Fbk, Tone',V()[6]>35 and V()[7]>30 and V()[8]>60,V()); f('d1')
q(e,X[3],452,1); ks(1,1); ks(2,1); ks(3,1); ck('2a linha, B: Mix, Fbk, Mod',V()[9]>30 and V()[10]>30 and V()[11]>30,V()); f('d2')
def grupo(c,y,c2,y2):     # com as duas chaves ligadas: toca um botao, depois outro; o que os knobs mexem, e as chaves
    global e
    e=novo(T/'cad.snap'); an(e,.3); ks(3,1); q(e,X[4],400,1); ks(3,1); q(e,X[c],y,1); q(e,X[c2],y2,1); a=V(); ks(1,1); ks(2,1); d=V(); return [i for i in range(12) if a[i]!=d[i]],(a[2],a[5])
for n,z,esp in (('Time A -> Time B',(1,400,4,400),[3,4]),('Sync A -> Sync B',(2,400,5,400),None),('Mix A -> Time A',(0,452,1,400),[0,1]),('Mix A -> Type A (mesmo knob)',(0,452,0,400),None),('Sync A -> Tone (mesmo knob)',(2,400,2,452),None),('Mix B -> Time B',(3,452,4,400),[3,4])):
    r=grupo(*z); print(n,r,flush=True)
    if esp: ck(n,r==(esp,(1,1)))
fim('FD2')
