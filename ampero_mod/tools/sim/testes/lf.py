import sys,time,struct,shutil; from pathlib import Path
R=Path(__file__).resolve().parents[4]; EMU=R/'externos/ampero2-emu'; sys.path[:0]=[str(EMU),str(R/'ampero_mod/tools/sim')]
from emu_rapido import Rapido
from PIL import Image
T=Path(sys.argv[1]); B=(T/'t1fu.bin').read_bytes(); s0=B[:4939776]; fw=T/'fw'
def monta():
    shutil.copytree(EMU/'firmware/mp380_v1.7.0',fw,dirs_exist_ok=True,ignore=lambda d,n:[x for x in n if x in('sec_00.bin','mcu_split') or x.endswith('.snap')])
    (fw/'mcu_split').mkdir(exist_ok=True); (fw/'sec_00.bin').write_bytes(s0); _,h1,_,h3=struct.unpack_from('<4I',s0,0)
    (fw/'mcu_split/part1_itcm_00000000.bin').write_bytes(s0[0x1c:0x1c+h1]); (fw/'mcu_split/part2_sdram_load_80000000.bin').write_bytes(s0[0x1c+h1:0x1c+h1+h3])
def novo(snap=None):
    return vigia(Rapido(model='mp380',fw_dir=fw,use_snapshot=bool(snap),snapshot_path=snap,systick_interval=30000))
def vigia(e):                                  # se uma instrucao falhar, diz onde (falha rara de 31/12, causa desconhecida)
    from unicorn import UcError; import unicorn.arm_const as A
    u=e.uc; o=u.emu_start; r=lambda n:hex(u.reg_read(getattr(A,'UC_ARM_REG_'+n)))
    def st(*a,**k):
        try: return o(*a,**k)
        except UcError:
            pc=u.reg_read(A.UC_ARM_REG_PC)
            try: m=bytes(u.mem_read(max(pc-8,0),24)).hex()
            except UcError: m='?'
            print('CAPTURA ini',hex(a[0]),{n:r(n) for n in('PC','LR','SP','XPSR','FPEXC','CONTROL','IPSR')},'mem',m,'listas',bytes(u.mem_read(0x200042D8,0x58)).hex(),flush=True); raise
    u.emu_start=st; return e
def an(e,s):
    for _ in range(int(s*75)):                 # passos fixos: nao depende da carga do PC
        if e.faults: break
        e.step(300_000)
    if e.faults: print('FALHA',e.faults); raise SystemExit
def q(e,x,y,s=1.2):
    e.set_touch(x,y,True); g=e.periph.gt911_read_count
    while e.periph.gt911_read_count<g+4 and not e.faults: e.step(300_000)
    e.set_touch(x,y,False); an(e,s)
def b(e,i,s=1.0): e.post_ui_event(2,i,1,0); an(e,.15); e.post_ui_event(2,i,3,0); an(e,s)
def foto(e,n): Image.fromarray(e.periph.refresh_framebuffer_from_mem()).save(T/(n+'.png'))
EST=struct.unpack_from('<I',B,0xab8c)[0]; PP=0x812684E8
def u8(e,a): return e.uc.mem_read(a,1)[0]
def r32(e,a): return struct.unpack('<I',e.uc.mem_read(a,4))[0]
def bloco(e,s): return u8(e,EST+0xb8d+s),r32(e,EST+0xb9c+4*s),[round(x,2) for x in struct.unpack('<25f',e.uc.mem_read(EST+0xbd4+100*s,100))]
X={'e':110,'m':330,'d':620}
def lin(e,c,r,s=1.2): q(e,X[c],91+24+48*r,s)
def folha(ns,out,w=450):
    c=3; o=Image.new('RGB',(c*w,-(-len(ns)//c)*w*3//5))
    for i,n in enumerate(ns): o.paste(Image.open(T/(n+'.png')).resize((w,w*3//5)),(i%c*w,i//c*w*3//5))
    o.save(T/(out+'.png'))
