exec(open(__import__('sys').argv[1]+'/cab.py').read())
# DLY de fabrica (Ping-Pong, posicao 8) e bloco Clone: mudar valores, e trocar T1meL1ne -> VFX Gain -> vazio
e=novo(T/'cad.snap'); an(e,.3)
q(e,201,259,1.2); f('m0'); print('DLY',bloco(e,7)); q(e,403,259,1.2); 
q(e,400,346,2); f('m1'); print('tela',u8(e,0x200047F1)); q(e,500,211,1.8); ck('VFX Gain com padrao 50',V()[:6]==[50]*5+[0],V()); f('m2')
q(e,500,259,1.8); ck('slot vazio com padrao 50',V()[:6]==[50]*5+[0],V()); f('m3'); q(e,500,163,1.8); ck('B1gSky',V()[:7]==[25,20,50,2,60,30,1],V())
q(e,45,45,2); f('m4'); ks(2,1,4); ck('Pre Delay',V()[1]==24,V()); f('m5'); fim('FC')
