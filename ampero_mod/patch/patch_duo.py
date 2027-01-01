"""Bloco 2 em 1 (T1meL1ne + B1gSky) no lugar do Tape Delay S: som, nome, botoes e consumo.
Aplicar por ultimo, sobre imagem que ja tenha T1meL1ne, B1gSky e patch_tipo_nomes.py.
O codigo novo ocupa so create/destroy/process do Tape Delay S; a funcao seguinte (0x83AAC2 / 0x9D3772) e usada por outro delay.
uso: python -I patch/patch_duo.py <entrada.bin> <saida.bin> <pasta>"""
import os, re, struct, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(RAIZ, 'plataforma')); import construir as c
g = c.g
CAT, IDX = 10, 8
ORIG = ((0x83a4f4, 0x83a659, 0x83a669), (0x9d31a4, 0x9d3309, 0x9d3319))      # Tape Delay S
FIM = (0x83aa50, 0x9d3700)                                                 # logo depois do rframe do process

def aplicar(img, work, log=print):
    img = bytearray(img)
    for n in (0, 1):
        fn = tuple(c.funcoes(img, n, CAT, IDX))
        assert fn == ORIG[n], 'Tape Delay S nao esta como no original: %r' % (fn,)
        C = dict(g.CORES[n], fn=fn, prox=FIM[n])
        a = g.byteaddr(FIM[n]) - 2; p = g.localizar(img, C, a, 2)
        assert img[p:p+2] == b'\x01\x19', 'o fim do process nao e um rframe: %s' % img[p:p+2].hex()
        g.SOURCES[:] = [os.path.join(RAIZ, 'target', 'ampero2-stage', 'duo.c')]
        g.FLAGS[:] = ['-DNUCLEO2=0x07fef928u'] if n else []
        secs, syms, (ini, fim) = g.construir(n, C, work)
        for nome, addr, data in secs:
            if nome == 'code':
                addr, data = g.byteaddr(addr), b''.join(data[i:i+2][::-1] for i in range(0, len(data), 2))
            assert ini <= addr and addr + len(data) <= fim
            p = g.localizar(img, C, addr, len(data)); img[p:p+len(data)] = data
            log('nucleo %d: %s %d de %d bytes' % (n + 1, nome, len(data), fim - ini))
        for k, e in enumerate(g.ENTRADAS):
            m = re.findall(r'(?m)^\s*%s\s*=\s*(0x[0-9A-Fa-f]+);' % re.escape(e), syms); assert len(m) == 1
            struct.pack_into('<I', img, c.tabela(img, n, CAT, k, IDX), int(m[0], 16))
    return bytes(img)

NOME = b'T1me+Sky'
CUSTO_DLY, CUSTO = 0xb8dc4, 305.0       # ciclos no simulador (pico 52445), na mesma reta de Digital Delay S, Studio e Combo Spring
FORM, N_IDS = 0xE81A0, 55               # lista de IDs dos delays; depois, 31 formatadores de texto por efeito
FORM_RVB, N_RVB = 0xFD320, 26
TEXTOS = 0x35ED5C + 62535 - 0x80        # fim do espaco do QR B, depois do patch_tipo_nomes.py
#          rotulo      passo min   max  padrao
BOTOES = (('Dly Mix',  1,    0,  100,   35), ('Time',     1, 40, 1200, 380), ('Feedback', 1, 0, 100, 35),
          ('Dly Type', 1,    0,    5,    0), ('Dly Tone', 1,  0,  100,  60), ('Mod',      1, 0, 100, 30),
          ('Rev Type', 1,    0,    5,    2), ('Rev Mix',  1,  0,  100,  25), ('Decay',    1, 0, 100, 50),
          ('Rev Tone', 1,    0,  100,   60), ('Sync',     1,  0,    1,   0), ('Trail',    1, 0,   1,  1))
NUMERO = 0x35D81

def tela(img, log=print):
    img = bytearray(img); m = c.Mcu(img)
    ident, passo, nomes, b = m.efeito(CAT, IDX)
    assert ident == 0x0b000021 and [x['nome'] for x in b] == ['Mix', 'Time', 'Feedback', 'Time R%', 'Spread', 'Wow & Flutter', 'Age',
        'Scrape', 'Drive', 'Level', 'Sync', 'Trail'], 'botoes diferentes do original'
    linha = lambda lista, n, i: lista + 4 * n + 0x7C * struct.unpack_from('<%dI' % n, img, lista).index(i)
    L = linha(FORM, N_IDS, ident)
    td = struct.unpack_from('<I', img, linha(FORM, N_IDS, 0x0B00002A) + 12)[0]
    tr = struct.unpack_from('<I', img, linha(FORM_RVB, N_RVB, 0x0C000017) + 12)[0]
    assert td != NUMERO and tr != NUMERO, 'falta o patch_tipo_nomes.py'
    a, = m.textos('Tape Delay S'); assert len(NOME) <= 12
    img[a:a+12] = NOME.ljust(12, b'\0')
    t = (TEXTOS + 3) & ~3; assert not any(img[t-8:TEXTOS + 0x80]), 'espaco dos rotulos ocupado'
    for i, (r, *v) in enumerate(BOTOES):
        if r != b[i]['nome']:
            achado = [x for x in m.textos(r) if x >= 0x400000]
            if achado: q = achado[0]
            else:
                q = t; img[t:t+len(r)] = r.encode(); t += (len(r) + 4) & ~3
            struct.pack_into('<I', img, nomes - c.B + 4 * i, c.B + q)
        for k, x in enumerate(v): struct.pack_into('<f', img, passo - c.B + 4 * (k * 12 + i), x)
    assert t <= TEXTOS + 0x80
    for col, f in ((3, td), (6, tr)): struct.pack_into('<I', img, L + 4 * col, f)
    assert struct.unpack_from('<f', img, CUSTO_DLY + 4 * IDX)[0] == 112.0 and struct.unpack_from('<f', img, CUSTO_DLY + 68)[0] == 110.0
    struct.pack_into('<f', img, CUSTO_DLY + 4 * IDX, CUSTO)
    log('tela: %s, consumo %g' % (NOME.decode(), CUSTO))
    return bytes(img)

if __name__ == '__main__':
    s = open(sys.argv[1], 'rb').read(); r = tela(aplicar(s, os.path.abspath(sys.argv[3])))
    assert len(r) == len(s); open(sys.argv[2], 'wb').write(r)
    print('bytes mudados', sum(x != y for x, y in zip(s, r)))
