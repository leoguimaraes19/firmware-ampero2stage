"""ESTILO do prototipo (tema Escuro): cartoes #1C1C1E, botoes #2C2C2E, fundo #0A0A09. Teste visual V1.7.0: preenche as molduras (contorno) como cartoes solidos. So altera dados de imagem.
uso: python -I patch_molduras.py <image.bin base> <image.bin saida> <image.bin original V1.7.0> [antes_depois.png]
Recusa se os bytes das imagens nao forem os da V1.7.0 ou se o resultado nao couber no espaco original."""
import sys, struct, zlib

B = 0x80DB3AD0            # endereco da secao MCU
METODO = 0x8125547C       # desenho RLE 32 bpp do emWin
CARTAO = bytes((0x1E, 0x1C, 0x1C, 0x00))   # #1C1C1E

base = bytearray(open(sys.argv[1], 'rb').read())
orig = open(sys.argv[3], 'rb').read()
assert len(base) == len(orig)

def bitmaps(sec):
    r = {}
    for o in range(0, len(sec) - 20, 4):
        x, y, bpl, bpp, pd, pal, m = struct.unpack_from('<4H3I', sec, o)
        if m == METODO and 4 <= x <= 800 and 4 <= y <= 480 and bpp == 32 and bpl == x * 4 and 0 <= pd - B < len(sec):
            r[pd - B] = (x, y)
    return dict(sorted(r.items()))

def dec(b, p, n):
    px = []
    i = p
    while len(px) < n:
        c = b[i]; i += 1
        if c:
            px += [bytes(b[i:i+4])] * c; i += 4
        else:
            m = b[i]; i += 1
            for _ in range(m):
                px.append(bytes(b[i:i+4])); i += 4
    assert len(px) == n
    return px, i - p

def enc(px):
    out = bytearray(); lit = []; i = 0; n = len(px)
    def solta():
        while lit:
            bloco = lit[:78]; del lit[:78]
            if len(bloco) == 1:
                out.append(1); out.extend(bloco[0])
            else:
                out.extend((0, len(bloco))); out.extend(b''.join(bloco))
    while i < n:
        j = i + 1
        while j < n and j - i < 254 and px[j] == px[i]:
            j += 1
        if j - i > 1:
            solta(); out.append(j - i); out.extend(px[i])
        else:
            lit.append(px[i])
        i = j
    solta()
    return bytes(out)

def preencher(px, w, h):
    """Devolve (pixels novos, fracao de interior) ou None se o contorno nao for fechado."""
    fora = bytearray(w * h)
    pilha = [y * w + x for y in range(h) for x in range(w) if x in (0, w-1) or y in (0, h-1)]
    pilha = [k for k in pilha if px[k][3] == 255]
    for k in pilha:
        fora[k] = 1
    while pilha:
        k = pilha.pop(); x, y = k % w, k // w
        for v, ok in ((k-1, x > 0), (k+1, x < w-1), (k-w, y > 0), (k+w, y < h-1)):
            if ok and not fora[v] and px[v][3] == 255:
                fora[v] = 1; pilha.append(v)
    dentro = [k for k in range(w*h) if px[k][3] == 255 and not fora[k]]
    if len(dentro) < 0.7 * w * h:
        return None
    novo = list(px)
    for k in dentro:
        novo[k] = CARTAO
    def na_borda(k, d=4):                       # perto do lado de fora (preserva divisorias internas)
        x, y = k % w, k // w
        if x < d or y < d or x >= w-d or y >= h-d:
            return True
        return any(fora[(y+j)*w + x+i] for j in range(-d, d+1) for i in range(-d, d+1))
    for k in range(w * h):                      # contorno cinza vira a cor do cartao
        b, g, r, a = px[k]
        if a < 255 and abs(r-g) <= 6 and abs(g-b) <= 6 and 0x20 <= r <= 0x55 and na_borda(k):
            novo[k] = bytes((CARTAO[0], CARTAO[1], CARTAO[2], a))
    return novo, len(dentro) / (w * h)

def png(path, W, H, buf):
    def ch(t, b): return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
    raw = b''.join(b'\0' + bytes(buf[r*W*3:(r+1)*W*3]) for r in range(H))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
                           + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b''))

# localizar a secao MCU dentro da imagem descomprimida: as estruturas apontam para enderecos dela
assin = struct.pack('<4I', 0x3EAD1, 0, 0, 0)    # tabela do metodo de desenho
p = orig.find(assin)
assert p >= 0
S = p - (METODO - B)
FIM = S + 0x500000
secO = orig[S:FIM]
secB = base[S:FIM]
bm = bitmaps(secO)
assert len(bm) == 117, len(bm)

feitos = []
for p, (w, h) in bm.items():
    if w < 60 or h < 40:
        continue
    px, tam = dec(secO, p, w*h)
    assert secB[p:p+tam] == secO[p:p+tam], 'imagem diferente da V1.7.0 em 0x%X' % p
    r = preencher(px, w, h)
    if r is None:
        continue
    novo = enc(r[0])
    if len(novo) > tam:
        continue
    assert dec(novo, 0, w*h)[0] == r[0]
    base[S+p:S+p+tam] = novo + bytes(tam - len(novo))
    feitos.append((p, w, h, tam, len(novo), px, r[0]))

import collections
for p, (w, h) in bm.items():
    if w < 60 or h < 40 or any(f[0] == p for f in feitos):
        continue
    px, tam = dec(secO, p, w*h)
    assert secB[p:p+tam] == secO[p:p+tam]
    dom, n = collections.Counter(px).most_common(1)[0]
    if n < 0.6 * w * h or dom[3] != 0:
        continue
    MAPA = {b'\x08\x08\x08\x00': bytes((0x1E, 0x1C, 0x1C, 0x00)),   # painel 080808 -> cartao
            b'\x26\x26\x26\x00': bytes((0x2E, 0x2C, 0x2C, 0x00)),   # botao 262626 -> #2C2C2E
            b'\x00\x00\x00\x00': bytes((0x09, 0x0A, 0x0A, 0x00))}   # fundo preto -> #0A0A09
    if dom not in MAPA:
        continue
    cor = MAPA[dom]
    borda = bytes((0x2E, 0x2C, 0x2C, 0x00)) if dom == b'\x08\x08\x08\x00' else None
    novo = enc([cor if q == dom else (borda if borda and q == b'\x33\x33\x33\x00' else q) for q in px])
    if len(novo) > tam:
        print('  NAO CABE', hex(p)); continue
    base[S+p:S+p+tam] = novo + bytes(tam - len(novo))
    print('  opaco 0x%06X %dx%d dominante %s' % (p, w, h, dom.hex()))

open(sys.argv[2], 'wb').write(base)
print('secao em 0x%X; molduras preenchidas: %d' % (S, len(feitos)))
for p, w, h, tam, t, _, _ in feitos:
    print('  0x%06X %dx%d  %d -> %d' % (p, w, h, tam, t))

if False:
    W = 1600; cx = cy = rh = 0; pos = []
    for f in feitos:
        w, h = f[1], f[2]; s = 3 if w > 300 else 2 if w > 150 else 1
        tw, th = w // s, h // s
        if cx + 2*tw + 30 > W:
            cx = 0; cy += rh + 12; rh = 0
        pos.append((f, cx, cy, s, tw, th)); cx += 2*tw + 40; rh = max(rh, th)
    H = cy + rh
    buf = bytearray((60, 0, 60)) * (W * H)
    for f, x0, y0, s, tw, th in pos:
        w = f[1]
        for lado, px in enumerate((f[5], f[6])):
            for j in range(th):
                for i in range(tw):
                    b, g, r, a = px[j*s*w + i*s]; al = 255 - a
                    q = ((y0+j)*W + x0 + lado*(tw+6) + i) * 3
                    buf[q:q+3] = bytes(((c*al + 8*a) // 255 for c in (r, g, b)))
    png(sys.argv[4], W, H, buf)
