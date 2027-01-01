"""Em qual nucleo do DSP o pedal poe cada bloco: roda o alocador original do MCU (0x4BE0C) no Unicorn, so com os custos.
uso: python -I tools/sim/corte_nucleos.py <image.bin> <posicao:custo> [...]   ex.: 0:249 1:249 (dois Sound Clone; serie)"""
import struct,sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB; import unicorn.arm_const as A
I=open(sys.argv[1],'rb').read()[0x1C:0x4C38C]; B=0x20009C48
def corta(custos, s=6, m=-1, extra=0, cats=None):
    """custos: 12 posicoes. s/m: campos Split/Mixer (6/-1 = serie). devolve (nucleo de cada bloco, uso1, uso2, uso%)"""
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB); u.mem_map(0,0x100000); u.mem_map(0x20000000,0x100000); u.mem_write(0,I)
    for p in range(12):
        u.mem_write(B+124*p+0x10,struct.pack('<h',16 if custos[p] else -1)); u.mem_write(B+124*p+0x18,struct.pack('<i',custos[p])); u.mem_write(B+124*p+0x82,struct.pack('<h',1))
    u.mem_write(B+0x604,struct.pack('<h',s)); u.mem_write(B+0x620,struct.pack('<h',m)); u.mem_write(0x2000D338+0x8c,struct.pack('<h',extra))
    def chama(f):
        u.reg_write(A.UC_ARM_REG_SP,0x200F0000); u.reg_write(A.UC_ARM_REG_LR,0x90001); u.emu_start(f|1,0x90000,count=2000000)
        assert u.reg_read(A.UC_ARM_REG_PC)==0x90000; return u.reg_read(A.UC_ARM_REG_R0)
    chama(0x4BE0C); n=[struct.unpack('<h',u.mem_read(B+124*p+0x82,2))[0] for p in range(12)]
    r=[sum(c for c,k in zip(custos,n) if k==q) for q in (1,2)]
    for off,oc in ((0x60a,0x60c),(0x624,0x628)):
        c=struct.unpack('<i',u.mem_read(B+oc,4))[0]; k=struct.unpack('<h',u.mem_read(B+off,2))[0]
        if c>0 and k in(1,2): r[k-1]+=c
    r[0]+=25*bool(extra); return n,r[0],r[1],chama(0x4A268)&255
if __name__ == '__main__':
    d = dict((int(a), int(b)) for a, b in (x.split(':') for x in sys.argv[2:])); n, a, b, uso = corta([d.get(p, 0) for p in range(12)])
    print('nucleos', {p: n[p] for p in sorted(d)}, '| nucleo 1: %d de 460 | nucleo 2: %d de 660 | medidor %d%%' % (a, b, uso))
