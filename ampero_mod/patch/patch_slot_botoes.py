"""Cada efeito VFX num slot do Sound Clone mostra os proprios botoes (nomes, faixas, textos, Sync). So muda o MCU.
Precisa do carregador (patch_slot.py) para o som. Codigo e memoria no meio livre do QR B, 0x360800..0x362000 (os dados das
telas da v31 comecam em 0x362000). Troca as entradas da categoria 16 nas tabelas por categoria e um teste de categoria.
uso: python -I patch_slot_botoes.py <image.bin base> <image.bin saida> <image.bin original V1.7.0> <pasta de trabalho>"""
import hashlib, os, struct, subprocess, sys
B = 0x80DB3AD0
BIN = r'C:\analog\cces\3.1.0\ARM\arm-none-eabi\bin\arm-none-eabi-'
AQUI = os.path.dirname(os.path.abspath(__file__))
INI, FIM = 0x360800, 0x362000            # antes disso ha variaveis do fav_aba (ate 0x360324), que no arquivo sao zeros
# (tabela, funcao de fabrica da categoria 16, nome da macro, funcao nova)
TROCAS = [(0x80E922EC, 0x80E25B65, 'F_TOTAL', 'b16_total'), (0x80E92334, 0x80E25295, 'F_NOME', 'b16_nome'),
          (0x80E9237C, 0x80E2914D, 'F_ORDEM', 'b16_ordem'), (0x80E923C4, 0x80E2826D, 'F_VOLTA', 'b16_volta'),
          (0x80E9240C, 0x80E04A75, 'F_EXISTE', 'b16_existe'), (0x80E92454, 0x80E2A109, 'F_MIN', 'b16_min'),
          (0x80E9249C, 0x80E298F5, 'F_MAX', 'b16_max'), (0x80E924E4, 0x80E2880D, 'F_PADRAO', 'b16_padrao'),
          (0x80E9252C, 0x80E2A9DD, 'F_PASSO', 'b16_passo'), (0x80E92574, 0x80E3B995, 'F_MUDOU', 'b16_mudou'),
          (0x80E925BC, 0, None, 'b16_chave'), (0x80E92604, 0x80E2B6E1, 'F_TEXTO', 'b16_texto')]
CATS, CATS_ANTES = 0x80E20512, bytes.fromhex('012c0ad0092c08d00a2c06d026e0')     # cmp 1, 9, 10; senao, nao e chave


def bl(origem, destino):
    d = destino - (origem + 4)
    assert -(1 << 24) <= d < (1 << 24) and not d & 1
    s, i1, i2 = d >> 24 & 1, d >> 23 & 1, d >> 22 & 1
    return struct.pack('<HH', 0xF000 | s << 10 | (d >> 12 & 0x3FF), 0xD000 | ((~i1 ^ s) & 1) << 13 | ((~i2 ^ s) & 1) << 11 | (d >> 1 & 0x7FF))


def main():
    base, saida, origf, pasta = sys.argv[1:5]
    img = bytearray(open(base, 'rb').read()); orig = open(origf, 'rb').read(); antes = bytes(img)
    os.makedirs(pasta, exist_ok=True)
    assert not any(img[INI:FIM]), 'o meio do QR B nao esta livre'
    for t, f, _, _ in TROCAS:
        o = t + 16 * 4 - B
        assert img[o:o + 4] == orig[o:o + 4] == struct.pack('<I', f), 'tabela diferente em %#x' % t
    o = CATS - B
    assert img[o:o + 14] == orig[o:o + 14] == CATS_ANTES, 'teste de categoria diferente'
    for run in (0x105A0, 0x734, 0x792, 0x10328, 0x10388, 0x10914):   # leitura, malloc, free, bloco do registro, mapa, gravacao
        assert img[run + 0x1C:run + 0x1C + 16] == orig[run + 0x1C:run + 0x1C + 16], 'rotina de fabrica alterada %#x' % run
    ld, elf, raw = (os.path.join(pasta, 'botoes.' + e) for e in ('ld', 'elf', 'bin'))
    open(ld, 'w').write('SECTIONS { . = %#x; .tudo : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(COMMON) . = ALIGN(4); } '
                        '/DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % (B + INI))
    subprocess.run([BIN + 'gcc.exe', '-mcpu=cortex-m7', '-mthumb', '-mfloat-abi=hard', '-mfpu=fpv5-d16', '-Os', '-ffreestanding', '-fno-builtin',
                    '-fno-common', '-fno-jump-tables', '-Wall', '-Werror', '-nostdlib', '-nostartfiles', '-Wl,-e,b16_total', '-T', ld, '-o', elf]
                   + ['-D%s=%#x' % (m, f) for _, f, m, _ in TROCAS if m] + [os.path.join(AQUI, 'slot_botoes.c')], check=True)
    subprocess.run([BIN + 'objcopy.exe', '-O', 'binary', '--set-section-flags', '.tudo=alloc,load,contents', elf, raw], check=True)
    cod = open(raw, 'rb').read(); cod += bytes(-len(cod) % 4)
    nm = subprocess.run([BIN + 'nm.exe', elf], capture_output=True, text=True, check=True).stdout
    assert not [l for l in nm.splitlines() if ' U ' in l], nm
    sim = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines()}
    print('codigo e memoria: %d bytes em %#x (livre %d)' % (len(cod), B + INI, FIM - INI))
    assert len(cod) <= FIM - INI and max(sim.values()) < B + INI + len(cod)
    img[INI:INI + len(cod)] = cod
    for t, _, _, n in TROCAS: struct.pack_into('<I', img, t + 64 - B, sim[n] | 1)
    novo = struct.pack('<H', 0x4620) + bl(CATS + 2, sim['b16_categoria'] & ~1)               # mov r0, r4; bl
    novo += struct.pack('<H', 0xB900 | ((0x80E2052C - (CATS + 6 + 4)) >> 1) << 3)            # cbnz r0, 0x80E2052C
    novo += struct.pack('<H', 0xE000 | (0x80E2056E - (CATS + 8 + 4)) >> 1) + b'\x00\xbf' * 2  # b 0x80E2056E; nop
    assert len(novo) == 14; img[o:o + 14] = novo
    ok = [(INI, FIM), (o, o + 14)] + [(t + 64 - B, t + 68 - B) for t, _, _, _ in TROCAS]
    assert all(any(a <= i < b for a, b in ok) for i in range(len(img)) if img[i] != antes[i]) and len(img) == len(antes)
    open(saida, 'wb').write(img)
    print('sha256', hashlib.sha256(img).hexdigest())


main()
