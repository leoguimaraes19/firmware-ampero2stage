"""v6a (prova): acrescenta um bloco de codigo novo no DSP (dois nucleos) sem mudar o comportamento.
O teste "a Cadeia B comeca aqui?" (10 bytes) vira um JUMP para o bloco novo, que executa as mesmas
duas instrucoes e volta. Se o som continuar igual ao da v5, o bloco foi carregado e executado.
Espaco: blocos contiguos do carregador sao unidos (16 bytes por uniao); tamanho da secao nao muda.
uso: python -I patch_v6a_prova_bloco.py <image_v5.bin> <image_saida.bin>
"""
import struct, sys
S3 = 0x5117c0; S3LEN = 0xb14cdc
img = bytearray(open(sys.argv[1], 'rb').read())
s3 = bytes(img[S3:S3 + S3LEN])
CORES = [  # ini, fim, s3off do teste, SW do teste, SW do bloco novo, endereco de byte do bloco novo
    (0x2928, 0x5e5c78, 0x5ce95a, 0x8F2437, 0x8FDDC8, 0x80BFBB90),
    (0x5e5c78, 0xb14cdc, 0x844ff8, 0xA815C8, 0xA88630, 0x80F10C60),
]
def walk(data, o, end):
    L = []
    while o < end:
        code, tgt, cnt, arg = struct.unpack_from('<4I', data, o)
        n = 0 if code & 0x100 else cnt
        L.append([code, tgt, cnt, arg, bytes(data[o+16:o+16+n])]); o += 16 + n
    assert o == end
    return L
def header(code, tgt, cnt, arg):
    h = bytearray(struct.pack('<4I', code & 0xff00ffff, tgt, cnt, arg))
    x = 0
    for b in h: x ^= b
    h[2] = x
    return bytes(h)
def sw(b): return b''.join(b[i:i+2][::-1] for i in range(0, len(b), 2))
def jump(de, para): return bytes.fromhex('073e00') + ((para - de) & 0xffffff).to_bytes(3, 'big')
def memoria(L):
    m = {}
    for code, tgt, cnt, arg, data in L:
        if code & 0x1000: continue
        m.setdefault('seq', []).append((tgt, data if not code & 0x100 else struct.pack('<I', arg) * (cnt // 4)))
    out = []
    for t, d in sorted(m['seq']):
        if out and out[-1][0] + len(out[-1][1]) == t: out[-1][1] += d
        else: out.append([t, bytearray(d)])
    return {t: bytes(d) for t, d in out}
new_s3 = bytearray(s3)
for ini, fim, site, swsite, swcave, bcave in CORES:
    assert swcave == 0x800000 + (bcave - 0x80A00000) // 2
    L = walk(s3, ini, fim)
    # bytes originais do teste (v5: B comeca na posicao 9)
    orig = sw(s3[site:site + 10])
    assert orig == bytes.fromhex('0f820009727f0100a042'), orig.hex()
    hook = jump(swsite, swcave) + bytes.fromhex('00010001')
    cave = orig + jump(swcave + 5, swsite + 5)
    # memoria esperada: igual, menos o desvio e o bloco novo
    antes = memoria(L)
    # une blocos contiguos
    M = [L[0]]; unions = 0
    for b in L[1:]:
        a = M[-1]
        if a[0] & 0xffff == 2 and b[0] & 0xffff == 2 and a[1] + a[2] == b[1]:
            a[2] += b[2]; a[4] += b[4]; unions += 1
        else:
            M.append(list(b))
    free = 16 * unions
    payload = sw(cave)
    assert free >= 16 + len(payload), (unions, len(payload))
    payload += sw(bytes.fromhex('0001')) * ((free - 16 - len(payload)) // 2)
    novo = [(L[1][0] & 0xff000000) | 0x0002, bcave, len(payload), 0, payload]
    pos = len(M) - 1 if M[-1][0] & 0x8000 else len(M)
    M.insert(pos, novo)
    blob = b''.join(header(*b[:4]) + b[4] for b in M)
    assert len(blob) == fim - ini, (len(blob), fim - ini)
    new_s3[ini:fim] = blob
    # aplica o desvio
    R = walk(new_s3, ini, fim)
    off = ini
    for code, tgt, cnt, arg, data in R:
        n = len(data)
        a = bcave  # destino
        if not code & 0x100 and tgt <= 0x80A00000 + (swsite - 0x800000) * 2 < tgt + n:
            p = off + 16 + 0x80A00000 + (swsite - 0x800000) * 2 - tgt
            assert sw(bytes(new_s3[p:p+10])) == orig
            new_s3[p:p+10] = sw(hook)
        off += 16 + n
    depois = memoria(walk(new_s3, ini, fim))
    # conferencia: mesma memoria, exceto os 10 bytes do desvio e o bloco novo
    ant = {t + i: v for t, d in antes.items() if t <= 0x80A00000 + (swsite - 0x800000) * 2 < t + len(d) for i, v in enumerate(d)}
    dif_total = []
    def plano(m): return sorted(m.items())
    bsite = 0x80A00000 + (swsite - 0x800000) * 2
    exp = {t: bytearray(d) for t, d in antes.items()}
    for t, d in exp.items():
        if t <= bsite < t + len(d): d[bsite - t:bsite - t + 10] = sw(hook)
    exp[bcave] = bytearray(payload)
    def junta(m):
        out = []
        for t, d in sorted(m.items()):
            if out and out[-1][0] + len(out[-1][1]) == t: out[-1][1] += d
            else: out.append([t, bytearray(d)])
        return [(t, bytes(d)) for t, d in out]
    assert junta(exp) == junta(depois), 'memoria carregada difere do esperado'
    for code, tgt, cnt, arg, data in walk(new_s3, ini, fim):
        x = 0
        for b in struct.pack('<4I', code, tgt, cnt, arg): x ^= b
        assert x == 0
    print('nucleo: %d unioes, bloco novo em 0x%08x (%d bytes), JUMP %s em SW %06x, volta para %06x'
          % (unions, bcave, len(payload), hook[:6].hex(), swsite, swsite + 5))
img[S3:S3 + S3LEN] = new_s3
open(sys.argv[2], 'wb').write(img)
