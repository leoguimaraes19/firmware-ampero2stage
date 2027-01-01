"""Carregador de efeitos por slot (Sound Clone) na secao de audio. PROTOTIPO: SO PARA O SIMULADOR, nao gravar.
Aplica sobre uma imagem descompactada que ja tenha a DIVISAO-v6 e o B1gSky no trecho do Pleximaker. Mantem o tamanho de tudo:
o espaco vem de trechos repetidos do proprio firmware, trocados por blocos de preenchimento do carregador de boot.
O codigo e um so para os dois nucleos; metade viaja no fluxo de boot de cada um.
uso: python -I patch/patch_slot.py <image.bin> <image_saida.bin> <pasta_de_trabalho>"""
import os, struct, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(RAIZ, 'plataforma'), os.path.join(RAIZ, 'patch')]
import slot
g = slot.g; S3, S3LEN = 0x5117c0, 0xb14cdc

def blocos(d, o, fim):
    L = []
    while o < fim:
        code, t, cnt, arg = struct.unpack_from('<4I', d, o); n = 0 if code & 0x100 else cnt
        x = 0
        for b in d[o:o + 16]: x ^= b
        assert x == 0, 'cabecalho %x com soma errada' % o
        L.append([code, t, cnt, arg, bytes(d[o + 16:o + 16 + n])]); o += 16 + n
    assert o == fim
    return L
def cabecalho(code, t, cnt, arg):
    h = bytearray(struct.pack('<4I', code & 0xff00ffff, t, cnt, arg)); x = 0
    for b in h: x ^= b
    h[2] = x
    return bytes(h)
def conteudo(L):
    """memoria que o boot deixa: {endereco inicial: bytes}, faixas vizinhas unidas; recusa sobreposicao"""
    out = []
    for t, d in sorted((t, d if not c & 0x100 else struct.pack('<I', a) * (n // 4)) for c, t, n, a, d in L if not c & 0x1000 and n):
        if out and out[-1][0] + len(out[-1][1]) == t: out[-1][1] += d
        else:
            assert not out or out[-1][0] + len(out[-1][1]) < t, 'sobreposicao em %x' % t
            out.append([t, bytearray(d)])
    return [(t, bytes(d)) for t, d in out]

def aplicar(img, pasta, log=print):
    img = bytearray(img); tam = len(img)
    base, codigo, nucleos = slot.carregador(pasta)
    # 1. dados e desvios de cada nucleo, e os tres pontos da fabrica
    fabrica = open(os.path.join(RAIZ, 'plataforma', 'saida', 'base', 'image.bin'), 'rb').read()
    for c, (novos, trocas) in zip(g.CORES, nucleos):
        for a, d in novos:
            p = g.localizar(img, c, a, len(d))
            if img[p:p + len(d)] != fabrica[p:p + len(d)]: raise SystemExit('a sobra em %x ja esta em uso' % a)
            img[p:p + len(d)] = d
        for a, antigo, novo in trocas:
            p = g.localizar(img, c, a, 6)
            if img[p:p + 6] != antigo: raise SystemExit('ponto da fabrica %x nao confere' % a)
            img[p:p + 6] = novo
    # 2. abrir espaco e repartir o codigo
    s3 = bytes(img[S3:S3 + S3LEN]); novo_s3 = bytearray(s3); resta, onde = codigo, base
    for n, c in enumerate(g.CORES):
        L = blocos(s3, c['ini'], c['fim']); antes = conteudo(L); M = []; livre = 0
        for code, t, cnt, arg, d in L:
            if code & 0xffff != 2 or cnt % 4 or t % 4 or t >> 28 not in (2, 8): M.append([code, t, cnt, arg, d]); continue
            w = struct.unpack('<%dI' % (cnt // 4), d); i = ini = 0
            while i < len(w):
                j = i
                while j < len(w) and w[j] == w[i]: j += 1
                ganho = (j - i) * 4 - 16 * ((i > ini) + (j < len(w)))
                if ganho > 0 and (j - i) > 5:
                    if i > ini: M.append([code, t + 4 * ini, 4 * (i - ini), arg, d[4 * ini:4 * i]])
                    M.append([code | 0x100, t + 4 * i, 4 * (j - i), w[i], b'']); livre += ganho; ini = j
                i = j
            if ini < len(w): M.append([code, t + 4 * ini, cnt - 4 * ini, arg, d[4 * ini:]])
        alto = L[1][0] & 0xff000000; zerado = (slot.JANELAS + 1) * 12
        extra = [[alto | 0x102, slot.NUCLEOS[n]['tabela'], zerado, 0, b'']]
        usado = sum(16 + len(b[4]) for b in M) + 16
        vago = c['fim'] - c['ini'] - usado - 16
        parte = min(len(resta), vago & ~3) if vago > 0 else 0
        if n == 1 and parte < len(resta): raise SystemExit('nao coube: faltam %d bytes' % (len(resta) - parte))
        dados = resta[:parte] + bytes(vago - parte)           # o que sobrar vira zeros depois do codigo
        extra.append([alto | 2, onde, len(dados), 0, dados])
        log('nucleo %d: %d bytes livres, %d do carregador em %x' % (n + 1, vago, parte, onde))
        resta, onde = resta[parte:], onde + parte
        k = len(M) - 1 if M[-1][0] & 0x8000 else len(M)
        assert M[-1][0] & 0x8000 or not M[-1][0] & 0x1000
        M[k:k] = extra
        blob = b''.join(cabecalho(*b[:4]) + b[4] for b in M); assert len(blob) == c['fim'] - c['ini']
        novo_s3[c['ini']:c['fim']] = blob
        depois = conteudo(blocos(novo_s3, c['ini'], c['fim']))
        assert depois == conteudo(L + extra), 'memoria difere'
    assert not resta
    img[S3:S3 + S3LEN] = novo_s3; assert len(img) == tam
    return bytes(img)

if __name__ == '__main__':
    s = aplicar(open(sys.argv[1], 'rb').read(), sys.argv[3]); open(sys.argv[2], 'wb').write(s); print('imagem de simulador ->', sys.argv[2])
