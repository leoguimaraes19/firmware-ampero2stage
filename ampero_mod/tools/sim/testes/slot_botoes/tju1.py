exec(open(__import__('sys').argv[1]+'/cab.py').read())
V=lambda s=9:bloco(e,s)[2][:12]; PAD=[100,4.5,40,0,35,0,75,25,40,15,7,0]; X=[100,220,340,460,580,700]
e=novo(T/'cad.snap'); an(e,.3); tx=liga_tx(e); ck('padroes',V()==PAD,V()); f('c0')
ks(2,1,3); ck('Rate de 0,1 em 0,1',abs(V()[1]-4.8)<.02,V()); ks(1,0,2); ks(3,1,2); ck('D-C-V e Depth',V()[0]==98 and V()[2]==42,V())
q(e,X[3],400,1); ks(1,1,2); ck('Wave = Random',V()[3]==2,V()); ks(2,1); ck('Lag',V()[4]>35,V()); f('c1')
ks(1,1,4); ck('Wave para no Tape',V()[3]==3,V())
ks(3,1); ck('Sync liga, Rate = 1/4',V()[5]==1 and V()[1]==4,V()); f('c2'); ks(3,0); ck('Sync desliga, Rate volta',V()[5]==0 and abs(V()[1]-4.5)<.02,V())
q(e,X[4],452,1); ks(2,1,3); ck('Rate 2',abs(V()[10]-7.3)<.02,V()); ks(3,1); ck('Fast liga, Rate intacto',V()[11]==1 and abs(V()[1]-4.5)<.02 and abs(V()[10]-7.3)<.02,V()); f('c3')
q(e,X[0],452,1); ks(1,1); ks(2,1); ks(3,1); ck('Tone, Width, Warm',V()[6]==76 and V()[7]==26 and V()[8]==41,V()); f('c4'); fim('FJ1')
