"""Disassemble VISA short-word code from dsp/ with ADI's own elfdump (CCES).
usage: python -I tools/sdis.py CORE SW_START [SW_END]     addresses are short-word, hex
Start on an instruction boundary (a function entry): the code has 16, 32 and 48-bit instructions.
Needs probe/out/gain-ADSP-21573.doj (made by probe.bat), used as the ELF template. Writes only to a temporary folder."""
import os, struct, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CCES = os.environ.get('CCES', r'C:\analog\cces\3.1.0')

def byteaddr(sw, core):
    if 0x800000 <= sw < 0xB80000: return 0x80A00000 + (sw - 0x800000) * 2      # DDR
    if 0xB80000 <= sw < 0xC00000: return 0x20000000 + (sw - 0xB80000) * 2      # L2
    if 0x120000 <= sw < 0x1C0000: return sw * 2 + (0x28000000 if core == 1 else 0x28800000)   # L1
    raise SystemExit('address space not handled: %#x' % sw)

def read(core, addr, n):
    for f in os.listdir(os.path.join(ROOT, 'dsp')):
        if not f.startswith('core%d_' % core): continue
        base = int(f[6:14], 16); p = os.path.join(ROOT, 'dsp', f)
        if base <= addr < base + os.path.getsize(p):
            with open(p, 'rb') as h: h.seek(addr - base); return h.read(n)
    raise SystemExit('nothing loaded at %#x for core %d' % (addr, core))

def disassemble(core, start, end):
    raw = read(core, byteaddr(start, core), (end - start) * 2 + 4)      # room for the last instruction
    raw = raw[:len(raw) & ~1]
    code = b''.join(raw[i:i+2][::-1] for i in range(0, len(raw), 2))   # memory order -> instruction order
    d = bytearray(open(os.path.join(ROOT, 'probe', 'out', 'gain-ADSP-21573.doj'), 'rb').read())
    shoff, = struct.unpack_from('<I', d, 0x20); size, count = struct.unpack_from('<2H', d, 0x2E)
    names = struct.unpack_from('<10I', d, shoff + size * struct.unpack_from('<H', d, 0x32)[0])
    for i in range(count):
        o = shoff + i * size; s = struct.unpack_from('<10I', d, o)
        n = names[4] + s[0]; name = d[n:d.index(0, n)]
        if name == b'seg_swco': struct.pack_into('<3I', d, o + 12, start, len(d), len(code))
        elif name.startswith((b'.rela', b'.align')): struct.pack_into('<I', d, o + 4, 0)
        elif name == b'.symtab': symtab = s
    for o in range(symtab[4], symtab[4] + symtab[5], 16): struct.pack_into('<3I', d, o, 0, 0, 0)
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, 'x.doj'); open(p, 'wb').write(d + code)
        r = subprocess.run([os.path.join(CCES, 'elfdump.exe'), '-ni', 'seg_swco', p], capture_output=True, text=True)
    out = []
    for line in (r.stdout + r.stderr).splitlines():
        try: a = int(line[:8], 16)
        except ValueError: continue
        if a < end: out.append(line)
    if not out: raise SystemExit('elfdump gave no instructions: ' + r.stdout + r.stderr)
    return '\n'.join(out)

if __name__ == '__main__':
    core, start = int(sys.argv[1]), int(sys.argv[2], 16)
    print(disassemble(core, start, int(sys.argv[3], 16) if len(sys.argv) > 3 else start + 0x60))
