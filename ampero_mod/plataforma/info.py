"""Compila o efeito para o computador e devolve em JSON os dados dele.
Executa o codigo do efeito sem isolamento. uso: python -I info.py <pasta_tools_da_spec> <efeito.c> <pasta>"""
import json, sys
sys.path.insert(0, sys.argv[1])
import vfxhost
h = vfxhost.Host(vfxhost.build([sys.argv[2]], sys.argv[3]))
d = h.d
r = lambda v: round(v, 4)
print(json.dumps(dict(
    name=d.name.decode("latin1"), block=d.block, buffer=d.buffer_size, needs=d.needs, rates=d.rates,
    params=[{'name': p.name.decode('latin1'), 'min': r(p.min), 'max': r(p.max), 'step': r(p.step), 'def': r(p.def_), 'unit': p.unit, 'sync': p.sync_param if p.flags & 1 else None}
            for p in h.params()])))
