"""Split depois do 7o ao 10o bloco (7+3+2, 8+2+2, 9+2+1, 10+1+1), nos dois nucleos de som e nas validacoes do MCU.
Refaz o bloco novo da v6 no mesmo lugar e tamanho: tabelas de 16 entradas (split & 15) e uma so cave.
Restaura tambem o "6" de 0x8F0DE9: e o tipo de modulo FX LOOP (campo +0x7A), nao um limite de posicao.
uso: python -I patch_split_baixo.py <image.bin base (v24)> <image.bin original V1.7.0> <image.bin saida>"""
import struct, sys
S3, S3LEN = 0x5117C0, 0xB14CDC
#         k = 0(6)  1  2  3  4  5  6(serie) 7   8   9  10  11..14 (nao usados)  15 (sem Split)
BSTART = [9, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 9, 9, 9, 9, 9]
SRC    = [5, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 5, 5, 5, 5, 5]
OUT    = [8, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 8, 8, 8, 8, 8]
H = bytes.fromhex
NOP, I4_R2, R2_I4, CMP = H('0001'), H('703f0a3f'), H('9952'), H('727f0100a042')
CORES = [dict(ini=0x2928, fim=0x5E5C78, bloco=0x80BFBB90, buf=0x2C5C98, split=0x25CD1C, i4=0x25C79C),
         dict(ini=0x5E5C78, fim=0xB14CDC, bloco=0x80F10C60, buf=0x2C2A08, split=0x2C1A08, i4=0x2C1488)]
sw = lambda b: b''.join(b[i:i + 2][::-1] for i in range(0, len(b), 2))
swa = lambda byte: 0x800000 + (byte - 0x80A00000) // 2
ab = lambda op, v: H(op) + struct.pack('>I', v & 0xFFFFFFFF)
jump = lambda de, para: H('073e00') + ((para - de) & 0xFFFFFF).to_bytes(3, 'big')

img = bytearray(open(sys.argv[1], 'rb').read()); orig = open(sys.argv[2], 'rb').read(); antes = bytes(img)
for n, c in enumerate(CORES):
    blocos, o = [], S3 + c['ini']
    while o < S3 + c['fim']:
        code, t, cnt, arg = struct.unpack_from('<4I', img, o); k = 0 if code & 0x100 else cnt
        if k: blocos.append((t, o + 16, cnt))
        o += 16 + k
    assert o == S3 + c['fim']
    def onde(byte, tam):
        r = [p + byte - t for t, p, q in blocos if t <= byte and byte + tam <= t + q]
        assert len(r) == 1, hex(byte); return r[0]
    b0 = c['bloco']; p0 = onde(b0, 0x170); csw = swa(b0)
    ler = ab('1a52', c['split'])
    velho = sw(bytes(img[p0:p0 + 0x100]))
    assert velho[:16] == ler + H('023e00001d22') + H('023e7800e522')[:4], 'bloco da v6 diferente'
    assert struct.unpack_from('<8I', img, p0 + 0x100) == (9, 7, 7, 8, 8, 9, 9, 9), 'tabela da v6 diferente'
    def volta(ini, fim):                                      # destino do jump final da cave antiga
        q = fim
        while velho[q - 2:q] == NOP: q -= 2
        assert velho[q - 6:q - 3] == H('073e00') and q - 6 > ini
        d = int.from_bytes(velho[q - 3:q], 'big'); d -= (d >> 23) << 24
        return csw + (q - 6) // 2 + d
    cmp_, cls = volta(0, 0x80) - 5, volta(0x80, 0x100) - 5
    TB, TS, TO = b0 + 0x50, b0 + 0x90, b0 + 0xD0
    VB, VS, VO = b0 + 0x160, b0 + 0x164, b0 + 0x168           # mesmos enderecos (lidos fora da cave)
    cod = b''.join([ler, H('023e00001c22'), H('023e7800e622'), I4_R2, ab('1604', TS), R2_I4, ab('1102', VS),
                    ab('1604', TO - TS), R2_I4, ab('1102', VO), ab('1604', TB - TO), R2_I4, ab('1102', VB), CMP])
    cod += jump(csw + len(cod) // 2, cmp_ + 5)
    assert len(cod) <= 0x50
    buf = lambda p: c['buf'] + p * 0x100
    novo = sw(cod + NOP * ((0x50 - len(cod)) // 2)) + struct.pack('<16I', *BSTART) \
        + struct.pack('<16I', *map(buf, SRC)) + struct.pack('<16I', *map(buf, OUT))
    novo += bytes(0x160 - len(novo)) + struct.pack('<4I', 9, buf(5), buf(8), 0)
    assert len(novo) == 0x170 and bytes(img[p0 + 0x160:p0 + 0x170]) == novo[0x160:]
    img[p0:p0 + 0x170] = novo
    q = onde(0x80A00000 + (cmp_ - 0x800000) * 2, 10)
    assert sw(bytes(img[q:q + 10])) == jump(cmp_, csw) + NOP * 2
    q = onde(0x80A00000 + (cls - 0x800000) * 2, 10)
    assert sw(bytes(img[q:q + 10])) == jump(cls, csw + 0x40) + NOP * 2
    img[q:q + 10] = sw(H('0f8e0006') + ab('0f14', c['i4']))
    print('nucleo %d: bloco %#x, comparacao %06x, classificacao %06x restaurada' % (n + 1, b0, cmp_, cls))

for o, a, b, viz in ((0x26F96 + 0x1C, '0628', '0a28', '01dd'), (0x2FEEE + 0x1C, '0728', '0b28', '0cd8')):
    assert img[o:o + 4] == orig[o:o + 4] == H(a + viz), 'validacao diferente em %#x' % o
    img[o:o + 2] = H(b)
# marcas nos slots da mensagem ao DSP (0x4BE70, caminho sem Mixer): 3 no ultimo comum, 1 no primeiro da A, 2 no primeiro da B.
# A fabrica so marcava com Split 0..5 e punha o 2 sempre na posicao 6. As marcas tambem guiam a divisao entre os nucleos.
# (Split 0 = 6+3+3, tratado como 6: antes o LEVEL TO A agia na entrada, sobre as duas cadeias.)
# cmp r0,#6; beq fim; cmp r0,#10; bhi fim; cbnz r0,L1; movs r0,#6; L1: movs r6,#124; mla r1,r0,r6,r3; strh r4,[r1,#132];
# strh r8,[r1,#8]; adds r0,#13; lsrs r0,r0,#1; mla r1,r0,r6,r3; strh r5,[r1,#132]; fim: b 0x4BF9A
MARCAS = H('062810d00a280ed800b906207c2600fb0631a1f88440a1f808800d30400800fb0631a1f8845080e0')
o = 0x4BE70 + 0x1C
assert img[o - 0x64:o + 0x140] == orig[o - 0x64:o + 0x140] and orig[o:o + 6] == H('98b1401e0528'), 'rotina das marcas diferente'
assert len(MARCAS) <= 0x34
img[o:o + 0x34] = MARCAS + H('00bf') * ((0x34 - len(MARCAS)) // 2)
# 0x10C40 monta numa pilha de 12 bytes a lista "comuns + 6..11": com Split 7..10 passaria do fim e estragaria o r4 de quem chamou.
# O laco dos comuns (0x10C6C..0x10C87) passa a parar em 6; a lista fica 0..11, a ordem certa nesses casos. Split 0..6 nao muda.
# movs r3,#0; ldrsb r1,[r0,#0x954]; cmp r1,#6; ble L; movs r1,#6; L: cmp r1,r3; ble fim; strb r3,[r6,r2]; adds r3,#1; adds r2,#1; b L; fim:
o = 0x10C6C + 0x1C
assert img[o - 0x2C:o + 0x4E] == orig[o - 0x2C:o + 0x4E] and orig[o:o + 8] == H('002390f954199942'), 'lista de 12 diferente'
img[o:o + 28] = H('002390f95419062900dd0621994205ddb35401330132f9e700bf00bf')
open(sys.argv[3], 'wb').write(img)
print('%d bytes mudaram' % sum(x != y for x, y in zip(antes, img)))
