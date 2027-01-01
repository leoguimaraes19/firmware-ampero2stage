"""Ampero II Stage V1.7.0 - prototipo de divisao FIXA (teste).
Base: v5 (serie de 12 blocos + tela da v5). Muda so os numeros do DSP que definem a divisao:
  k em comum, Cadeia A com ceil((12-k)/2) blocos, Cadeia B com o resto.
uso: python -I patch_proto_divisao.py <k: 1-6> <fw oficial .bin> <image.bin original> <saida.bin>
A tela desenha a divisao (desvios em proto/caves_proto.py, montados em proto/asm_out_<k>.txt).
"""
import sys, os
k = int(sys.argv[1]); assert 1 <= k <= 6
nA = (12 - k + 1) // 2
bstart = k + nA; src = k - 1; aout = bstart - 1
here = os.path.dirname(os.path.abspath(__file__))
src5 = open(os.path.join(here, 'patch_v5_serie_tela.py'), encoding='utf-8').read()
def b1(p): return '%08x' % (0x2c5c98 + p * 0x100)
def b2(p): return '%08x' % (0x2c2a08 + p * 0x100)
rep = {
 "'0f820009',     'Cadeia B comeca na posicao 9 (era 6)'": "'0f8200%02x',     'Cadeia B comeca na posicao %d'" % (bstart, bstart),
 "'0f820009',     'N2: Cadeia B comeca na posicao 9'": "'0f8200%02x',     'N2: Cadeia B comeca na posicao %d'" % (bstart, bstart),
 "'0f8e0009',     'limite A/B na classificacao de modulos'": "'0f8e00%02x',     'limite A/B: %d'" % (bstart, bstart),
 "'0f8e0009',     'N2: limite A/B na classificacao de modulos'": "'0f8e00%02x',     'N2: limite A/B: %d'" % (bstart, bstart),
}
for a, b in rep.items():
    assert src5.count(a) == 1, a
    src5 = src5.replace(a, b)
assert src5.count("'0f15002c6498'") == 2 and src5.count("'0f11002c6498'") == 1
src5 = src5.replace("'0f15002c6498'", "'0f15%s'" % b1(aout)).replace("'0f11002c6498'", "'0f11%s'" % b1(aout))
assert src5.count("'0f15002c3208'") == 2 and src5.count("'0f11002c3208'") == 1
src5 = src5.replace("'0f15002c3208'", "'0f15%s'" % b2(aout)).replace("'0f11002c3208'", "'0f11%s'" % b2(aout))
extra = (" (0x8F29A5, 0x5cf436, '0f15002c6198', '0f15%s', 'fonte Split: copia o buffer %d'),\n"
         " (2, 0x845ad4, '0f15002c2f08', '0f15%s', 'N2: fonte Split: copia o buffer %d'),\n]\ndef sw16(b):") % (b1(src), src, b2(src), src)
assert src5.count("]\ndef sw16(b):") == 1
src5 = src5.replace("]\ndef sw16(b):", extra)
for line in src5.splitlines():
    if line.startswith(' (') and "'" in line:
        q = line.split("'")
        assert len(q[1]) == len(q[3]), line
print('k=%d: comum %d, A %d, B %d | inicio B %d, B copia %d, saida A %d' % (k, k, nA, 12 - k - nA, bstart, src, aout))
a = "os.path.join(here0, 'v5', 'asm_out.txt')"
assert src5.count(a) == 1
src5 = src5.replace(a, "os.path.join(here0, 'proto', 'asm_out_%d.txt')" % k)
sys.argv = [os.path.join(here, 'patch_v5_serie_tela.py')] + sys.argv[2:]
exec(compile(src5, sys.argv[0], 'exec'), {'__name__': '__main__', '__file__': sys.argv[0]})
