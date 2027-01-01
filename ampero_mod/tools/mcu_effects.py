# Dump the per-effect tables of the Ampero II Stage V1.7.0 MCU image (read only).
# usage: python -I mcu_effects.py <s0_tipo00_mcu_rt1052.bin> [out.json]
import struct, sys, json, hashlib
b = open(sys.argv[1], 'rb').read()
B = 0x80DB3AD0          # run address of file offset 0 for the SDRAM part
ROW = 0x118             # one group = 70 words
# effect-ID matrices (module type = top byte of the ID)
IDS = [0x80e6254c, 0x80e68aec, 0x80e6e7ec, 0x80e7586c, 0x80e75efc, 0x80e80894, 0x80e86a78,
       0x80e8e2b0, 0x80e8f130, 0x80e907ac]
ok = lambda v: 0 <= v - B < len(b) - 3
w = lambda a: struct.unpack_from('<I', b, a - B)[0]
f = lambda a: struct.unpack_from('<f', b, a - B)[0]
def cstr(a):
    if not ok(a): return None
    s = b[a - B:a - B + 40].split(b'\0')[0]
    return s.decode() if s and all(32 <= c < 127 for c in s) else None

def ids_of(m):
    t = w(m) >> 24
    rows = []
    for g in range(12):
        row = []
        for e in range(70):
            v = w(m + g * ROW + 4 * e)
            if v >> 24 != t or (e and not v & 0xffffff): break
            row.append(v)
        if not row: break
        rows.append(row)
    return t, rows

def is_names(a, rows):
    for g, row in enumerate(rows):
        for e in range(len(row)):
            p = w(a + g * ROW + 4 * e)
            if not ok(p) or p < 0x80e00000 or not ok(w(p)) or cstr(w(p)) is None: return False
    return True

def params(step, names):
    n, rem = divmod(names - step, 16)
    if rem or not 0 < n <= 32: return None
    out = []
    for i in range(n):
        s, lo, hi, d = (f(step + 4 * (k * n + i)) for k in range(4))
        out.append(dict(name=cstr(w(names + 4 * i)), step=s, min=lo, max=hi, default=d))
    return out

result = dict(image_sha256=hashlib.sha256(b).hexdigest(), types=[])
for m in IDS:
    t, rows = ids_of(m)
    R = len(rows) * ROW
    # first string matrix at which the parameter records are consistent
    def fits(a):
        if not (ok(a + R) and is_names(a, rows)): return False
        p = params(w(a - 4 * R), w(a))
        return p is not None and all(x['name'] and x['min'] <= x['default'] <= x['max'] for x in p)
    names = next((a for a in range(m + 4 * R, m + 0x20000, 4) if fits(a)), None)
    entry = dict(type=t, ids=hex(m), groups=[len(r) for r in rows], names=names and hex(names), effects=[])
    good = bad = 0
    if names:
        step = names - 4 * R
        for g, row in enumerate(rows):
            for e, eid in enumerate(row):
                p = params(w(step + g * ROW + 4 * e), w(names + g * ROW + 4 * e))
                sane = p is not None and all(x['name'] and x['min'] <= x['default'] <= x['max'] for x in p)
                good += sane; bad += not sane
                entry['effects'].append(dict(id=hex(eid), group=g, index=e, params=p, sane=sane))
    result['types'].append(entry)
    ex = entry['effects'][0]['params'] if entry['effects'] else None
    print('type %2d effects %3d groups %s names@%s sane %d bad %d first=%s' % (
        t, sum(map(len, rows)), [len(r) for r in rows], entry['names'], good, bad,
        [x['name'] for x in ex][:4] if ex else None))
if len(sys.argv) > 2:
    json.dump(result, open(sys.argv[2], 'w'), indent=1)
