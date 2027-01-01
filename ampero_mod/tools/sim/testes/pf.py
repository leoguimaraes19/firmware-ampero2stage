# patches de fabrica com Mixer / duas entradas, mover bloco com juncao, cartoes do Mix
from sys import argv; exec(open(argv[1]+'/li3.py').read().split("if K=='A':")[0])
if K=='a':
    for m in ((2,4),(-1,-1),(-1,3),(0,6)): ini(*m); f('%d_%d'%m); ck('nada mudou',modo()==m,modo())
if K=='b':
    ini(4,17); o=ordem(); lg(98,147) if 'lg' in globals() else None
    e.set_touch(98,147,True); an(e,1.5); e.set_touch(98,147,False); an(e,.8); f('m0'); q(e,238,202); print('modo',u8(e,C+0x3fc)); q(e,525,114); f('m1'); ck('mover bloco',ordem()!=o and modo()==(4,17),o,ordem(),modo())
    q(e,592,147,1.5); ck('Mix abre',r32(e,C+0x3f4)==0x813,hex(r32(e,C+0x3f4))); e.post_ui_event(3,1,0,1); an(e,.5); f('m2'); q(e,759,263,1.5); ck('OUT abre',r32(e,C+0x3f4)==0x810,hex(r32(e,C+0x3f4))); f('m3')
print(K,'RESULTADO',ok,e.faults); folha(ns,'VF'+K,700)
