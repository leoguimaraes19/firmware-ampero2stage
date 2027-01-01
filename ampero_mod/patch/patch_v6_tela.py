"""v6 (tela): aplica sobre a imagem com o DSP dinamico (derivada da v5).
Restaura as duas funcoes que a v5 sobrescreveu (0x80E37908 e 0x80E2C190, que SAO usadas),
escreve o codigo novo em 0x80E5A1D8 (sem referencias) e redireciona os 4 desvios.
uso: python -I patch_v6_tela.py <image_dsp.bin> <image_original.bin> <image_saida.bin>
"""
import os, sys
here = os.path.dirname(os.path.abspath(__file__))
img = bytearray(open(sys.argv[1], 'rb').read()); orig = open(sys.argv[2], 'rb').read()
B = 0x80DB3AD0; off = lambda a: a - B
for a, n in ((0x80e37908, 196), (0x80e2c190, 134)):
    assert img[off(a):off(a)+2] == bytes.fromhex('7047')      # v5: comecava com bx lr
    img[off(a):off(a)+n] = orig[off(a):off(a)+n]
sizes = {l.split('|')[0]: int(l.split('|')[2]) for l in open(os.path.join(here, 'v6', 'asm_in_sz.txt'))}
src = {l.split('|')[0]: l.split('|')[1] for l in open(os.path.join(here, 'v6', 'asm_in_sz.txt'))}
starts = {int(a, 16) for a in sizes}
n = 0
for line in open(os.path.join(here, 'v6', 'asm_out.txt')):
    a, hx = line.strip().split('|')[:2]
    assert hx != 'ERR', line
    b = bytes.fromhex(hx); ad = int(a, 16)
    assert len(b) == sizes[a], (line, sizes[a])
    ins = src[a].split()
    if ins[0].startswith('b') and ins[0] != 'bx' and ins[1].startswith('0x80e5a'):
        assert int(ins[1], 16) in starts, line
    if 0x80e5a1d8 <= ad < 0x80e5a486:
        assert img[off(ad):off(ad)+len(b)] == orig[off(ad):off(ad)+len(b)]
    img[off(ad):off(ad)+len(b)] = b; n += 1
assert n == len(sizes)
open(sys.argv[3], 'wb').write(img)
print('tela: %d instrucoes aplicadas' % n)
