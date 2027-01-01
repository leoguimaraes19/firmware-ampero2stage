"""Lista parametros (nome, min, max, padrao, passo) por efeito a partir das matrizes de ID do MCU.
uso (na raiz): python -I tools/analise/mcu_params.py [endereco_hex_da_matriz_de_ID ...]  (padrao: RVB e MOD)"""
import sys, struct, json, re
IDS=[int(a,16) for a in sys.argv[1:]] or [0x80e8c6a4, 0x80e80894]
sys.argv=[sys.argv[0], 'x']
src=open(r'tools/mcu_effects.py').read()
src=src.replace("b = open(sys.argv[1], 'rb').read()","b = open(r'extraido_v170/s0_tipo00_mcu_rt1052.bin','rb').read()")
src=re.sub(r"IDS = \[.*?\]\n","IDS = %s\n" % IDS,src,flags=re.S)
g={}; exec(src,g)
for t in g['result']['types']:
    for e in t['effects']:
        print(e['id'], [(p['name'],p['min'],p['max'],p['default'],p['step']) for p in e['params'] or []])
