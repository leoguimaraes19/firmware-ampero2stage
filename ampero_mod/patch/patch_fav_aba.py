"""Item "Favorites" abaixo do None na tela MODULE/FX SELECT. NAO TESTADO NO APARELHO.
Aplica sobre qualquer imagem nossa da V1.7.0 (com ou sem FAV-COPY / UI-PATCH). So muda a secao do MCU:
- codigo (fav_aba.c) no lugar do QR code B da tela Sobre, que vira um quadrado liso;
- 10 chamadas da tela 13, 4 da tela 16 (teclado, para renomear) e 4 ponteiros (fonte, icones, cores e atualizacao da tela 13);
- 8o tipo de registro na flash (o mesmo do FAV-COPY-v2), se ainda nao houver.
uso: python -I patch_fav_aba.py <image.bin base> <image.bin saida> <image.bin original V1.7.0> <pasta de trabalho>"""
import hashlib, math, os, struct, subprocess, sys

B = 0x80DB3AD0
BIN = r'C:\analog\cces\3.1.0\ARM\arm-none-eabi\bin\arm-none-eabi-'
AQUI = os.path.dirname(os.path.abspath(__file__))
QR, QR_TAM, LIVRE = 0x35ED5C, 62535, 0x35F118           # QR B 220x220 (docs/ui/ESPACO-LIVRE.md)
CFG = 0xA9834
FONTE, PROP = 0x81058A20, 0x81058A14                    # fonte dos icones e a 1a faixa dela
CHAMADAS = [(0x80E06486, 0x80E05CC0, 'enche_esq'), (0x80E06490, 0x80E0567C, 'enche_meio'),
            (0x80E0649A, 0x80E057D0, 'enche_dir'), (0x80E3A2BA, 0x80E057D0, 'enche_dir'),
            (0x80E060E8, 0x80E05B6C, 'escolhe_esq'), (0x80E47D88, 0x80E05B6C, 'escolhe_esq'),
            (0x80E060F0, 0x80E055A4, 'escolhe_meio'), (0x80E47E26, 0x80E055A4, 'escolhe_meio'),
            (0x80E060F8, 0x80E05500, 'escolhe_dir'), (0x80E47EBE, 0x80E05500, 'escolhe_dir'),
            # teclado de nomes (tela 16)
            (0x80E1A8DC, 0x80E1AFA0, 'tec_monta'), (0x80E4F49A, 0x80E1AFA0, 'tec_monta'),
            (0x80E1A670, 0x80E1A4C0, 'tec_salva'), (0x80E1AEF0, 0x80E1A4C0, 'tec_salva')]
PONTEIROS = [(0x80E47C84, FONTE, 'estrela_fonte'), (0x80E47C88, 0x812684F4, 'icones'), (0x80E47C8C, 0x80FB52B4, 'cores'),
             (B + 0xa97a0, 0x80E062E9, 'atualiza')]          # atualizacao da tela 13, no registro de telas


def bl(origem, destino):
    d = destino - (origem + 4)
    assert -(1 << 24) <= d < (1 << 24) and not d & 1
    s, i1, i2 = d >> 24 & 1, d >> 23 & 1, d >> 22 & 1
    return struct.pack('<HH', 0xF000 | s << 10 | (d >> 12 & 0x3FF),
                       0xD000 | ((~i1 ^ s) & 1) << 13 | ((~i2 ^ s) & 1) << 11 | (d >> 1 & 0x7FF))


def estrela(orig):
    """copia da fonte de icones com mais um caractere (U+E000), contorno de estrela, 2 bits por ponto"""
    L, A, SS = 36, 55, 4                                 # largura, altura da fonte, superamostragem
    cx, cy = 17.5, 28.5
    pts = [(cx + r * math.sin(k * math.pi / 5), cy - r * math.cos(k * math.pi / 5))
           for k, r in ((k, 16.5 if k % 2 == 0 else 7.2) for k in range(10))]

    def tinta(x, y):                                     # perto de uma aresta = traco
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            t = max(0, min(1, ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / ((x2 - x1) ** 2 + (y2 - y1) ** 2)))
            if math.hypot(x - x1 - t * (x2 - x1), y - y1 - t * (y2 - y1)) < 1.15:
                return 1
        return 0
    bpl = (L + 3) // 4; dados = bytearray(bpl * A)
    for y in range(A):
        for x in range(L):
            n = sum(tinta(x + (i + .5) / SS, y + (j + .5) / SS) for i in range(SS) for j in range(SS))
            dados[y * bpl + x // 4] |= round(n / SS ** 2 * 3) << (6 - 2 * (x % 4))
    f = struct.unpack_from('<10I', orig, FONTE - B)
    assert f[7] == PROP and f[6] & 0xFF == A, 'fonte de icones diferente'
    return ('static const u8 estrela_px[] = {%s};\n'
            'static const struct { u8 x, avanco, bpl, z; const u8 *px; } estrela_info = {%d, %d, %d, 0, estrela_px};\n'
            'static const struct { u16 de, ate; const void *info; u32 prox; } estrela_faixa = {0xE000, 0xE000, &estrela_info, %#xu};\n'
            'const u32 estrela_fonte[10] = {%s};\n') % (
        ','.join(map(str, dados)), L, L, bpl, PROP,
        ','.join('(u32)&estrela_faixa' if i == 7 else '%#xu' % v for i, v in enumerate(f)))


def main():
    base, saida, origf, pasta = sys.argv[1:5]
    img, orig = bytearray(open(base, 'rb').read()), open(origf, 'rb').read()
    antes = bytes(img)
    os.makedirs(pasta, exist_ok=True)

    # 1. bytes originais antes de mudar
    assert img[QR:QR + QR_TAM] == orig[QR:QR + QR_TAM], 'QR code B ja foi alterado'
    for onde, alvo, _ in CHAMADAS:
        assert img[onde - B:onde - B + 4] == orig[onde - B:onde - B + 4] == bl(onde, alvo), 'chamada em %#x' % onde
    for onde, valor, _ in PONTEIROS:
        assert img[onde - B:onde - B + 4] == orig[onde - B:onde - B + 4] == struct.pack('<I', valor), 'ponteiro em %#x' % onde
    for a, z in ((0x80E05500, 0x80E06910), (0x80E4784C, 0x80E47EF8), (0x80E39300, 0x80E394D0), (0x80E3E2E4, 0x80E3E470),
                 (0x80E1A328, 0x80E1B144), (0x80E4ED10, 0x80E4F6DA)):
        assert img[a - B:z - B] == orig[a - B:z - B], 'a tela 13 ou a 16 ja foi alterada'
    novo_tipo = img[CFG + 8] == 7
    if novo_tipo:
        assert img[CFG:CFG + 48] == orig[CFG:CFG + 48] and img[CFG + 24:CFG + 26] == img[CFG + 40:CFG + 42] == b'\0\0'
    else:
        assert img[CFG + 8] == 8 and struct.unpack_from('<H', img, CFG + 24)[0] == 544 and struct.unpack_from('<H', img, CFG + 40)[0] == 100

    # 2. QR B vira cor solida (pixel R,G,B,A; A=0 opaco)
    px, n, fluxo = bytes((0x1C, 0x1C, 0x1E, 0)), 220 * 220, bytearray()
    while n:
        k = min(n, 254); fluxo += bytes((k,)) + px; n -= k
    assert QR + len(fluxo) <= LIVRE
    img[QR:QR + QR_TAM] = bytes(fluxo) + bytes(QR_TAM - len(fluxo))

    # 3. compilar e ligar em endereco fixo
    open(os.path.join(pasta, 'estrela.h'), 'w').write(estrela(orig))
    ld, elf, raw = (os.path.join(pasta, 'aba.' + e) for e in ('ld', 'elf', 'bin'))
    open(ld, 'w').write('SECTIONS { . = %#x; .tudo : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(COMMON) . = ALIGN(4); } '
                        '/DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % (B + LIVRE))
    subprocess.run([BIN + 'gcc.exe', '-mcpu=cortex-m7', '-mfpu=fpv5-sp-d16', '-mfloat-abi=softfp', '-mthumb', '-Os', '-ffreestanding',
                    '-fno-builtin', '-fno-jump-tables', '-fno-common', '-Wall', '-Werror', '-Wstack-usage=200', '-nostdlib', '-nostartfiles',
                    '-I', pasta, '-T', ld, '-o', elf, os.path.join(AQUI, 'fav_aba.c')], check=True)
    subprocess.run([BIN + 'objcopy.exe', '-O', 'binary', '--set-section-flags', '.tudo=alloc,load,contents', elf, raw], check=True)
    cod = open(raw, 'rb').read()
    nm = subprocess.run([BIN + 'nm.exe', elf], capture_output=True, text=True, check=True).stdout
    assert ' U ' not in nm, 'simbolos indefinidos'
    sim = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines()}
    livre = QR + QR_TAM - LIVRE
    assert len(cod) <= livre and not any(img[LIVRE:LIVRE + len(cod)])
    img[LIVRE:LIVRE + len(cod)] = cod

    # 4. ganchos, ponteiros e 8o tipo de registro
    for onde, _, f in CHAMADAS:
        img[onde - B:onde - B + 4] = bl(onde, sim[f] & ~1)
    for onde, valor, f in PONTEIROS:                     # o nm tira o bit Thumb: funcao leva + 1, dado nao
        img[onde - B:onde - B + 4] = struct.pack('<I', sim[f] | (f == 'atualiza'))
        assert (f == 'atualiza') == (valor & 1)
    if novo_tipo:
        img[CFG + 8] = 8
        struct.pack_into('<H', img, CFG + 24, 544)
        struct.pack_into('<H', img, CFG + 40, 100)

    permit = [(QR, QR + QR_TAM), (CFG, CFG + 48)] + [(o - B, o - B + 4) for o, _, _ in CHAMADAS + PONTEIROS]
    assert len(img) == len(antes)
    fora = [i for i in range(len(img)) if img[i] != antes[i] and not any(a <= i < z for a, z in permit)]
    assert not fora
    open(saida, 'wb').write(img)
    print('codigo+dados %d de %d bytes livres; 8o tipo %s; sha256 imagem %s' %
          (len(cod), livre, 'criado' if novo_tipo else 'ja existia', hashlib.sha256(img).hexdigest()))


main()
