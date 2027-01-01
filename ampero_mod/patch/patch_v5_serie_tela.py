"""Ampero II Stage V1.7.0 - v5 (TESTE): v4 + serie de 12 blocos no DSP + tela da cadeia dupla no MCU.
Serie: a fonte 5 ("Chain A") passa a copiar a posicao anterior (fim de B3).
Tela: Split em 0-5 sem Mixer = cadeia dupla, desenhada com o Split depois do 6o bloco,
OUT A entre B3 e B4 e um ramo do Split para B4. Codigo novo em duas funcoes do MCU sem chamadas
(0x80E37908 e 0x80E2C190), cada uma comecando com "bx lr".
uso: python -I patch_v5_serie_tela.py <fw oficial .bin> <image.bin original> <saida.bin>
(cabecalho original da v4:)

O nucleo 2 tem uma copia propria do codigo de roteamento (buffers em 0x2C2A08 + pos*0x100).
Inclui o patch v1 do MCU (Split sem Mixer automatico) e muda o roteamento do nucleo 1 do DSP:
  posicoes 0-5 (linha A)          = blocos em comum
  posicoes 6-8 (linha B, slots 1-3) = continuam a Cadeia A  -> saida da Cadeia A
  posicoes 9-11 (linha B, slots 4-6) = Cadeia B, alimentada pela saida da posicao 5 (fim dos blocos em comum)
uso: python -I patch_v3_dsp_633.py <Ampero II Stage Firmware V1.7.0.bin oficial> <image.bin original> <saida.bin>
"""
import sys, struct, os, subprocess
FW, IMG, OUT = sys.argv[1:4]
img = bytearray(open(IMG, 'rb').read())
hdr = open(FW, 'rb').read()[:0x9c]
# offset da secao 3 (tipo 0x10) dentro da imagem
s3 = None
for i in range(6):
    e = 0x38 + 16 * i
    off, sz = struct.unpack_from('<II', hdr, e + 8)
    if hdr[e + 3] == 0x10: s3 = off
assert s3 is not None
# --- v1 (MCU): SetMixerNodeAddr(6) -> NOP NOP
assert img[0x6578:0x657A] == b'\x06\x20' and img[0x657A:0x657E] == bytes.fromhex('27f007fd')
img[0x657A:0x657E] = bytes.fromhex('00bf00bf')
# --- DSP nucleo 1: (endereco SW, offset na secao 3, antes, depois)  [palavras de 16 bits em little-endian no arquivo]
P = [
 (0x8F2437, 0x5ce95a, '0f820006',     '0f820009',     'Cadeia B comeca na posicao 9 (era 6)'),
 (0x8F29BB, 0x5cf462, '073e00fffaed', '073e00fffaab', 'fonte "Cadeia A": copia e retorna direto'),
 (0x8F29BE, 0x5cf468, '072000fffaa8', '072000ffffe2', 'fonte "Split": copia o buffer da posicao 5'),
 (0x8F06F2, 0x5caed0, '0f15002c6198', '0f15002c6498', 'saida A sem Mixer: buffer 5 -> 8'),
 (0x8F2ADA, 0x5cf6a0, '0f11002c6198', '0f11002c6498', 'roteamento da saida A: buffer 5 -> 8'),
 (0x8F2A28, 0x5cf53c, '0f15002c6198', '0f15002c6498', 'entrada A do Mixer: buffer 5 -> 8'),
 (0x8F0DE9, 0x5cbcbe, '0f8e0006',     '0f8e0009',     'limite A/B na classificacao de modulos'),
 # nucleo 2 (mesmas funcoes; buffer 5 = 0x2C2F08, buffer 8 = 0x2C3208)
 (2, 0x844ff8, '0f820006',     '0f820009',     'N2: Cadeia B comeca na posicao 9'),
 (2, 0x845b00, '073e00fffaed', '073e00fffaab', 'N2: fonte "Cadeia A" retorna direto'),
 (2, 0x845b06, '072000fffaa8', '072000ffffe2', 'N2: fonte "Split" copia o buffer 5'),
 (2, 0x8440a2, '0f15002c2f08', '0f15002c3208', 'N2: saida A sem Mixer: buffer 5 -> 8'),
 (2, 0x845d3e, '0f11002c2f08', '0f11002c3208', 'N2: roteamento da saida A: buffer 5 -> 8'),
 (2, 0x845bda, '0f15002c2f08', '0f15002c3208', 'N2: entrada A do Mixer: buffer 5 -> 8'),
 (2, 0x8447f0, '0f8e0006',     '0f8e0009',     'N2: limite A/B na classificacao de modulos'),
]
def sw16(b): return b''.join(b[i:i+2][::-1] for i in range(0, len(b), 2))
for sw, fo, a, d, txt in P:
    a = bytes.fromhex(a); d = bytes.fromhex(d); o = s3 + fo
    assert img[o:o+len(a)] == sw16(a), 'bytes inesperados em s3+%06x' % fo
    img[o:o+len(d)] = sw16(d)
    print('%s s3+%06x: %s -> %s  (%s)' % ('N2' if sw == 2 else 'N1 SW %06x' % sw, fo, a.hex(), d.hex(), txt))

# --- DSP: fonte 5 ("Chain A", modo serie) -> copia generica da posicao anterior
for fo, a, d, txt in [(0x31e4, 0x8f29a0, 0x8f243f, 'N1 tabela de fontes: fonte 5 -> copia posicao anterior'),
                      (0x5e64a4, 0xa81b31, 0xa815d0, 'N2 tabela de fontes: fonte 5 -> copia posicao anterior')]:
    o = s3 + fo
    assert struct.unpack_from('<I', img, o)[0] == a, txt
    struct.pack_into('<I', img, o, d)
    print('s3+%06x: %08x -> %08x  (%s)' % (fo, a, d, txt))
# --- MCU: tela da cadeia dupla
RAMB = 0x80DB3AD0
def mo(addr): return addr - RAMB
orig = {0x80e01a76: 'b8f1ff3f', 0x80e01e4a: '8df86080', 0x80e415d0: 'bff789ff'}
loop = bytes.fromhex('012d07d1b8f1ff3f04d00beb09001e301ffa80fb')
assert img[mo(0x80e01d26):mo(0x80e01d26)+20] == loop
img[mo(0x80e01d26)+4:mo(0x80e01d26)+20] = bytes.fromhex('00bf' * 8)
here0 = os.path.dirname(os.path.abspath(__file__))
caves = [(0x80e37908, 196), (0x80e2c190, 134)]
for ln in open(os.path.join(here0, 'v5', 'asm_out.txt')):
    a, h, ins = ln.rstrip('\n').split('|')[:3]
    a = int(a, 16); b = bytes.fromhex(h)
    if a in orig:
        assert img[mo(a):mo(a)+4] == bytes.fromhex(orig[a]), hex(a)
    elif a == 0x80e01d26:
        pass
    else:
        assert any(c <= a and a + len(b) <= c + n for c, n in caves), hex(a)
    img[mo(a):mo(a)+len(b)] = b
print('MCU: desvios e codigo novo aplicados')
tmp = OUT + '.image.bin'
open(tmp, 'wb').write(img)
here = os.path.dirname(os.path.abspath(__file__))
subprocess.check_call([sys.executable, '-I', os.path.join(here, '..', 'tools', 'repack.py'), FW, tmp, OUT])
os.remove(tmp)
