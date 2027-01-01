# renomear favoritos. uso: ren.py <T> <parte>
import sys; sys.path.insert(0,sys.argv[1])
from ut import *; import ut
b=Path(T+'/fav2.bin').read_bytes(); ut.ini(None,b); parte=sys.argv[2]
def tq(x,y,d=26):
    e.set_touch(x,y,True); roda(e,14); e.set_touch(x,y,False); roda(e,d)
def lin(col,r,d=26): tq(X[col],87+24+48*r,d)
ok=[]
def c(n,v,x=''): ok.append(bool(v)); print('ok  ' if v else 'ERRO',n,x,flush=True)
tela=lambda:u8(e,0x200047f1); ant=lambda:u8(e,0x200047f2)
# teclas da tela SAVE em 800x480 (linhas y 304, 370, 436; passo 78)
L1='QWERTYUIOP'; L2=' ASDFGHJKL'; L3='  ZXCVBNM'
def tecla(ch):
    if ch==' ': return tq(125,436,8)
    for y,l in ((304,L1),(370,L2),(436,L3)):
        if ch in l: return tq(47+78*l.index(ch),y,8)
def apaga(n):
    for _ in range(n): tq(750,436,8)
import emu.mcu.rt1052_emu as M
def chama(fn,*a):
    sv=list(e.uc.reg_read_batch(M._IRQ_SAVE_CORE_REGS)); e._in_irq=True
    for i,v in enumerate(a[:4]): e.uc.reg_write(66+i,v)
    e.uc.reg_write(10,M.IRQ_TRAP_ADDR|1); e.uc.emu_start(fn|1,M.IRQ_TRAP_ADDR,count=20_000_000); r=e.uc.reg_read(66); e._in_irq=False
    if sv[M._IRQ_CPSR_IDX]&(1<<5): sv[M._IRQ_PC_IDX]|=1
    e.uc.reg_write_batch(list(zip(M._IRQ_SAVE_CORE_REGS,sv))); return r
BUF=0x81112BE8+0x8000
def nome(n):
    r=chama(0x105A0,7,30+n,BUF,25)
    return None if r!=25 else bytes(e.uc.mem_read(BUF+8,17)).split(b'\0')[0].decode()
def fim(fotos,saida):
    if fotos: folha(e,fotos,saida)
    print('faltas',e.faults); print('RESULTADO',parte,sum(ok),'de',len(ok))
if parte=='1':      # flash limpa: salvar, renomear, reabrir
    e=liga(T+'/fav2.bin',T+'/emu',nome='_B'); s=abre(e); a0=ant(); A=bloco(e,s)
    lin('e',1); lin('m',1,80); lin('m',3); foto(e,'r1'); lin('d',0,70); foto(e,'r2')
    c('abriu o teclado',tela()==16,(tela(),ant())); apaga(17)
    for ch in 'MEU SOLO': tecla(ch)
    foto(e,'r3'); tq(750,40,90); foto(e,'r4'); c('voltou ao seletor',tela()==13,(tela(),ant()))
    c('tela anterior restaurada',ant()==a0,(a0,ant())); c('continua em Favorites/Open',u8(e,P(e)+0x35f)==1 and u8(e,P(e)+0x36e)==1)
    c('nome gravado na flash',b'MEU SOLO\0' in bytes(e.flash.data)); c('efeito nao mudou',bloco(e,s)==A)
    n=T+'/emu/snap_%s_R'%hashlib.sha256(b[:S0]).hexdigest()[:12]
    e.save_snapshot(Path(n+'.snap')); Path(n+'.flash').write_bytes(bytes(e.flash.data))
    fim(['r1','r2','r3','r4'],'ren1')

elif parte=='2':    # favorito salvo pela versao anterior: aparece, cancelar nao muda nada, depois renomeia e abre
    e=liga(T+'/fav2.bin',T+'/emu',nome='_C'); s=abre(e); lin('e',1); foto(e,'s1'); p=P(e)
    c('favorito da v1 aparece',u8(e,p+0x2b3)==1); w=bytes(e.flash.data)
    lin('m',3); lin('d',0,70); c('abriu o teclado',tela()==16); tecla('A'); foto(e,'s2'); tq(50,40,90)
    c('cancelar volta',tela()==13 and u8(e,P(e)+0x35f)==1); c('cancelar nao grava',bytes(e.flash.data)==w and nome(2) is None,nome(2))
    lin('m',3); lin('d',0,70); tq(750,40,90); c('salvar sem mudar nao grava',tela()==13 and bytes(e.flash.data)==w)
    lin('m',3); lin('d',0,70); apaga(1); tecla('Z'); tq(750,40,90); foto(e,'s3'); c('renomeou',(nome(2) or '').endswith('Z'),nome(2))
    a=bloco(e,s); lin('d',0,60); c('abre o efeito renomeado',bloco(e,s)!=a,(a[:2],bloco(e,s)[:2])); foto(e,'s4')
    fim(['s1','s2','s3','s4'],'ren2')
elif parte=='3':    # nome vazio, apagar e salvar de novo, sair do seletor
    e=liga(T+'/fav2.bin',T+'/emu',nome='_R'); s=u8(e,P(e)+0x2ac); c('nome lido',nome(1)=='MEU SOLO',nome(1))
    lin('m',3); lin('d',0,70); apaga(10); foto(e,'t1'); tq(750,40,90); foto(e,'t2'); c('vazio volta ao nome do efeito',nome(1)=='',nome(1))
    lin('m',3); lin('d',0,70); apaga(17); [tecla(x) for x in 'ABC']; tq(750,40,90); c('renomeou de novo',nome(1)=='ABC',nome(1))
    lin('m',2); lin('d',0,40); lin('m',1,60); foto(e,'t3'); c('apagar e salvar de novo nao herda o nome',nome(1)=='' and u8(e,P(e)+0x2b3)==1,nome(1))
    fim(['t1','t2','t3'],'ren3')
elif parte=='4':    # sair do seletor depois de renomear; SAVE do pedal intacto
    e=liga(T+'/fav2.bin',T+'/emu',nome='_R'); tq(40,40,60); foto(e,'w1'); c('sai para a cadeia',tela()==3,(tela(),ant()))
    tq(701,42,60); tq(630,112,60); foto(e,'w2'); mt=u8(e,r32(e,struct.unpack_from('<I',b,0x80e1a4ac-0x80DB3AD0)[0])+0x2be); c('SAVE abre no modo original',tela()==16 and mt==0,(tela(),mt))
    w=bytes(e.flash.data); apaga(3); tecla('K'); foto(e,'w3'); tq(750,40,120); foto(e,'w4'); c('SAVE grava e volta a cadeia',tela()==3 and bytes(e.flash.data)!=w,(tela(),ant()))
    fim(['w1','w2','w3','w4'],'ren4')
elif parte=='5':    # 30 favoritos com nome
    e=liga(T+'/fav2.bin',T+'/emu',nome='_B'); s=abre(e)
    cats=json.load(open(T+'/cats_A_0.json')); [cats.update(json.load(open(T+'/cats_A_%d.json'%i))) for i in (6,13)]
    for n in range(1,31):
        cat,id_,par=cats[str((n-1)%18+1)]; r=bytearray(539); r[3]=cat; struct.pack_into('<I',r,4,id_); struct.pack_into('<25f',r,8,*par)
        e.uc.mem_write(BUF,bytes(r)); assert chama(0x10914,7,n,BUF,539)==539
        q=bytearray(539); q[:8]=r[:8]; q[8:24]=(b'FAVORITO NUM %03d'%n); e.uc.mem_write(BUF,bytes(q)); assert chama(0x10914,7,30+n,BUF,539)==539
    t=e.uc; lin('e',1,40); foto(e,'y1'); c('30 linhas',u8(e,P(e)+0x2b3)==30); lin('m',3); lin('d',4,70); foto(e,'y2'); apaga(1); tecla('X'); tq(750,40,90); foto(e,'y3')
    c('so o 5 mudou',[nome(n) for n in range(1,31)]==['FAVORITO NUM %03d'%n if n!=5 else 'FAVORITO NUM 00X' for n in range(1,31)],nome(5))
    fim(['y1','y2','y3'],'ren5')

elif parte=='2b':
    e=liga(T+'/fav2.bin',T+'/emu',nome='_C'); s=abre(e); lin('e',1); lin('m',3); foto(e,'q1'); lin('d',0,70); foto(e,'q2'); apaga(1); foto(e,'q3'); tecla('Z'); foto(e,'q4')
    e.uc.hook_add(U.UC_HOOK_CODE,lambda u,a,z,d:print('Gravar',[hex(u.reg_read(66+i)) for i in range(4)],bytes(u.mem_read(u.reg_read(68),25))),None,0x10914,0x10914)
    e.uc.hook_add(U.UC_HOOK_CODE,lambda u,a,z,d:print('tec_salva'),None,0x81112f2c,0x81112f2c)
    tq(750,40,90); foto(e,'q5'); print(tela(),nome(1),chama(0x105A0,7,31,BUF,25),bytes(e.uc.mem_read(BUF,25)))
    fim(['q1','q2','q3','q4','q5'],'ren2b')

elif parte=='6':    # religado do zero com a flash de quem ja tinha o nome
    e=liga(T+'/fav2.bin',T+'/emu',nome='_P'); s=abre(e); lin('e',1); foto(e,'z1'); c('nome depois de religar',nome(1)=='MEU SOLO',nome(1)); lin('d',0,60); c('abre',bloco(e,s)[0]>=0 and u8(e,P(e)+0x36e)==1); fim(['z1'],'ren6')
