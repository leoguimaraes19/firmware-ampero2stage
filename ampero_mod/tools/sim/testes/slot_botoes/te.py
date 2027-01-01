exec(open(__import__('sys').argv[1]+'/cab.py').read())
e=novo(T/'cad.snap'); an(e,.3); b(e,7,2); e.set_touch(130,425,True); an(e,1.5); e.set_touch(130,425,False); an(e,1.5)
for _ in range(2):
    e.set_touch(650,400,True); an(e,.12)
    for i in range(1,9): e.set_touch(650,400-26*i,True); an(e,.05)
    e.set_touch(650,192,False); an(e,1.2)
f('o0'); q(e,600,440,1.5); f('o1'); q(e,900,161,1.2) if 0 else None
e=novo(T/'cad.snap'); an(e,.3); e.uc.mem_write(EST+0xbd4+900,struct.pack('<25f',*([50]*5+[0]*20))); q(e,201,259,1.2); q(e,403,259,1.5); f('o2'); q(e,460,400,1); ks(1,0); f('o3'); print(V()); fim('FE')
