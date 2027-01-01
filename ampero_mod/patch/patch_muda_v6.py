"""Tira o codigo da tela v6 (divisao das cadeias) de dentro do tratador n. 14 do sistema (0x80E5A1D8) e restaura o original.
Os 330 bytes vao para o fim do espaco do QR A (o mesmo do patch_ui_patch.py); so mudam os desvios que cruzam o bloco.
Aplicar depois do patch_ui_patch.py e antes do patch_tipo_nomes.py.
uso: python -I patch_muda_v6.py <image.bin base> <image.bin original V1.7.0> <image.bin saida>"""
import struct, sys
B, DE, TAM = 0x80DB3AD0, 0xA6708, 330
PARA = (0x34F958 + 62447 - 0x200) & ~7
CHAMAM = {0x4DFA6: 0xA670A, 0x4E256: 0xA672A, 0x4E37A: 0xA677E, 0x8DB00: 0xA67F2}


def ler(d, o):                                          # BL / B.W (T4): destino, ou None
    a, b = struct.unpack_from('<2H', d, o)
    if a & 0xF800 != 0xF000 or b & 0x9000 != 0x9000:
        return None
    s = a >> 10 & 1; i1 = 1 ^ (b >> 13 & 1) ^ s; i2 = 1 ^ (b >> 11 & 1) ^ s
    v = s << 24 | i1 << 23 | i2 << 22 | (a & 0x3FF) << 12 | (b & 0x7FF) << 1
    return o + 4 + (v - (1 << 25) if s else v)


def por(d, o, destino):                                 # mantem o tipo (BL ou B.W)
    v = destino - o - 4; assert -(1 << 24) <= v < (1 << 24) and not v & 1
    s = v >> 24 & 1; j1 = 1 ^ (v >> 23 & 1) ^ s; j2 = 1 ^ (v >> 22 & 1) ^ s
    b = struct.unpack_from('<H', d, o + 2)[0] & 0x4000
    struct.pack_into('<2H', d, o, 0xF000 | s << 10 | v >> 12 & 0x3FF, 0x9000 | b | j1 << 13 | j2 << 11 | v >> 1 & 0x7FF)
    assert ler(d, o) == destino


img = bytearray(open(sys.argv[1], 'rb').read()); orig = open(sys.argv[2], 'rb').read()
assert img[DE:DE + 2] == b'\x70\x47' and img[DE + TAM:DE + TAM + 700] == orig[DE + TAM:DE + TAM + 700], 'bloco v6 diferente'
assert not any(img[PARA:PARA + 0x200]), 'destino ocupado'
bloco = img[DE:DE + TAM]
img[PARA:PARA + TAM] = bloco
o = fora = 0
while o < TAM:                                          # instrucao a instrucao
    h = struct.unpack_from('<H', bloco, o)[0]
    n = 4 if h >> 11 in (0x1D, 0x1E, 0x1F) else 2
    assert n == 4 or (h >> 11 != 9 and h >> 11 != 0x14), 'uso de PC em %#x' % o
    if n == 4:
        assert h & 0xFF7F != 0xF85F, 'literal em %#x' % o
        t = ler(img, DE + o)
        if t is not None:
            assert not DE <= t < DE + TAM, 'desvio longo interno'
            por(img, PARA + o, t); fora += 1
    o += n
assert o == TAM
for c, t in CHAMAM.items():
    assert ler(img, c) == t, 'chamada diferente em %#x' % c
    por(img, c, t - DE + PARA)
img[DE:DE + TAM] = orig[DE:DE + TAM]
open(sys.argv[3], 'wb').write(img)
print('bloco em %#x (exec %#x), %d desvios externos, 4 chamadas; tratador 14 restaurado' % (PARA, PARA + B, fora))
