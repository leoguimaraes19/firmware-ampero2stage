from sys import argv; exec(open(argv[1]+'/li3.py').read().split("if K=='A':")[0])
st=lambda:(u8(e,C+0x3fc),hex(r32(e,C+0x2e0)),modo(),struct.unpack('<4h',e.uc.mem_read(C+0x410,8)))
G=lambda d:(e.post_ui_event(3,0,d,1),an(e,.5))
def longo(): e.post_ui_event(2,13,1,0); an(e,.4); e.post_ui_event(2,13,4,0); an(e,.6); e.post_ui_event(2,13,6,0); an(e,.6)
x,mn={'S':(456,(4,17)),'M':(592,(2,19))}[K]
ini(4,17); q(e,x,147,1.5); print('no',st())
b(e,13,.8); print('curto',st()); 
if st()[0]!=6: longo(); print('longo',st())
if st()[0]==6:
    f('0'); G(0); print('esq',st()); G(0); print('esq',st()); f('1'); G(1); print('dir',st()); b(e,13,1); print('solta',st()); f('2'); 
    ck('gravou',modo()==((3,17) if K=='S' else (4,17)),modo())
print(K,'RESULTADO',ok,e.faults); folha(ns or [f('x') or ns[0]],'VG'+K,700)
