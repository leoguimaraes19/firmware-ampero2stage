import sys; sys.path.insert(0,sys.argv[1]); from lf import *
e=novo(T/'a.snap'); an(e,.4); an(e,1); q(e,624,98,2.2); b(e,7,2); q(e,403,259,1.8)
for i in range(5):
    e.set_touch(90,330,True); an(e,.12)
    for i in range(1,9): e.set_touch(90,330-26*i,True); an(e,.05)
    e.set_touch(90,122,False); an(e,1.2)
q(e,100,285,1.5); q(e,500,115,1.8); print(bloco(e,9)); q(e,45,45,2); print('tela',u8(e,0x200047F1)); e.save_snapshot(T/'cad.snap')
