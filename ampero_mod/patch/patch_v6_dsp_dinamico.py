"""v6 (DSP): a divisao segue a posicao do Split. Aplica sobre a imagem da v5.
k = endereco do Split (1..5); 0 = 6+3+3; 6 (serie) e sem Split = valores da v5.
uso: python -I patch_v6_dsp_dinamico.py <image_v5.bin> <image_saida.bin>
"""
import struct, sys
S3 = 0x5117c0; S3LEN = 0xb14cdc
BSTART = [9, 7, 7, 8, 8, 9, 9, 9]      # por k & 7
SRC    = [5, 0, 1, 2, 3, 4, 5, 5]      # buffer que a fonte "Split" copia
OUT    = [8, 6, 6, 7, 7, 8, 8, 8]      # buffer da saida A
CORES = [
    dict(ini=0x2928, fim=0x5e5c78, bloco=0x80BFBB90, buf=0x2C5C98, split=0x25CD1C, i4cls=0x25C79C,
         cmp=0x8F2437, cls=0x8F0DE9, p29a5=0x8F29A5, saidas=[(0x8F06F2, 0x15), (0x8F2ADA, 0x11), (0x8F2A28, 0x15)]),
    dict(ini=0x5e5c78, fim=0xb14cdc, bloco=0x80F10C60, buf=0x2C2A08, split=0x2C1A08, i4cls=0x2C1488,
         s3={'cmp': 0x844ff8, 'cls': 0x8447f0, 'p29a5': 0x845ad4, 'saidas': [(0x8440a2, 0x15), (0x845d3e, 0x11), (0x845bda, 0x15)]}),
]
img = bytearray(open(sys.argv[1], 'rb').read()); s3 = bytes(img[S3:S3 + S3LEN])
def walk(data, o, end):
    L = []
    while o < end:
        code, tgt, cnt, arg = struct.unpack_from('<4I', data, o)
        n = 0 if code & 0x100 else cnt
        L.append([code, tgt, cnt, arg, bytes(data[o+16:o+16+n])]); o += 16 + n
    assert o == end
    return L
def header(code, tgt, cnt, arg):
    h = bytearray(struct.pack('<4I', code & 0xff00ffff, tgt, cnt, arg)); x = 0
    for b in h: x ^= b
    h[2] = x
    return bytes(h)
def sw(b): return b''.join(b[i:i+2][::-1] for i in range(0, len(b), 2))
def swaddr(byte): return 0x800000 + (byte - 0x80A00000) // 2
def byteaddr(s): return 0x80A00000 + (s - 0x800000) * 2
def memoria(L):
    seq = [(t, data if not code & 0x100 else struct.pack('<I', arg) * (cnt // 4))
           for code, t, cnt, arg, data in L if not code & 0x1000]
    out = []
    for t, d in sorted(seq):
        if out and out[-1][0] + len(out[-1][1]) == t: out[-1][1] += d
        else: out.append([t, bytearray(d)])
    return out
# instrucoes (mesmas codificacoes ja presentes no codigo do DSP)
H = bytes.fromhex
def ab(op, v): return H(op) + struct.pack('>I', v)
def jump(de, para): return H('073e00') + ((para - de) & 0xffffff).to_bytes(3, 'big')
NOP = H('0001'); I4_R2 = H('703f0a3f'); R2_I4 = H('9952'); CMP = H('727f0100a042')
SHL29 = H('023e00001d22'); SHR27 = H('023e7800e522')

new_s3 = bytearray(s3)
for n, c in enumerate(CORES):
    if n == 0:
        # enderecos SW do nucleo 1
        sites = {'cmp': c['cmp'], 'cls': c['cls'], 'p29a5': c['p29a5'], 'saidas': c['saidas']}
    L = walk(s3, c['ini'], c['fim'])
    if n == 1:
        def swof(off):
            o = c['ini']
            for code, t, cnt, arg, data in L:
                if o + 16 <= off < o + 16 + len(data): return swaddr(t + off - o - 16)
                o += 16 + len(data)
            raise SystemExit('offset fora')
        m = c['s3']
        sites = {'cmp': swof(m['cmp']), 'cls': swof(m['cls']), 'p29a5': swof(m['p29a5']),
                 'saidas': [(swof(o), r) for o, r in m['saidas']]}
    base = c['bloco']; csw = swaddr(base)
    TB, TS, TO = base + 0x100, base + 0x120, base + 0x140
    VB, VS, VO, VT = base + 0x160, base + 0x164, base + 0x168, base + 0x16c
    ler_split = H('1a52') + struct.pack('>I', c['split'])
    def montar(origem, partes, volta):
        code = b''.join(partes)
        return code + jump(origem + len(code) // 2, volta)
    indice = [ler_split, SHL29, SHR27, I4_R2]
    # cave1: no teste "p == inicio de B?" (roda em toda posicao)
    cave1 = montar(csw, indice + [ab('1604', TS), R2_I4, ab('1102', VS), ab('1604', 0x20), R2_I4, ab('1102', VO),
                                  ab('1604', (TB - TO) & 0xffffffff), R2_I4, ab('1102', VB), CMP], sites['cmp'] + 5)
    # cave2: classificacao dos modulos (R14 = inicio de B; I4 recarregado depois)
    cave2 = montar(csw + 0x40, [ab('1102', VT)] + indice + [ab('1604', TB), R2_I4, ab('1102', VB), ab('100e', VB),
                                ab('1002', VT), ab('0f14', c['i4cls'])], sites['cls'] + 5)
    assert len(cave1) <= 0x80 and len(cave2) <= 0x80
    buf = lambda p: c['buf'] + p * 0x100
    dados = struct.pack('<8I', *BSTART) + struct.pack('<8I', *[buf(p) for p in SRC]) + struct.pack('<8I', *[buf(p) for p in OUT])
    dados += struct.pack('<4I', 9, buf(5), buf(8), 0)
    payload = sw(cave1 + NOP * ((0x80 - len(cave1)) // 2) + cave2 + NOP * ((0x80 - len(cave2)) // 2)) + dados
    # --- abrir espaco: unir blocos contiguos e trocar trechos repetidos por blocos de preenchimento
    antes = memoria(L)
    M = [list(L[0])]; livre = 0
    for b in L[1:]:
        a = M[-1]
        if a[0] & 0xffff == 2 and b[0] & 0xffff == 2 and a[1] + a[2] == b[1]:
            a[2] += b[2]; a[4] += b[4]; livre += 16
        else: M.append(list(b))
    runs = []
    for bi, (code, t, cnt, arg, data) in enumerate(M):
        if code & 0xffff != 2 or not 0x80000000 <= t < 0x90000000 or cnt % 4 or t % 4: continue
        w = struct.unpack('<%dI' % (cnt // 4), data); i = 0
        while i < len(w):
            j = i
            while j < len(w) and w[j] == w[i]: j += 1
            if (j - i) * 4 > 36: runs.append(((j - i) * 4 - 32, bi, i * 4, (j - i) * 4, w[i]))
            i = j
    escolhidos = []
    for r in sorted(runs, reverse=True):
        if livre >= 16 + len(payload): break
        escolhidos.append(r); livre += r[0]
    assert livre >= 16 + len(payload), livre
    for bi in sorted({r[1] for r in escolhidos}, reverse=True):
        code, t, cnt, arg, data = M[bi]; novos = []; pos = 0
        for _, _, s, ln, word in sorted([r for r in escolhidos if r[1] == bi], key=lambda r: r[2]):
            if s > pos: novos.append([code, t + pos, s - pos, arg, data[pos:s]])
            novos.append([code | 0x100, t + s, ln, word, b'']); pos = s + ln
        if pos < cnt: novos.append([code, t + pos, cnt - pos, arg, data[pos:]])
        M[bi:bi+1] = novos
    usado = sum(16 + len(b[4]) for b in M)
    sobra = (c['fim'] - c['ini']) - usado - 16
    assert sobra >= len(payload) and sobra % 4 == 0, (sobra, len(payload))
    payload += b'\0' * (sobra - len(payload))
    novo = [(L[1][0] & 0xff000000) | 2, base, len(payload), 0, payload]
    M.insert(len(M) - 1 if M[-1][0] & 0x8000 else len(M), novo)
    blob = b''.join(header(*b[:4]) + b[4] for b in M)
    assert len(blob) == c['fim'] - c['ini']
    new_s3[c['ini']:c['fim']] = blob
    # memoria: igual antes + bloco novo
    depois = memoria(walk(new_s3, c['ini'], c['fim']))
    exp = [(t, bytes(d)) for t, d in antes] + [(base, payload)]
    junta = []
    for t, d in sorted(exp):
        if junta and junta[-1][0] + len(junta[-1][1]) == t: junta[-1][1] += d
        else: junta.append([t, bytearray(d)])
    assert [(t, bytes(d)) for t, d in junta] == [(t, bytes(d)) for t, d in depois], 'memoria difere'
    # --- patches nos pontos fixos
    def patch(swa, antigo, novo_):
        assert len(antigo) == len(novo_)
        o = c['ini']
        for code, t, cnt, arg, data in walk(new_s3, c['ini'], c['fim']):
            b = byteaddr(swa)
            if not code & 0x100 and t <= b < t + len(data):
                p = o + 16 + b - t
                assert sw(bytes(new_s3[p:p+len(antigo)])) == antigo, (hex(swa), sw(bytes(new_s3[p:p+len(antigo)])).hex())
                new_s3[p:p+len(novo_)] = sw(novo_); return
            o += 16 + len(data)
        raise SystemExit('nao achei %x' % swa)
    patch(sites['cmp'], H('0f820009') + CMP, jump(sites['cmp'], csw) + NOP * 2)
    patch(sites['cls'], H('0f8e0009') + ab('0f14', c['i4cls']), jump(sites['cls'], csw + 0x40) + NOP * 2)
    patch(sites['p29a5'], ab('0f15', buf(5)), ab('1015', VS))
    for swa, reg in sites['saidas']:
        patch(swa, ab('0f%02x' % reg, buf(8)), ab('10%02x' % reg, VO))
    print('nucleo %d: bloco em 0x%08x (SW %06x, %d bytes), %d trechos de preenchimento; cave1 %d bytes, cave2 %d bytes'
          % (n + 1, base, csw, len(payload), len(escolhidos), len(cave1), len(cave2)))
    print('   SW para conferir: %06x %06x %06x %06x %s' % (csw, csw + 0x40, sites['cmp'], sites['cls'],
          ' '.join('%06x' % s for s in [sites['p29a5']] + [s for s, _ in sites['saidas']])))
img[S3:S3 + S3LEN] = new_s3
open(sys.argv[2], 'wb').write(img)
