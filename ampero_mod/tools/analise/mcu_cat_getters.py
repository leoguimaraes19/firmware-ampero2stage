"""Lista as funcoes que escolhem algo por categoria (conferem 'AlgorType < 18'), a tabela de 18 entradas que usam
e de onde sao chamadas. uso (na raiz): python -I tools/analise/mcu_cat_getters.py"""
import re, struct
exec(open('tools/analise/mcu_callers.py', encoding='utf-8').read().split('telas = []')[0])
lits = {}
for o in range(0x6F000, 0x80000, 2):                 # o arquivo algorithmParaNameConstData fica neste trecho
    h = struct.unpack_from('<H', b, o)[0]
    if h & 0xF800 == 0xA000:                           # adr rX, "AlgorType < 18 ..."
        t = ((o + 4) & ~3) + (h & 0xFF) * 4
        if b[t:t + 9] == b'AlgorType':
            lits[o] = 1
funcs = sorted({inicio(o) for o in lits})
todos = {}
for i in range(0x4C530, 0x120000, 2):
    t = bl(i)
    if t is not None:
        todos.setdefault(t, []).append(i)
print(len(funcs), 'consultas por categoria')
for f in funcs:
    tab = None
    for o in range(f, f + 0x30, 2):
        h = struct.unpack_from('<H', b, o)[0]
        if h & 0xF800 == 0x4800:
            v = struct.unpack_from('<I', b, ((o + 4) & ~3) + (h & 0xFF) * 4)[0]
            if 0x80000000 < v < 0x81300000:
                tab = v
                break
    c = todos.get(f, [])
    print('%#x tabela %s chamadores %d: %s' % (f, tab and hex(tab), len(c), ' '.join(hex(x) for x in c[:10])))
