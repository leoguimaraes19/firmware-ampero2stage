"""Etapa 3 do visual: azul de destaque -> laranja do prototipo (#F2AF48). So dados.
uso: python -I patch_visual_laranja.py <image.bin base (VISUAL-ESTILO-v2)> <saida> <image.bin original V1.7.0>"""
import sys, struct
sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
B = 0x80DB3AD0; METODO = 0x8125547C
LARANJA = 0x0048AFF2                     # 0x00BBGGRR de #F2AF48
AZUIS = {0x00EBB325: (0x1A518, 0x89700, 0x917BC),     # #25B3EB (indice 0 da paleta)
         0x00FF4E3B: (0x1A51C, 0x5F3C8, 0x876A0),     # #3B4EFF
         0x00FD8300: (0x5F3D0, 0x648D8, 0x6C828, 0x6C9BC, 0x85D88, 0x876A8, 0x9A820, 0x9E468)}  # #0083FD
base = bytearray(open(sys.argv[1], 'rb').read()); orig = open(sys.argv[3], 'rb').read()
for v, offs in AZUIS.items():
    for o in offs:
        assert struct.unpack_from('<I', orig, o)[0] == v, 'V1.7.0 diferente em 0x%X' % o
        assert struct.unpack_from('<I', base, o)[0] == v
        struct.pack_into('<I', base, o, LARANJA)
print('constantes trocadas:', sum(len(x) for x in AZUIS.values()))

def dec(b, p, n):
    px = []; i = p
    while len(px) < n:
        c = b[i]; i += 1
        if c: px += [bytes(b[i:i+4])] * c; i += 4
        else:
            m = b[i]; i += 1
            for _ in range(m): px.append(bytes(b[i:i+4])); i += 4
    assert len(px) == n
    return px, i - p
def enc(px):
    out = bytearray(); lit = []; i = 0; n = len(px)
    def solta():
        while lit:
            bl = lit[:78]; del lit[:78]
            if len(bl) == 1: out.append(1); out.extend(bl[0])
            else: out.extend((0, len(bl))); out.extend(b''.join(bl))
    while i < n:
        j = i + 1
        while j < n and j - i < 254 and px[j] == px[i]: j += 1
        if j - i > 1: solta(); out.append(j - i); out.extend(px[i])
        else: lit.append(px[i])
        i = j
    solta(); return bytes(out)
ALVO = [(0x25, 0xB3, 0xEB), (0x3B, 0x4E, 0xFF), (0x00, 0x83, 0xFD)]
def troca(q):
    r, g, b, a = q
    for t in ALVO:
        if abs(r-t[0]) <= 8 and abs(g-t[1]) <= 8 and abs(b-t[2]) <= 8:
            return bytes((0xF2, 0xAF, 0x48, a))
    return q
bm = {}
for o in range(0, 0x500000 - 20, 4):
    x, y, bpl, bpp, pd, pal, m = struct.unpack_from('<4H3I', orig, o)
    if m == METODO and 4 <= x <= 800 and 4 <= y <= 480 and bpp == 32 and bpl == x*4 and 0 <= pd - B < 0x500000:
        bm[pd - B] = (x, y)
n = 0
for p, (w, h) in sorted(bm.items()):
    _, tam = dec(orig, p, w*h)
    px, tamb = dec(base, p, w*h)
    novo = [troca(q) for q in px]
    if novo == px: continue
    e = enc(novo)
    if len(e) > tam: print('nao cabe 0x%X' % p); continue
    base[p:p+tam] = e + bytes(tam - len(e)); n += 1
    print('  imagem 0x%06X %dx%d: %d pixels' % (p, w, h, sum(1 for a, b2 in zip(px, novo) if a != b2)))
print('imagens recoloridas:', n)
open(sys.argv[2], 'wb').write(base)
