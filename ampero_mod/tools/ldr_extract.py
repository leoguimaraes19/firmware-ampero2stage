# Extrai fluxos LDR da Analog Devices (ADSP-SC5xx) da secao 3 da firmware Ampero II.
# Uso: python -I ldr_extract.py <s3.bin> <pasta_saida>
import struct, sys, os, json
d = open(sys.argv[1], 'rb').read(); out = sys.argv[2]
o = 0; streams = []; cur = None
while o + 16 <= len(d):
    code, tgt, cnt, arg = struct.unpack_from('<IIII', d, o)
    sig = code >> 24
    if sig not in (0xAA, 0xAB, 0xAC, 0xAD):
        break
    flags = code & 0xFFF0
    if cur is None or cur['sig'] != sig:
        cur = {'sig': sig, 'start': o, 'blocks': []}; streams.append(cur)
    fill = bool(code & 0x100); ignore = bool(code & 0x1000); first = bool(code & 0x4000)
    init = bool(code & 0x800); final = bool(code & 0x8000)
    data = None
    if not fill and not ignore and cnt:
        data = d[o+16:o+16+cnt]
    cur['blocks'].append(dict(off=o, code=code, tgt=tgt, cnt=cnt, arg=arg, fill=fill,
                              ignore=ignore, first=first, init=init, final=final, data=data))
    o += 16 + (0 if (fill or (ignore and first)) else cnt)
    if ignore and not first and cnt == 0:
        pass
print('fim dos fluxos em 0x%x de 0x%x' % (o, len(d)))
summary = []
for i, s in enumerate(streams):
    segs = {}
    blks = s['blocks']
    ii = [k for k,b in enumerate(blks) if b['init']]
    if ii: blks = blks[ii[-1]+1:]   # descarta o codigo de inicializacao (antes do bloco INIT)
    for b in blks:
        if b['data'] is not None:
            segs[b['tgt']] = b['data']
        elif b['fill']:
            segs[b['tgt']] = struct.pack('<I', b['arg']) * (b['cnt'] // 4)
    # junta segmentos contiguos
    items = sorted(segs.items()); merged = []
    for t, data in items:
        if merged and merged[-1][0] + len(merged[-1][1]) == t:
            merged[-1][1] += data
        else:
            merged.append([t, bytearray(data)])
    sd = os.path.join(out, 'stream%d_sig%02X' % (i, s['sig'])); os.makedirs(sd, exist_ok=True)
    for t, data in merged:
        open(os.path.join(sd, '%08X.bin' % t), 'wb').write(data)
    flagsinfo = [(hex(b['off']), hex(b['code']), hex(b['tgt']), hex(b['cnt']), hex(b['arg'])) for b in s['blocks'] if b['first'] or b['init'] or b['final'] or b['ignore']]
    summary.append({'stream': i, 'sig': hex(s['sig']), 'start': hex(s['start']), 'nblocks': len(s['blocks']),
                    'segments': [(hex(t), len(x)) for t, x in merged], 'special': flagsinfo})
json.dump(summary, open(os.path.join(out, 'ldr_summary.json'), 'w'), indent=1)
for s in summary:
    print(s['stream'], s['sig'], s['start'], 'blocos', s['nblocks'], 'segmentos', len(s['segments']))
    for t, n in s['segments']: print('   ', t, n)
    print('   especiais', s['special'][:12])
