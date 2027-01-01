"""Diferenca entre duas imagens descomprimidas do firmware, sem levar o firmware junto: so guarda os bytes novos; o que ja existe na
imagem oficial vira "copie daqui". uso:
  python -I delta.py criar   <image.bin oficial> <image.bin modificada> <saida.delta>
  python -I delta.py aplicar <image.bin oficial> <arquivo.delta> <image.bin de saida>
Recusa se a imagem de entrada ou o resultado nao tiverem o sha256 esperado."""
import sys, struct, zlib, hashlib
MAGICO = b'AMPDLT1\0'; N = 24                    # trechos iguais menores que N bytes nao valem uma copia
sha = lambda b: hashlib.sha256(b).digest()

def criar(a, b):
    idx = {}
    for i in range(0, len(a) - N + 1, 8): idx.setdefault(a[i:i + N], i)
    ops = []; novo = bytearray(); i = 0
    def solta():
        if novo: ops.append(struct.pack('<BI', 1, len(novo)) + bytes(novo)); novo.clear()
    def igual(p, q):
        n = 0
        while p + n < len(a) and q + n < len(b):
            k = min(4096, len(a) - p - n, len(b) - q - n)
            if a[p + n:p + n + k] == b[q + n:q + n + k]: n += k; continue
            while a[p + n] == b[q + n]: n += 1
            break
        return n
    while i < len(b):
        p = i if a[i:i + N] == b[i:i + N] and len(b) - i >= N else idx.get(b[i:i + N]) if len(b) - i >= N else None
        if p is None: novo.append(b[i]); i += 1; continue
        n = igual(p, i); solta(); ops.append(struct.pack('<BII', 0, p, n)); i += n
    solta()
    return MAGICO + sha(a) + sha(b) + zlib.compress(b''.join(ops), 9)

def aplicar(a, d):
    if d[:8] != MAGICO: raise SystemExit('arquivo de diferenca invalido')
    if sha(a) != d[8:40]: raise SystemExit('esta nao e a imagem oficial V1.7.0 esperada: nada foi gerado')
    o = zlib.decompress(d[72:]); s = bytearray(); i = 0
    while i < len(o):
        if o[i] == 0: p, n = struct.unpack_from('<II', o, i + 1); s += a[p:p + n]; i += 9
        else: n = struct.unpack_from('<I', o, i + 1)[0]; s += o[i + 5:i + 5 + n]; i += 5 + n
    if sha(s) != d[40:72]: raise SystemExit('resultado diferente do esperado: nada foi gerado')
    return bytes(s)

if __name__ == '__main__':
    le = lambda p: open(p, 'rb').read(); m, x, y, z = sys.argv[1:5]
    r = {'criar': criar, 'aplicar': aplicar}[m](le(x), le(y)); open(z, 'wb').write(r); print('%s: %d bytes, sha256 %s' % (z, len(r), hashlib.sha256(r).hexdigest()))
