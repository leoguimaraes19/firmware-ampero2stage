"""Etapa C dos favoritos (TESTE): Copy abre "SALVAR EM" (Fav 1..5); Paste abre "CARREGAR" (ultimo copiado, Fav 1..5).
Aplica sobre a imagem da FAV-COPY-v2. O codigo vai no espaco liberado ao retirar os metadados XMP de um GIF.
uso: python -I patch_fav3.py <image_fav_v2.bin> <image_saida.bin> <pasta_de_trabalho>
NAO TESTADO NO APARELHO.
"""
import hashlib, os, struct, subprocess, sys

B = 0x80DB3AD0
BIN = r'C:\analog\cces\3.1.0\ARM\arm-none-eabi\bin\arm-none-eabi-'
ATALHO_PASTE, ATALHO_COPY = 0x4CAD0, 0x4CB2A
GIF, GIF_TAM, XMP, XMP_TAM = 0x205874, 3905, 0x20589A, 1057
AQUI = os.path.dirname(os.path.abspath(__file__))


def atalho(alvo):
    def mov(op, v):
        return struct.pack('<HH', op | ((v >> 11 & 1) << 10) | (v >> 12), ((v >> 8 & 7) << 12) | 0x0C00 | (v & 0xFF))
    return mov(0xF240, (alvo + 1) & 0xFFFF) + mov(0xF2C0, (alvo + 1) >> 16) + b'\x60\x47'


def destino(b):
    def imm(o):
        a, c = struct.unpack_from('<HH', b, o)
        return ((a & 0xF) << 12) | ((a >> 10 & 1) << 11) | ((c >> 12 & 7) << 8) | (c & 0xFF)
    return ((imm(4) << 16) | imm(0)) - 1


def main():
    base = open(sys.argv[1], 'rb').read()
    img = bytearray(base)
    pasta = sys.argv[3]
    os.makedirs(pasta, exist_ok=True)
    fav_copy = destino(img[ATALHO_COPY:ATALHO_COPY + 10])
    assert img[ATALHO_COPY:ATALHO_COPY + 10] == atalho(fav_copy) and 0x80E5A324 <= fav_copy < 0x80E5A486, 'base nao e a FAV-COPY-v2'
    paste_antigo = destino(img[ATALHO_PASTE:ATALHO_PASTE + 10])
    assert 0x80E5A324 <= paste_antigo < 0x80E5A486

    # GIF: retira a extensao XMP (o decodificador a pula) e sobe o resto; o espaco fica depois do fim do GIF
    fim = GIF + GIF_TAM
    assert img[GIF:GIF + 6] == b'GIF89a' and img[fim - 1] == 0x3B
    assert img[XMP:XMP + 2] == b'\x21\xff' and img[XMP + 3:XMP + 11] == b'XMP Data'
    img[XMP:fim - XMP_TAM] = base[XMP + XMP_TAM:fim]
    livre = (fim - XMP_TAM + 3) & ~3
    img[fim - XMP_TAM:fim] = bytes(XMP_TAM)
    onde = B + livre

    o, elf, raw, ld = (os.path.join(pasta, 'fav3.' + e) for e in ('o', 'elf', 'bin', 'ld'))
    open(ld, 'w').write('SECTIONS { . = %#x; .text : { KEEP(*(.text.copiar)) *(.text*) *(.rodata*) } '
                        '/DISCARD/ : { *(.ARM.*) *(.comment) } }' % onde)
    subprocess.run([BIN + 'gcc.exe', '-mcpu=cortex-m7', '-mthumb', '-mfloat-abi=soft', '-Os', '-ffreestanding',
                    '-fno-builtin', '-fno-tree-loop-distribute-patterns', '-fno-jump-tables', '-Wall', '-Werror',
                    '-DFAV_COPY=%#xu' % fav_copy, '-c', os.path.join(AQUI, 'favoritos.c'), '-o', o], check=True)
    subprocess.run([BIN + 'ld.exe', '-T', ld, '-o', elf, o], check=True)
    subprocess.run([BIN + 'objcopy.exe', '-O', 'binary', elf, raw], check=True)
    cod = open(raw, 'rb').read()
    nm = subprocess.run([BIN + 'nm.exe', elf], capture_output=True, text=True, check=True).stdout
    rot = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines()}
    assert not any(l.split()[-2] in 'bBdDU' for l in nm.splitlines()), 'nao pode haver variaveis: ' + nm
    print('espaco %d bytes em %#x; codigo %d' % (fim - livre, onde, len(cod)))
    assert len(cod) <= fim - livre, 'codigo nao cabe'
    img[livre:livre + len(cod)] = cod
    img[ATALHO_COPY:ATALHO_COPY + 10] = atalho(rot['copiar'] & ~1)
    img[ATALHO_PASTE:ATALHO_PASTE + 10] = atalho(rot['colar'] & ~1)
    open(sys.argv[2], 'wb').write(img)
    print('sha256', hashlib.sha256(img).hexdigest())


main()
