# Add effect display names to the JSON written by mcu_effects.py.
# usage: python -I mcu_names.py <s0_tipo00_mcu_rt1052.bin> <effects.json>
import struct, sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mcu_ram
b = open(sys.argv[1], 'rb').read(); B = 0x80DB3AD0
base = 0x812666e4; d = mcu_ram.regions(b)[base]
W = lambda a: struct.unpack_from('<I', d, a - base)[0]
s = lambda v: b[v - B:].split(b'\0')[0].decode('utf8')
# module type -> (category as named in the MCU asserts, name-row table, how the link was established)
LINK = {1: ('FREQ', 0x81266f90, 'code'), 3: ('DRV', 0x81266e2c, 'code'), 4: ('MOD', 0x81267210, 'code'),
        7: ('AMP', 0x81266ae4, 'code'), 9: ('CAB', 0x81266c78, 'code'), 10: ('IR', 0x812670a0, 'code'),
        5: ('WAH', 0x812674ac, 'group size only')}
J = json.load(open(sys.argv[2], encoding='utf-8'))
have = {t['type'] for t in J['types']}
if 10 not in have:      # impulse responses: IDs only, no parameter tables read
    g = list(struct.unpack_from('<3h', b, 0x80e7d054 - B))
    J['types'].append(dict(type=10, ids='0x80e7d05c', groups=g, effects=[
        dict(id=hex(struct.unpack_from('<I', b, 0x80e7d05c - B + i * 0x118 + 4 * e)[0]), group=i, index=e)
        for i, n in enumerate(g) for e in range(n)]))
for t in J['types']:
    if t['type'] not in LINK: continue
    cat, tab, how = LINK[t['type']]
    t['category'], t['category_link'] = cat, how
    if not t['effects']:    # parameter tables not located: take the IDs alone
        m = int(t['ids'], 16) - B
        t['effects'] = [dict(id=hex(struct.unpack_from('<I', b, m + i * 0x118 + 4 * e)[0]), group=i, index=e)
                        for i, n in enumerate(t['groups']) for e in range(n)]
    for e in t['effects']:
        row = W(tab + 4 * e['group'])
        e['display_name'] = s(W(row + 4 * e['index']))
json.dump(J, open(sys.argv[2], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for t in J['types']:
    if 'category' in t: print(t['type'], t['category'], len(t['effects']), 'e.g.', [e['display_name'] for e in t['effects'][:3]])
