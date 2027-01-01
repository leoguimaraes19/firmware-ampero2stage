"""Lista funcoes do SHARC sem nenhuma referencia (candidatas a espaco livre)."""
import glob, os, re, struct, sys
def load(d):
    return {int(os.path.basename(f)[:8], 16): open(f, 'rb').read() for f in glob.glob(d + '/*.bin')}
def sw(b): return b''.join(b[i:i+2][::-1] for i in range(0, len(b) - 1, 2))
for stream, base in (('dsp/stream0_sigAC', 0x80A00000), ('dsp/stream1_sigAB', 0x80D00000)):
    segs = load(stream)
    code = sw(segs[base])
    swbase = 0x800000 if base == 0x80A00000 else None
    # inicio de funcao: ajuste de pilha 1587 ffff xxxx logo depois de RFRAME (1901)
    starts = [m.start() for m in re.finditer(rb'\x19\x01(?=\x15\x87\xff\xff)', code, re.S)]
    starts = [s + 2 for s in starts if s % 2 == 0]
    blob = b''.join(segs.values()); blobsw = b''.join(sw(v) for v in segs.values())
    targets = {}
    for m in re.finditer(rb'[\x18\x06\x07][\x00-\xff]\x00([\x80-\xbf])([\x00-\xff]{2})', blobsw, re.S):
        t = int.from_bytes(m.group(0)[3:6], 'big'); targets[t] = targets.get(t, 0) + 1
    ptrs = set(struct.unpack('<%dI' % (len(v) // 4), v[:len(v)//4*4]) for v in [])
    words = set()
    for v in segs.values():
        words.update(struct.unpack('<%dI' % (len(v) // 4), v[:len(v)//4*4]))
    imm = set(int.from_bytes(m.group(1), 'big') for m in re.finditer(rb'(?=\x00([\x80-\xbf][\x00-\xff]{2}))', blobsw, re.S))
    print(stream, 'funcoes:', len(starts), 'swbase', swbase, 'exemplo alvo 8e983d:', targets.get(0x8e983d))
    if swbase:
        dead = []
        for i, s in enumerate(starts[:-1]):
            a = swbase + s // 2; size = starts[i+1] - s
            if a not in targets and a not in words and a not in imm and size >= 80:
                dead.append((size, hex(a)))
        dead.sort(reverse=True)
        print(len(dead), 'sem referencia:', dead[:20])
