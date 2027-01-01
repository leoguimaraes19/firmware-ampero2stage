# salvar, trocar de patch e voltar. uso: ps.py <pasta> <split> <mixer>
from sys import argv; s_,m_=int(argv[2]),int(argv[3]); argv[2]='S%d_%d'%(s_,m_); exec(open(argv[1]+'/li3.py').read().split("if K=='A':")[0])

def ks(i,d,n=1):
    for _ in range(n): e.post_ui_event(3,i,d,1); an(e,.35)
ini(6); q(e,688,128,1.5)
for x in {(4,17):[(2,1,1)],(11,19):[(1,1,2),(2,1,3)],(0,22):[(1,0,4),(2,1,6)]}[(s_,m_)]: ks(*x)
ck('pelos knobs',modo()==(s_,m_),modo()); f('0'); q(e,724,36,2.2); q(e,647,110,2.5); print('tela',u8(e,0x200047F1)); f('1'); q(e,720,36,3); print('tela',u8(e,0x200047F1),modo()); f('2')
if u8(e,0x200047F1)==3: b(e,7,2)
print('tela',u8(e,0x200047F1)); q(e,770,190,2.5); print('outro patch',modo()); f('3'); q(e,30,190,2.5); ck('volta igual',modo()==(s_,m_),modo()); b(e,7,2.2); f('4')
e.save_snapshot(T/('ps%d_%d.snap'%(s_,m_))); print(K,'RESULTADO',ok,e.faults); folha(ns,'V'+K,600)
