"""Etapa 4 do visual: tabela de temas do pedal (0x1FAD04, 7 temas x 4 cores 0x00BBGGRR; tema escolhido em RAM 0x20004854,
lida por 0x1AA8C) recebe as cores dos temas do prototipo. So dados.
uso: python -I patch_visual_temas.py <image.bin base> <saida> <image.bin original V1.7.0>"""
import sys, struct
T = 0x1FAD04
def c(h): r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16); return (b << 16) | (g << 8) | r
ORIG = {0: 'F4B755 493B24 967747 493B24', 2: '385AFF 293570 3B4FB8 293570', 4: '38ACFF 294E69 3E84B8 294E69'}
NOVO = {0: 'F2AF48 33270F 966C2C 33270F',    # Escuro (laranja do waveod)
        2: 'FFFFFF 404040 9E9E9E 404040',    # Carbono
        4: '6FB8FF 10263F 4572A0 10263F'}    # Meia-noite
base = bytearray(open(sys.argv[1], 'rb').read()); orig = open(sys.argv[3], 'rb').read()
for k in ORIG:
    a = T + 16*k
    esperado = struct.pack('<4I', *map(c, ORIG[k].split()))
    assert orig[a:a+16] == esperado and base[a:a+16] == esperado, 'tema %d diferente da V1.7.0' % k
    base[a:a+16] = struct.pack('<4I', *map(c, NOVO[k].split()))
    print('tema %d: %s -> %s' % (k, ORIG[k], NOVO[k]))
open(sys.argv[2], 'wb').write(base)
