# Patch v2 - Ampero II Stage V1.7.0
# Reescreve a funcao de insercao automatica (exec 0x6490, ITCM) para que, ao
# colocar o primeiro bloco na Cadeia B:
#   - crie so o Split (sem Mixer)
#   - Cadeia A -> All Outputs, PAN -50 (esquerda)
#   - Cadeia B -> Bal.&Phones, PAN +50 (direita)
# Uso: python -I patch_v2_dual_pan.py <image.bin original> <image_saida.bin>
import struct, sys

FILE_DELTA = 0x1C            # offset no arquivo = exec + 0x1C
FUNC, FUNC_END = 0x6490, 0x6584   # funcao + literal pool original

# alvos (enderecos de execucao, ITCM)
GET_SLOT   = 0x18958
SLOT_PTR   = 0x1897C
OUT_MAP    = 0x4216
BEGIN_A    = 0x1854C
BEGIN_B    = 0x1AA7C
F_2AE50    = 0x2AE50
SET_SPLIT  = 0x2FEE0
SET_OUT    = 0x2E294   # SetOutputSource(chain, indice)
SET_OUTPAR = 0x2E3AC   # SetOutputSourcePara(s0=valor, chain, para)
MODIFIED   = 0x2EBA0
END_A      = 0x2AE44
END_B      = 0x31160

class Asm:
    def __init__(s, base): s.base=base; s.b=bytearray(); s.lab={}; s.fix=[]
    @property
    def pc(s): return s.base+len(s.b)
    def h(s,*hw):
        for x in hw: s.b += struct.pack('<H',x)
    def raw(s,bs): s.b += bytes.fromhex(bs)
    def label(s,n): s.lab[n]=s.pc
    def _bl(s,src,dst,link):
        off=dst-(src+4); assert -(1<<24)<=off<(1<<24) and off%2==0
        S=(off>>24)&1; i1=(off>>23)&1; i2=(off>>22)&1
        imm10=(off>>12)&0x3ff; imm11=(off>>1)&0x7ff
        j1=(1-(i1^S)); j2=(1-(i2^S))
        hw1=0xF000|(S<<10)|imm10
        hw2=(0xD000 if link else 0x9000)|(j1<<13)|(j2<<11)|imm11
        return hw1,hw2
    def bl(s,dst): s.h(*s._bl(s.pc,dst,True))
    def bw(s,dst): s.h(*s._bl(s.pc,dst,False))
    def bcond(s,cond,lbl): s.fix.append(('b',len(s.b),cond,lbl)); s.h(0)
    def ldrlit(s,rt,lbl): s.fix.append(('ldr',len(s.b),rt,lbl)); s.h(0)
    def vldrs0(s,lbl): s.fix.append(('vldr',len(s.b),0,lbl)); s.h(0,0)
    def align4(s):
        while s.pc%4: s.h(0xBF00)
    def word(s,v): s.b += struct.pack('<I',v)
    def flt(s,v): s.b += struct.pack('<f',v)
    def resolve(s):
        for k,pos,a,lbl in s.fix:
            src=s.base+pos; t=s.lab[lbl]
            if k=='b':
                off=t-(src+4); assert -256<=off<=254 and off%2==0, (lbl,off)
                struct.pack_into('<H',s.b,pos,0xD000|(a<<8)|((off>>1)&0xff))
            elif k=='ldr':
                base=(src+4)&~3; off=t-base; assert 0<=off<=1020 and off%4==0
                struct.pack_into('<H',s.b,pos,0x4800|(a<<8)|(off>>2))
            elif k=='vldr':
                base=(src+4)&~3; off=t-base; assert 0<=off<=1020 and off%4==0
                struct.pack_into('<HH',s.b,pos,0xED9F,0x0A00|(off>>2))

EQ,NE,HI,LT=0,1,8,0xB
a=Asm(FUNC)
a.h(0xB570)            # push {r4,r5,r6,lr}
a.h(0x4604)            # mov r4,r0
a.h(0x4620)            # mov r0,r4
a.bl(GET_SLOT)         # r0 = slot do bloco
a.h(0x3806)            # subs r0,#6
a.h(0x2805)            # cmp r0,#5
a.bcond(HI,'ret')      # slot fora de 6..11 -> sai
a.h(0x2506)            # movs r5,#6
a.label('loop')
a.h(0x4628)            # mov r0,r5
a.bl(SLOT_PTR)
a.ldrlit(2,'lit_6570') # ldr r2,=0x20006570
a.h(0x4410)            # add r0,r2
a.raw('90f98d0b')      # ldrsb.w r0,[r0,#0xb8d]
a.h(0x3001)            # adds r0,#1
a.bcond(NE,'ret')      # slot ocupado -> sai
a.h(0x3501)            # adds r5,#1
a.h(0x2D0C)            # cmp r5,#12
a.bcond(LT,'loop')
a.ldrlit(4,'lit_8570') # ldr r4,=0x20008570
a.raw('94f95409')      # ldrsb.w r0,[r4,#0x954]  split
a.h(0x3001); a.bcond(NE,'ret')
a.raw('94f95509')      # ldrsb.w r0,[r4,#0x955]  mixer
a.h(0x3001); a.bcond(NE,'ret')
a.raw('b4f88e07')      # ldrh.w r0,[r4,#0x78e]   entrada B
a.h(0x2806); a.bcond(NE,'ret')
a.h(0x2102)            # movs r1,#2
a.h(0x2001)            # movs r0,#1
a.bl(OUT_MAP)
a.raw('b4f99217')      # ldrsh.w r1,[r4,#0x792]  saida B
a.h(0x4288); a.bcond(NE,'ret')
a.bl(BEGIN_A); a.h(0x4604)     # mov r4,r0
a.bl(BEGIN_B); a.h(0x4605)     # mov r5,r0
a.h(0x2000); a.bl(F_2AE50)
a.h(0x2000); a.bl(SET_SPLIT)   # Split na posicao 0 (sem Mixer)
a.h(0x2000); a.h(0x2100); a.bl(SET_OUT)   # Cadeia A -> All Outputs (indice 0)
a.h(0x2001); a.h(0x2104); a.bl(SET_OUT)   # Cadeia B -> Bal.&Phones (indice 4)
a.vldrs0('lit_L'); a.h(0x2000); a.h(0x2101); a.bl(SET_OUTPAR)  # A: PAN -50
a.vldrs0('lit_R'); a.h(0x2001); a.h(0x2101); a.bl(SET_OUTPAR)  # B: PAN +50
a.h(0x2001); a.bl(MODIFIED)
a.h(0x4620); a.bl(END_A)       # mov r0,r4
a.h(0x4628)                    # mov r0,r5
a.raw('bde87040')              # pop.w {r4,r5,r6,lr}
a.bw(END_B)
a.label('ret')
a.h(0xBD70)                    # pop {r4,r5,r6,pc}
a.align4()
a.label('lit_6570'); a.word(0x20006570)
a.label('lit_8570'); a.word(0x20008570)
a.label('lit_L');    a.flt(-50.0)
a.label('lit_R');    a.flt(50.0)
a.resolve()
code=bytes(a.b)
assert FUNC+len(code) <= FUNC_END, hex(FUNC+len(code))
code += b'\x00\xbf'*((FUNC_END-FUNC-len(code))//2)
assert len(code)==FUNC_END-FUNC

if __name__=='__main__':
    img=bytearray(open(sys.argv[1],'rb').read())
    o=FUNC+FILE_DELTA
    orig=bytes(img[o:o+len(code)])
    assert orig[:4]==bytes.fromhex('70b50446'), 'imagem inesperada'
    assert orig[0xEC:0xF4]==bytes.fromhex('7065002070850020'), 'literal pool inesperado'
    img[o:o+len(code)]=code
    open(sys.argv[2],'wb').write(img)
    print('ok: %d bytes reescritos em exec 0x%x (arquivo 0x%x), codigo util %d bytes'%(len(code),FUNC,o,len(a.b)))
    print(code.hex())
