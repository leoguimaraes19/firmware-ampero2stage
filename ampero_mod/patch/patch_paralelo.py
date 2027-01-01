"""Split At + Parallel: as cadeias A e B podem se juntar no meio e seguir em serie. NAO TESTADO NO APARELHO.
Refaz: a rotina das marcas (0x4BE0C, patch/paralelo.c), as caves dos dois nucleos de som e as validacoes do preset.
Conserta tambem os patches de fabrica com Mixer ou com duas entradas, que a v4..v30 tratavam como cadeia dupla.
uso: python -I patch_paralelo.py <image.bin base> <image.bin original V1.7.0> <image.bin saida> <pasta de trabalho>"""
import os, struct, subprocess, sys
S3 = 0x5117C0; K = 0x5F7
BIN = r'C:\analog\cces\3.1.0\ARM\arm-none-eabi\bin\arm-none-eabi-'
AQUI = os.path.dirname(os.path.abspath(__file__))
H = bytes.fromhex
CORES = [dict(ini=0x2928, fim=0x5E5C78, bloco=0x80BFBB90, buf=0x2C5C98, split=0x25CD1C),
         dict(ini=0x5E5C78, fim=0xB14CDC, bloco=0x80F10C60, buf=0x2C2A08, split=0x2C1A08)]
sw = lambda b: b''.join(b[i:i + 2][::-1] for i in range(0, len(b), 2))
swa = lambda byte: 0x800000 + (byte - 0x80A00000) // 2
ab = lambda op, v: H(op) + struct.pack('>I', v & 0xFFFFFFFF)
jump = lambda de, para: H('073e00') + ((para - de) & 0xFFFFFF).to_bytes(3, 'big')
NOP = H('0001')


def mcu(img, orig, pasta):
    os.makedirs(pasta, exist_ok=True); o, e = os.path.join(pasta, 'par.o'), os.path.join(pasta, 'par.elf')
    subprocess.run([BIN + 'gcc', '-mcpu=cortex-m7', '-mthumb', '-Os', '-ffreestanding', '-fno-common', '-Wall', '-Wno-array-bounds', '-c',
                    os.path.join(AQUI, 'paralelo.c'), '-o', o], check=True)
    subprocess.run([BIN + 'ld', '-Ttext=0x4BE0C', '--defsym=nucleos=0x49E55', '--defsym=resto=0x4A4DD', '-e', 'marcas', o, '-o', e], check=True)
    subprocess.run([BIN + 'objcopy', '-O', 'binary', '-j', '.text', e, e + '.bin'], check=True)
    c = open(e + '.bin', 'rb').read(); a = 0x4BE0C + 0x1C; tam = 0x4C08C - 0x4BE0C
    assert len(c) <= tam, len(c)
    v = bytearray(orig[a:a + tam]); v[0x64:0x98] = img[a + 0x64:a + 0x98]   # a v25 so mexeu neste trecho
    assert bytes(v) == bytes(img[a:a + tam]), 'rotina das marcas diferente'
    img[a:a + tam] = c + bytes(tam - len(c))
    print('marcas: %d de %d bytes' % (len(c), tam))
    # a rotina dos nucleos so contava o Split no inicio com o campo 0; a marca ja basta (o campo agora leva a geometria)
    for ad, de, para in ((0x49E78, '78b9', '00bf'),              # cbnz r0 -> nop
                         (0x26F96, '0a28', '0b28'),              # Split ao carregar: ate 11
                         (0x2FEEE, '0b28', '0c28'),              # Split ao mudar: ate 11
                         (0x2DF7E, '0728', '1728'),              # Mixer ao mudar: ate 22
                         (0x26FAE, '0628', '1628')):             # Mixer ao carregar: ate 22
        q = ad + 0x1C
        assert img[q:q + 2] == H(de), (hex(ad), img[q - 6:q + 6].hex())
        img[q:q + 2] = H(para)
    # lista de 12 (0x10C6C): com a juncao nova e 0..11. ldrsb r3,Mixer; ldrsb r1,Split; se Mixer > 6 ou Split > 6, r1 = 6; copia 0..r1-1
    q = 0x10C6C + 0x1C
    assert img[q:q + 28] == H('002390f95419062900dd0621994205ddb35401330132f9e700bf00bf')
    img[q:q + 28] = H('90f9553990f95419062b01dc062900dd0621914202ddb2540132fae7')


def dsp(img, n, c):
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
    VS, VO = b0 + 0x164, b0 + 0x168
    velho = sw(bytes(img[p0:p0 + 0x50])); q = len(velho)
    while velho[q - 2:q] == NOP: q -= 2
    assert velho[q - 6:q - 3] == H('073e00') and velho[:6] == ab('1a52', c['split'])
    d = int.from_bytes(velho[q - 3:q], 'big'); d -= (d >> 23) << 24
    cmp_ = csw + (q - 6) // 2 + d                                # volta: logo depois da comparacao
    campo = lambda bit: ab('1a52', c['split']) + H('703f0a3f') + ab('1604', K) + H('717e013f') + H({0: '023e08100022', 4: '023e08100422', 8: '023e08100822'}[bit])
    x256, i4 = H('023e00000822'), H('703f0a3f')
    cod = b''.join([campo(4), x256, i4, ab('1604', c['buf']), ab('1114', VS),
                    campo(8), x256, i4, ab('1604', c['buf']), ab('1114', VO), campo(0), H('727f0100a042')])
    cod += jump(csw + len(cod) // 2, cmp_)
    # mistura na saida: a fabrica espera o fim da A no buffer 5 (e o da B no 11). Copia o fim da A para la.
    ini2 = csw + len(cod) // 2
    achados = []                                                 # i5 = saida A, seguido de i2 = barramento: so a mistura final
    for t, p, q in blocos:
        d = bytes(img[p:p + q]); alvo, z = sw(ab('1015', VO)), -1
        while (z := d.find(alvo, z + 1)) >= 0:
            if d[z + 6:z + 8] == sw(H('0f12')): achados.append((swa(t + z), p + z))
    assert len(achados) == 1, achados
    site, ps = achados[0]
    b5 = c['buf'] + 0x500
    sai = b''.join([campo(8), x256, H('703f09bf'), ab('1603', c['buf']), ab('0f15', b5), H('0c0040800006'),
                    H('57be01000000'), H('5bbe81000000'), NOP, NOP, ab('0f15', b5), ab('1115', VO)])
    cod += sai; cod += jump(csw + len(cod) // 2, site + 3)
    assert len(cod) <= 0x160, len(cod)
    img[p0:p0 + 0x160] = sw(cod + NOP * ((0x160 - len(cod)) // 2))
    img[ps:ps + 6] = sw(jump(site, ini2))
    print('nucleo %d: cave %d de 352 bytes, saida em %06x' % (n + 1, len(cod), site))


def main():
    img = bytearray(open(sys.argv[1], 'rb').read()); orig = open(sys.argv[2], 'rb').read(); antes = bytes(img)
    mcu(img, orig, sys.argv[4])
    for n, c in enumerate(CORES): dsp(img, n, c)
    open(sys.argv[3], 'wb').write(img)
    print('%d bytes mudaram' % sum(x != y for x, y in zip(antes, img)))


main()
