"""Telas Patch e Stomp/Cadeia novas (estilo prototipo_ui), escrita em C (patch/ui). NAO TESTADO NO APARELHO.
- Codigo em C no lugar do QR code A (220x220, tela Sobre), que vira um quadrado liso (docs/ui/ESPACO-LIVRE.md).
- Gancho da tela 2 (docs/ui/TELA-PATCH.md): 2 ponteiros do tratador + o bl GUI_Exec do fim da atualiza.
uso: python -I patch_ui_patch.py <image.bin base> <image.bin saida> <image.bin original V1.7.0> <pasta de trabalho> [-Dflags]"""
import hashlib, os, struct, subprocess, sys

B = 0x80DB3AD0
BIN = r'C:\analog\cces\3.1.0\ARM\arm-none-eabi\bin\arm-none-eabi-'
UI = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ui')
QR, QR_W, QR_H, QR_TAM = 0x34F958, 220, 220, 62447
DADOS, DADOS_FIM = 0x362000, 0x36D000              # tabelas e textos: meio vazio do QR B (o comeco e' do fav_aba, o fim do tipo_nomes e do duo)
LIVRE = 0x34FD18                                    # inicio do codigo (alinhado a 8), exec 0x811037E8
CB_LIT = (0x64040, 0x6448C)                         # literais do tratador 0x80E4D975
CB3_LIT, BL_EXEC3 = 0x547D4, 0x5814A                 # tela 3 (Stomp/Cadeia): literal 0x80E484C5 e bl GUI_Exec do fim da atualiza
CB13_LIT, BL_EXEC13 = (0x52494, 0x52BA8), 0x52B98       # tela 13 (escolha de efeito): 2 literais 0x80E4784D e bl do fim da atualiza
CB5_LIT, BL_EXEC5 = (0x5BDB8, 0x5C08C), 0x5C082          # tela 5 (FS SETTINGS): 2 literais 0x80E50AC5 e bl GUI_Exec
CB10_LIT, BL_EXEC10 = (0x696BC, 0x69C2C), 0x69C22        # tela 10 (afinador): 2 literais 0x80E506F9 e bl GUI_Exec
BL_MED10 = (0x69AB4, 0x69B2A)                       # tela 10: 2 bl do medidor de fabrica (0x80E3F7C0)
# (nome, literais do tratador, tratador de fabrica, bl GUI_Exec do fim da atualiza)
MAIS = [('22', (0x5F584, 0x60BF0), 0x80E4B9B5, 0x60BE6),      # looper
        ('27', (0x5F81C, 0x5F928), 0x80E51905, 0x5F91C)]      # botoes do looper
# telas trocadas pela tabela: (nome, literais do tratador, tratador, entrada na tabela, id, atualiza de fabrica)
TABELA = [('14', (0x5C784, 0x5E46C), 0x80E4A9DD, 0xA9644 + 16 * 10, 14, 0x80E11B31),   # Global
          ('19', (0x5CBC8, 0x5D70C), 0x80E4AFC5, 0xA9644 + 16 * 14, 19, 0x80E10F51),   # EQ global
          ('17', (0x5AD14, 0x5B610), 0x80E4A375, 0xA9644 + 16 * 15, 17, 0x80E0F069),   # Sistema
          ('16', (0x669E0, 0x67034), 0x80E4ED11, 0xA9644 + 16 * 13, 16, 0x80E1A895),  # salvar / teclado
          ('11', (0x53598, 0x53A48), 0x80E46E65, 0xA9644 + 16 * 7, 11, 0x80E07179),   # janelas: BPM, cena, salvar, modelo
          ('12', (0x69E28, 0x6A2F0), 0x80E55FE1, 0xA9644 + 16 * 8, 12, 0x80E1DB99),    # volume de saida
          ('25', (0x64BE8, 0x64EAC), 0x80E53AFD, 0xA9644 + 16 * 24, 25, 0x80E18819),  # lista de patches
          ('15', (0x53EC4, 0x542D4), 0x80E47F01, 0xA9644 + 16 * 12, 15, 0x80E07C91),   # bateria
          ('9', (0x659CC, 0x65B00), 0x80E4E62D, 0xA9644 + 16 * 9, 9, 0x80E1954D),      # troca de banco
          ('4', (0x654B4, 0x65668), 0x80E4E30D, 0xA9644 + 16 * 5, 4, 0x80E190D1),       # ajustes do patch
          ('6', (0x6660C, 0x66854), 0x80E4E8C9, 0xA9644 + 16 * 16, 6, 0x80E1A109),      # parametro dos knobs
          ('7', (0x597A8, 0x59F18), 0x80E49DC5, 0xA9644 + 16 * 17, 7, 0x80E0D5D9),      # pedal de expressao
          ('28', (0x5BB80, 0x5BC98), 0x80E513C5, 0xA9644 + 16 * 27, 28, 0x80E0F67D),   # MIDI do footswitch
          ('29', (0x65034, 0x65268), 0x80E54299, 0xA9644 + 16 * 28, 29, 0x80E18C3D),   # MIDI do patch
          ('8', (0x58A74, 0x58DC0), 0x80E49B41, 0xA9644 + 16 * 19, 8, 0x80E0C7A5),      # calibrar pedal de expressao
          ('21', (0x53080, 0x53278), 0x80E46A3D, 0xA9644 + 16 * 25, 21, 0x80E06CDD),   # buscar Bluetooth
          ('30', (0x68F88, 0x693D8), 0x80E4FF7D, 0xA9644 + 16 * 29, 30, 0x80E1CAB9)]   # Sound Clone
# listas de 'mostrar' do Sound Clone por etapa: os textos de fabrica dao lugar ao 0x803 (repetir nao faz mal)
LISTAS30 = [(0x206B34, 15), (0x206B70, 5), (0x206B84, 11)]
FORA30 = {0x801, 0x802, 0x80F, 0x811, 0x812, 0x813, 0x819}
CB30P_LIT = 0x89D94                                            # janela de avisos do Sound Clone
BL_EXEC = 0x64942                                   # bl GUI_Exec (atalho exec 0x80E003A2) no fim da atualiza


def bl(origem, destino):
    d = destino - (origem + 4)
    assert -(1 << 24) <= d < (1 << 24) and not d & 1
    s = d >> 24 & 1
    i1, i2 = d >> 23 & 1, d >> 22 & 1
    j1, j2 = (~i1 ^ s) & 1, (~i2 ^ s) & 1
    return struct.pack('<HH', 0xF000 | s << 10 | (d >> 12 & 0x3FF), 0xD000 | j1 << 13 | j2 << 11 | (d >> 1 & 0x7FF))


def main():
    base, saida, origf, pasta = sys.argv[1:5]
    extra = sys.argv[5:]                            # ex.: -DTESTE_FONTES (so para o emulador)
    img = bytearray(open(base, 'rb').read())
    orig = open(origf, 'rb').read()
    os.makedirs(pasta, exist_ok=True)

    # 1. bytes originais (V1.7.0) antes de mudar
    assert img[QR:QR + QR_TAM] == orig[QR:QR + QR_TAM], 'QR code diferente da V1.7.0'
    for o in CB_LIT:
        assert img[o:o + 4] == orig[o:o + 4] == bytes.fromhex('75d9e480'), 'literal do tratador diferente em %#x' % o
    assert img[BL_EXEC:BL_EXEC + 4] == orig[BL_EXEC:BL_EXEC + 4] == bytes.fromhex('e7f7c6ff')
    assert bl(B + BL_EXEC, 0x80E003A2) == bytes.fromhex('e7f7c6ff'), 'decodificacao do bl GUI_Exec'

    assert img[CB3_LIT:CB3_LIT + 4] == orig[CB3_LIT:CB3_LIT + 4] == bytes.fromhex('c584e480'), 'literal do tratador da tela 3'
    assert img[BL_EXEC3:BL_EXEC3 + 4] == orig[BL_EXEC3:BL_EXEC3 + 4] == bl(B + BL_EXEC3, 0x80E003A2), 'bl GUI_Exec da tela 3'

    for o in CB13_LIT:
        assert img[o:o + 4] == orig[o:o + 4] == bytes.fromhex('4d78e480'), 'literal do tratador da tela 13'
    assert img[BL_EXEC13:BL_EXEC13 + 4] == orig[BL_EXEC13:BL_EXEC13 + 4] == bl(B + BL_EXEC13, 0x80E0032A), 'bl do fim da tela 13'

    for o in CB5_LIT:
        assert img[o:o + 4] == orig[o:o + 4] == bytes.fromhex('c50ae580'), 'literal do tratador da tela 5'
    assert img[BL_EXEC5:BL_EXEC5 + 4] == orig[BL_EXEC5:BL_EXEC5 + 4] == bl(B + BL_EXEC5, 0x80E003A2), 'bl GUI_Exec da tela 5'

    for o in CB10_LIT:
        assert img[o:o + 4] == orig[o:o + 4] == struct.pack('<I', 0x80E506F9), 'literal do tratador da tela 10'
    assert img[BL_EXEC10:BL_EXEC10 + 4] == orig[BL_EXEC10:BL_EXEC10 + 4] == bl(B + BL_EXEC10, 0x80E003A2), 'bl GUI_Exec da tela 10'
    for o in BL_MED10:
        assert img[o:o + 4] == orig[o:o + 4] == bl(B + o, 0x80E3F7C0), 'bl do medidor da tela 10'

    for n, lits, fab, ex_bl in MAIS:
        for o in lits:
            assert img[o:o + 4] == orig[o:o + 4] == struct.pack('<I', fab), 'literal do tratador da tela ' + n
        assert img[ex_bl:ex_bl + 4] == orig[ex_bl:ex_bl + 4] == bl(B + ex_bl, 0x80E003A2), 'bl GUI_Exec da tela ' + n

    for n, lits, fab, ent, idt, atu in TABELA:
        for o in lits:
            assert img[o:o + 4] == orig[o:o + 4] == struct.pack('<I', fab), 'literal do tratador da tela ' + n
        assert img[ent:ent + 16] == orig[ent:ent + 16] and struct.unpack_from('<I', img, ent)[0] == idt \
            and struct.unpack_from('<I', img, ent + 12)[0] == atu, 'tabela de telas ' + n

    # 2. QR A vira cor solida (#1C1C1E opaco; pixel R,G,B,A com A=0 opaco)
    px, n, fluxo = bytes((0x1C, 0x1C, 0x1E, 0)), QR_W * QR_H, bytearray()
    while n:
        k = min(n, 254); fluxo += bytes((k,)) + px; n -= k
    assert QR + len(fluxo) <= LIVRE
    img[QR:QR + QR_TAM] = bytes(fluxo) + bytes(QR_TAM - len(fluxo))
    fim = QR + QR_TAM

    # 3. compilar e ligar o C em endereco fixo
    onde = B + LIVRE
    ld = os.path.join(pasta, 'ui.ld'); elf = os.path.join(pasta, 'ui.elf'); raw = os.path.join(pasta, 'ui.bin')
    open(ld, 'w').write('SECTIONS { . = %#x; .tudo : { *(.text*) *(.data*) *(.bss*) *(COMMON) . = ALIGN(4); } '
                        '. = %#x; .tabelas : { *(.rodata*) . = ALIGN(4); } '
                        '/DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % (onde, B + DADOS))
    fontes = [os.path.join(UI, f) for f in ('pedal.c', 'tela_comum.c', 'tela_patch.c')]
    subprocess.run([BIN + 'gcc.exe', '-mcpu=cortex-m7', '-mthumb', '-mfloat-abi=soft', '-Os', '-ffreestanding', '-fno-builtin',
                    '-fno-jump-tables', '-fno-common', '-Wall', '-Werror', '-nostdlib', '-nostartfiles', '-T', ld, '-o', elf] + extra
                   + fontes, check=True)
    subprocess.run([BIN + 'objcopy.exe', '-O', 'binary', '-j', '.tudo', elf, raw], check=True)
    cod = open(raw, 'rb').read()
    subprocess.run([BIN + 'objcopy.exe', '-O', 'binary', '-j', '.tabelas', elf, raw], check=True)
    tab = open(raw, 'rb').read()
    assert len(tab) <= DADOS_FIM - DADOS and not any(img[DADOS:DADOS_FIM]), 'espaco das tabelas ocupado'
    img[DADOS:DADOS + len(tab)] = tab
    print('tabelas %d bytes em %#x (livre %d)' % (len(tab), B + DADOS, DADOS_FIM - DADOS))
    nm = subprocess.run([BIN + 'nm.exe', elf], capture_output=True, text=True, check=True).stdout
    sim = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines() if len(l.split()) == 3}
    und = [l for l in nm.splitlines() if l.split()[0] == 'U']
    assert not und, 'simbolos indefinidos: %s' % und
    print('codigo+dados %d bytes em %#x (livre %d)' % (len(cod), onde, fim - LIVRE))
    assert len(cod) <= fim - LIVRE, 'nao cabe'
    assert img[LIVRE:LIVRE + len(cod)] == bytes(len(cod))
    img[LIVRE:LIVRE + len(cod)] = cod

    # 4. ganchos
    cb, ex = sim['meu_cb'] | 1, sim['meu_exec'] & ~1
    for o in CB_LIT:
        img[o:o + 4] = struct.pack('<I', cb)
    img[BL_EXEC:BL_EXEC + 4] = bl(B + BL_EXEC, ex)
    img[CB3_LIT:CB3_LIT + 4] = struct.pack('<I', sim['meu_cb3'] | 1)
    assert img[0x4A268 + 0x1C:0x4A304 + 0x1C] == orig[0x4A268 + 0x1C:0x4A304 + 0x1C] and orig[0x4A268 + 0x1C:0x4A270 + 0x1C] == bytes.fromhex('2de9f04100240025'), 'funcao do uso do DSP diferente'
    for a in (0x80E09CCC, 0x80E09E04, 0x80E09EF4, 0x80E0A0CE, 0x80E0A500, 0x80E49098):       # layout da cadeia
        o = a - B
        assert img[o:o + 4] == orig[o:o + 4] == bl(a, 0x80E01A20), 'chamada do layout em %#x' % a
        img[o:o + 4] = bl(a, sim['meu_layout3'] & ~1)
    for a in (0x80E084E4, 0x80E08752):                  # knobs 1-3 na tela 3: aumenta e diminui
        o = a - B
        assert img[o:o + 4] == orig[o:o + 4] == bl(a, 0x80E1E660), 'chamada dos knobs em %#x' % a
        img[o:o + 4] = bl(a, sim['meu_knob3'] & ~1)
    img[BL_EXEC3:BL_EXEC3 + 4] = bl(B + BL_EXEC3, sim['meu_exec3'] & ~1)
    for o in CB13_LIT:
        img[o:o + 4] = struct.pack('<I', sim['meu_cb13'] | 1)
    img[BL_EXEC13:BL_EXEC13 + 4] = bl(B + BL_EXEC13, sim['meu_exec13'] & ~1)
    for o in CB5_LIT:
        img[o:o + 4] = struct.pack('<I', sim['meu_cb5'] | 1)
    img[BL_EXEC5:BL_EXEC5 + 4] = bl(B + BL_EXEC5, sim['meu_exec5'] & ~1)
    for o in CB10_LIT:
        img[o:o + 4] = struct.pack('<I', sim['meu_cb10'] | 1)
    img[BL_EXEC10:BL_EXEC10 + 4] = bl(B + BL_EXEC10, sim['meu_exec10'] & ~1)
    for o in BL_MED10:
        img[o:o + 4] = bl(B + o, sim['meu_medidor10'] & ~1)
    for n, lits, fab, ex_bl in MAIS:
        for o in lits:
            img[o:o + 4] = struct.pack('<I', sim['meu_cb' + n] | 1)
        img[ex_bl:ex_bl + 4] = bl(B + ex_bl, sim['meu_exec' + n] & ~1)
    for n, lits, fab, ent, idt, atu in TABELA:
        for o in lits:
            img[o:o + 4] = struct.pack('<I', sim['meu_cb' + n] | 1)
        img[ent + 12:ent + 16] = struct.pack('<I', sim['at' + n] | 1)
    assert img[CB30P_LIT:CB30P_LIT + 4] == struct.pack('<I', 0x80E4977D)
    img[CB30P_LIT:CB30P_LIT + 4] = struct.pack('<I', sim['meu_cb30p'] | 1)
    for o, n in LISTAS30:
        ids = struct.unpack_from('<%dI' % n, img, o)
        assert ids[:2] == (0x803, 0x801) and all(0x801 <= i <= 0x81B for i in ids)
        img[o:o + 4 * n] = struct.pack('<%dI' % n, *(0x803 if i in FORA30 else i for i in ids))
    print('meu_cb %#x  meu_exec %#x' % (cb, ex))
    open(saida, 'wb').write(img)
    print('sha256 imagem', hashlib.sha256(img).hexdigest())


main()
