"""Type do T1meL1ne e do B1gSky com o nome do modelo na tela, no lugar do numero. So muda o texto (MCU), nao o som.
Tabela de formatadores da fabrica: 31 ponteiros por efeito, logo depois da lista de IDs da categoria
(DLY lista 0xe81a0, 55 efeitos; RVB lista 0xfd320, 26). Aplicar por ultimo, sobre imagem que ja tenha o patch_fav_aba.py
(usa o fim do espaco do QR B, que ele libera).
uso: python -I patch_tipo_nomes.py <image.bin base> <image.bin saida> <pasta de trabalho>"""
import os, struct, subprocess, sys
B = 0x80DB3AD0
BIN = r'C:\analog\cces\3.1.0\ARM\arm-none-eabi\bin\arm-none-eabi-'
AQUI = os.path.dirname(os.path.abspath(__file__))
NUMERO = 0x35D81                                    # formatador de fabrica "%.0f"
# (lista de IDs, quantidade, ID do efeito, coluna do Type, nome esperado na imagem, funcao)
ALVOS = [(0xE81A0, 55, 0x0B00002A, 3, b'\0T1meL1ne\0', 'tipo_delay'), (0xFD320, 26, 0x0C000017, 3, b'\0B1gSky\0', 'tipo_reverb')]
FIM_QRB, TAM = 0x35ED5C + 62535, 0x200              # QR B, o mesmo do patch_fav_aba.py

base, saida, pasta = sys.argv[1:4]
os.makedirs(pasta, exist_ok=True)
img = bytearray(open(base, 'rb').read())
onde = (FIM_QRB - TAM) & ~7
assert not any(img[onde:onde + TAM]), 'o espaco no fim do QR B nao esta livre'
ld, elf, raw = (os.path.join(pasta, 'tipo.' + e) for e in ('ld', 'elf', 'bin'))
open(ld, 'w').write('SECTIONS { . = %#x; .tudo : { *(.text*) *(.rodata*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % (B + onde))
subprocess.run([BIN + 'gcc.exe', '-mcpu=cortex-m7', '-mthumb', '-mfloat-abi=hard', '-mfpu=fpv5-d16', '-Os', '-ffreestanding',
                '-fno-builtin', '-Wall', '-Werror', '-nostdlib', '-nostartfiles', '-T', ld, '-o', elf, os.path.join(AQUI, 'tipo_nomes.c')], check=True)
subprocess.run([BIN + 'objcopy.exe', '-O', 'binary', elf, raw], check=True)
cod = open(raw, 'rb').read(); assert 0 < len(cod) <= TAM
sim = {l.split()[2]: int(l.split()[0], 16) for l in subprocess.run([BIN + 'nm.exe', elf], capture_output=True, text=True, check=True).stdout.splitlines()}
img[onde:onde + len(cod)] = cod
for lista, n, ident, col, nome, fn in ALVOS:
    ids = struct.unpack_from('<%dI' % n, img, lista)
    assert ids.count(ident) == 1 and all(v >> 24 == ident >> 24 for v in ids), 'lista de IDs diferente'
    assert nome in img[:4939776], 'a imagem nao tem o efeito %s' % nome
    p = lista + 4 * n + 0x7C * ids.index(ident) + 4 * col
    assert struct.unpack_from('<I', img, p)[0] == NUMERO, 'formatador diferente do esperado em %#x' % p
    struct.pack_into('<I', img, p, sim[fn] | 1)
    print('%s: %#x -> %#x' % (fn, p, sim[fn] | 1))
open(saida, 'wb').write(img)
print('%d bytes em %#x' % (len(cod), onde))
