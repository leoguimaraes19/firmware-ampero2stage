"""VFX na categoria certa: o reverb de seis modos entra em REVERB no lugar do "Silver Linings", com nome e botoes
proprios. O codigo fica no trecho do drive "Behemoth M" (sem referencias de fora), que passa a apontar para o
Tube Clipper. Os reverbs de fabrica compartilham rotinas entre si, por isso o codigo deles nao e tocado.
Parte da imagem descompactada da DIVISAO-v6 e recusa qualquer outra.
uso: python -I patch_vfx_rvb.py <image_v6.bin> <image_saida.bin> <pasta_de_trabalho>
NAO TESTADO NO APARELHO.
"""
import hashlib, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import patch_vfx_gain as g

IDX = 12                                    # "Silver Linings" em REVERB (indice no DSP)
TAB_RVB = [(0x8061F1E8, 0x8061F220, 0x8061F258), (0x8860EB10, 0x8860EB48, 0x8860EB80)]
TUBE = [(0x85c3a6, 0x85c518, 0x85c528), (0x9f5056, 0x9f51c8, 0x9f51d8)]
BASE_MCU = 0x80DB3AD0                       # endereco de execucao do offset 0 da imagem
ID_MATRIZ, NOMES, LINHA = 0x80e8c6a4, 0x80e8cf20, 0x118
NOME = (b'Silver Linings', b'Seis Ambientes')
BOTOES_ANTES = ['Mix', 'Pre Delay', 'Decay', 'Low Damp', 'Hi Damp', 'Mod', 'Trail']
BOTOES = [('Mix', 0, 100, 25), ('Pre Delay', 0, 300, 20), ('Decay', 0, 100, 50), ('Type', 0, 5, 2),
          ('Tone', 0, 100, 60), ('Mod', 0, 100, 30), ('Trail', 0, 1, 1)]

def mcu(img):
    w = lambda a: struct.unpack_from('<I', img, a - BASE_MCU)[0]
    txt = lambda a: bytes(img[a - BASE_MCU:a - BASE_MCU + 40]).split(b'\0')[0]
    assert w(ID_MATRIZ + 4 * IDX) == 0xc000017, 'ID do reverb nao confere'
    nomes = w(NOMES + 4 * IDX)
    n = len(BOTOES)
    step = w(NOMES - 4 * LINHA + 4 * IDX)
    assert (nomes - step) // 16 == n
    assert [txt(w(nomes + 4 * i)).decode() for i in range(n)] == BOTOES_ANTES, 'botoes originais nao conferem'
    # nome do efeito: a cadeia e unica na imagem e o novo nome tem o mesmo tamanho
    pos = [m.start() for m in re.finditer(rb'\0%s\0' % re.escape(NOME[0]), bytes(img[:0x4b6000]))]
    assert len(pos) == 1 and len(NOME[0]) == len(NOME[1])
    img[pos[0] + 1:pos[0] + 1 + len(NOME[1])] = NOME[1]
    # nomes dos botoes: reaproveita textos que o firmware ja tem
    for i, (nome, lo, hi, d) in enumerate(BOTOES):
        if nome != BOTOES_ANTES[i]:
            achados = [m.start() + 1 for m in re.finditer(rb'\0%s\0' % nome.encode(), bytes(img[0x400000:0x4b6000]))]
            assert achados, nome
            struct.pack_into('<I', img, nomes - BASE_MCU + 4 * i, BASE_MCU + 0x400000 + achados[0])
        for k, v in enumerate((1, lo, hi, d)):              # passo, minimo, maximo, padrao
            struct.pack_into('<f', img, step - BASE_MCU + 4 * (k * n + i), v)
        print('   botao %d: %-9s %g..%g (padrao %g)' % (i + 1, nome, lo, hi, d))

def main(src, dst, work):
    img = bytearray(open(src, 'rb').read()); tam = len(img)
    if hashlib.sha256(img).hexdigest() != g.V6_SHA256:
        raise SystemExit('imagem inesperada: so aplica sobre a DIVISAO-v6')
    g.SOURCES[1] = os.path.join(g.ROOT, 'efeitos', 'reverb.c')
    g.FLAGS[:] = ['-DAMPERO_RAW']
    for n, (c, (fn, prox)) in enumerate(zip(g.CORES, g.OUTROS[36])):
        c.update(fn=fn, prox=prox)
        drv = [g.localizar(img, c, t + 4 * 36, 4) for t in c['tab']]
        rvb = [g.localizar(img, c, t + 4 * IDX, 4) for t in TAB_RVB[n]]
        assert tuple(struct.unpack_from('<I', img, p)[0] for p in drv) == fn, 'tabela de drives nao confere'
        assert all(0x800000 < struct.unpack_from('<I', img, p)[0] < 0xc00000 for p in rvb)
        secs, syms, (ini, fim) = g.construir(n, c, work)
        for nome, addr, data in secs:
            if nome == 'code':
                addr, data = g.byteaddr(addr), b''.join(data[i:i+2][::-1] for i in range(0, len(data), 2))
            assert ini <= addr and addr + len(data) <= fim, 'fora do trecho'
            p = g.localizar(img, c, addr, len(data))
            img[p:p+len(data)] = data
            print('nucleo %d: %s %d bytes' % (n + 1, nome, len(data)))
        for e, rp, dp, tube in zip(g.ENTRADAS, rvb, drv, TUBE[n]):
            m = re.findall(r'(?m)^\s*%s\s*=\s*(0x[0-9A-Fa-f]+);' % re.escape(e), syms)
            assert len(m) == 1, (e, syms)
            struct.pack_into('<I', img, rp, int(m[0], 16))  # reverb -> codigo novo
            struct.pack_into('<I', img, dp, tube)           # Behemoth M -> Tube Clipper
    mcu(img)
    assert len(img) == tam
    open(dst, 'wb').write(img)
    print('ok ->', dst)

if __name__ == '__main__':
    main(*sys.argv[1:4])
