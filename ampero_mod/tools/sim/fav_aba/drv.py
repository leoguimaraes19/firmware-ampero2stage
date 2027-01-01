"""liga(s0, pasta) -> emu; com foto, toque, botao e rastreio de funcoes"""
import hashlib, shutil, struct, sys, time
from pathlib import Path
R=Path(__file__).resolve().parents[4]; EMU=R/'externos/ampero2-emu'
sys.path.insert(0,str(EMU))
import numpy as np
from PIL import Image
from emu.mcu import RT1052Emulator
import unicorn as U
from emu.mcu.flexspi_flash import FLASH_AHB_BASE
S0=4939776
def poe_flash(e,d):
    e.flash.data[:]=d; e.uc.mem_write(FLASH_AHB_BASE,bytes(d))
def liga(img, pasta, log=print, flash=None, nome=''):
    pasta=Path(pasta); pasta.mkdir(parents=True,exist_ok=True); s0=Path(img).read_bytes()[:S0]
    h=hashlib.sha256(s0).hexdigest()[:12]; fw=pasta/('fw_'+h); snap=pasta/('snap_%s%s.snap'%(h,nome))
    if not fw.exists():
        (fw/'mcu_split').mkdir(parents=True); base=EMU/'firmware/mp380_v1.7.0'
        for n in ('header.bin','sec_01.bin','sec_02.bin','sec_10.bin','sec_20.bin','sec_21.bin','manifest.json'): shutil.copy(base/n,fw/n)
        (fw/'sec_00.bin').write_bytes(s0); _,h1,_,h3=struct.unpack_from('<4I',s0,0)
        (fw/'mcu_split/part1_itcm_00000000.bin').write_bytes(s0[0x1c:0x1c+h1]); (fw/'mcu_split/part2_sdram_load_80000000.bin').write_bytes(s0[0x1c+h1:0x1c+h1+h3])
    e=RT1052Emulator(model='mp380',fw_dir=fw,use_snapshot=snap.is_file(),snapshot_path=snap,systick_interval=30_000)
    e.periph.min_capture_interval=10.
    def le_pagina(u,a,z,d):      # 0x4A76C(ctrl, endereco, destino, tamanho): faltava no emulador
        n=u.reg_read(69); x=e.flash.read(u.reg_read(67),n); u.mem_write(u.reg_read(68),bytes(x)); e._force_return(0)
    e.uc.hook_add(U.UC_HOOK_CODE,le_pagina,None,0x4a76c,0x4a76c)
    fl=snap.with_suffix('.flash')
    if snap.is_file(): poe_flash(e,fl.read_bytes())
    elif flash is not None: poe_flash(e,flash)
    if not snap.is_file():
        t=time.time()
        for i in range(600):
            e.step(5_000_000)
            if e.faults or (e.in_app_loop and e.periph.gt911_read_count>=120): break
        log('boot %.0fs faltas %s'%(time.time()-t,e.faults[-2:]))
        if not e.faults: e.save_snapshot(snap); fl.write_bytes(bytes(e.flash.data))
    e.pasta=pasta; return e
def roda(e,m):
    for _ in range(m):
        e.step(1_000_000)
        if e.faults: raise SystemExit('FALHA %s'%e.faults[-3:])
def foto(e,n):
    Image.fromarray(e.periph.refresh_framebuffer_from_mem(),mode='RGB').save(e.pasta/(n+'.png'))
def toque(e,x,y,depois=40):
    e.set_touch(x,y,True); roda(e,40); e.set_touch(x,y,False); roda(e,depois)
def r32(e,a): return struct.unpack('<I',e.uc.mem_read(a,4))[0]
def folha(e,nomes,saida,w=400):
    ims=[Image.open(e.pasta/(n+'.png')).resize((w,w*3//5)) for n in nomes]; c=min(3,len(ims))
    o=Image.new('RGB',(c*w,-(-len(ims)//c)*w*3//5))
    for i,im in enumerate(ims): o.paste(im,(i%c*w,i//c*w*3//5))
    o.save(e.pasta/(saida+'.png'))
