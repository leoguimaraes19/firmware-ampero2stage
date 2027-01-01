# Category -> (module ID, DSP index, name) for the Ampero II Stage V1.7.0. Read only.
# usage: python -I mcu_categories.py <s0_tipo00_mcu_rt1052.bin> <out.json>
import struct, sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mcu_ram
b = open(sys.argv[1], 'rb').read(); B = 0x80DB3AD0
base = 0x812666e4; d = mcu_ram.regions(b)[base]
W = lambda a: struct.unpack_from('<I', d, a - base)[0]
w = lambda a: struct.unpack_from('<I', b, a - B)[0]
s = lambda v: b[v - B:].split(b'\0')[0].decode('utf8')
# category: (name, ID matrix, name-row table or None)
CATS = {0: ('DYN', 0x80e71bbc, 0x81266ee8), 1: ('FREQ', 0x80e7586c, 0x81266f90), 2: ('WAH', 0x80e8e2b0, 0x812674ac),
        3: ('DRV', 0x80e6e7ec, 0x81266e2c), 4: ('AMP', 0x80e6254c, 0x81266ae4), 5: ('PREAMP', 0x80e86a78, None),
        6: ('CAB', 0x80e68aec, 0x81266c78), 7: ('IR', 0x80e7d05c, 0x812670a0), 8: ('EQ', 0x80e74704, 0x81266f48),
        9: ('MOD', 0x80e80894, 0x81267210), 10: ('DLY', 0x80e6c590, 0x81266d98), 11: ('RVB', 0x80e8c6a4, 0x81267460)}
out = {}
for c, (name, m, tab) in CATS.items():
    t = w(m) >> 24; ids = []
    for g in range(12):
        row = []
        for e in range(70):
            v = w(m + g * 0x118 + 4 * e)
            if v >> 24 != t or (e and not v & 0xffffff): break
            row.append(v)
        if not row: break
        ids += row
    first = W(tab) if tab else None     # name rows are contiguous: flat index = DSP index
    out[c] = dict(category=name, effects=[dict(dsp_index=i, id=hex(v), name=s(W(first + 4 * i)) if tab else None)
                                          for i, v in enumerate(ids)])
    print(c, name, len(ids), [e['name'] for e in out[c]['effects'][:2]], '...', out[c]['effects'][-1]['name'])
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
