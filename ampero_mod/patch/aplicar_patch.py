"""Patch 'Split sem Mixer automatico' para Ampero II Stage V1.7.0.
Troca, em FUN_000064ac (insercao automatica ao por bloco na Cadeia B), a chamada
SetMixerNodeAddr(6) por dois NOPs. Resultado: Split=0, Mixer=nenhum, e a interface
passa a oferecer o editor de saida da Cadeia B (modo 0x811).
uso: python -I aplicar_patch.py <image.bin original> <image_patch.bin>
"""
import sys
OFF = 0x657A
ANTES = bytes.fromhex('27f007fd')   # BL SetMixerNodeAddr
DEPOIS = bytes.fromhex('00bf00bf')  # NOP; NOP
img = bytearray(open(sys.argv[1], 'rb').read())
assert img[OFF-2:OFF] == b'\x06\x20', 'contexto inesperado (MOVS r0,#6)'
assert img[OFF:OFF+4] == ANTES, 'bytes inesperados: versao errada da firmware?'
img[OFF:OFF+4] = DEPOIS
open(sys.argv[2], 'wb').write(img)
print('patch aplicado em 0x%X' % OFF)
