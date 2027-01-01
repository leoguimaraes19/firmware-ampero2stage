"""Desmonta a secao MCU da V1.7.0 com o objdump ARM do CCES, anotando literais e textos, e acha chamadores.
Dois blocos: 0x1c..0x4c388 carrega em 0 (end = offset - 0x1c); o resto em offset + 0x80DB3AD0.
Os enderecos mostrados no desmonte usam sempre offset + BASE; a coluna da esquerda e o offset.
uso (na raiz):
  python -I tools/analise/mcu_dis.py dis <offset_hex> <tamanho_hex>
  python -I tools/analise/mcu_dis.py xref <offset_hex> [...]   (chamadas bl/b.w e ponteiros para o offset)
  python -I tools/analise/mcu_dis.py lit <valor_hex> [...]     (onde a constante de 32 bits aparece)
"""
import os, re, struct, subprocess, sys, tempfile

BASE = 0x80DB3AD0
OBJDUMP = r'C:\analog\cces\3.1.0\ARM\arm-none-eabi\bin\arm-none-eabi-objdump.exe'
b = open('extraido_v170/s0_tipo00_mcu_rt1052.bin', 'rb').read()


def texto(off):
    if not 0 <= off < len(b):
        return None
    m = re.match(rb'[\x20-\x7e\r\n\t]{3,}', b[off:off + 90])
    return repr(m.group().decode()) if m else None


def dis(ini, tam):
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(b[ini:ini + tam])
    out = subprocess.run([OBJDUMP, '-D', '-b', 'binary', '-marm', '-Mforce-thumb',
                          '--adjust-vma=0x%x' % (BASE + ini), f.name],
                         capture_output=True, text=True).stdout
    os.unlink(f.name)
    for linha in out.splitlines()[7:]:
        p = linha.split('\t')
        if len(p) < 3:
            continue
        end = int(p[0].strip(' :'), 16)
        ins = ' '.join(p[2:]).split(';')[0].strip()
        nota = ''
        m = re.match(r'(?:ldr(?:\.w)?) \S+, \[pc, #(-?\d+)\]', ins)
        if m:
            a = ((end + 4) & ~3) + int(m.group(1)) - BASE
            if 0 <= a <= len(b) - 4:
                v = struct.unpack_from('<I', b, a)[0]
                nota = '= 0x%08x %s' % (v, texto(v - BASE) or '')
        m = re.match(r'(?:add|addw|adr(?:\.w)?) \S+, pc, #(\d+)', ins)
        if m:
            a = ((end + 4) & ~3) + int(m.group(1)) - BASE
            nota = 'off %x %s' % (a, texto(a) or '')
        m = re.match(r'(?:bl|b\.w) 0x([0-9a-f]+)', ins)
        if m:
            nota = 'off %x' % (int(m.group(1), 16) - BASE)
        print('%06x  %-34s %s' % (end - BASE, ins, nota))


def chamadores(alvo):
    r = []
    for i in range(0, len(b) - 3, 2):
        h1, h2 = struct.unpack_from('<HH', b, i)
        if h1 & 0xF800 != 0xF000 or h2 & 0x9000 != 0x9000:
            continue
        s = (h1 >> 10) & 1
        i1 = 1 - (((h2 >> 13) & 1) ^ s)
        i2 = 1 - (((h2 >> 11) & 1) ^ s)
        v = (s << 24) | (i1 << 23) | (i2 << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
        if s:
            v -= 1 << 25
        if i + 4 + v == alvo:
            r.append(('bl' if h2 & 0x4000 else 'b.w', i))
    # Dois blocos de codigo: offsets 0x1c..0x4c388 rodam em (offset - 0x1c); o resto em offset + BASE.
    run = alvo - 0x1C if alvo < 0x4C388 else BASE + alvo
    for v in (run + 1,):
        r += [('ptr', m.start()) for m in re.finditer(re.escape(struct.pack('<I', v)), b)]
    for o in range(0, len(b) - 24, 2):
        lo = _mov(o, 0xF240)
        if lo and lo[0] == (run + 1) & 0xFFFF:
            for q in range(o + 4, o + 20, 2):
                hi = _mov(q, 0xF2C0)
                if hi and hi[1] == lo[1] and hi[0] == (run + 1) >> 16:
                    r.append(('movw', o))
    return r


def _mov(o, op):
    h1, h2 = struct.unpack_from('<HH', b, o)
    if h1 & 0xFBF0 != op:
        return None
    return (((h1 & 0xF) << 12) | (((h1 >> 10) & 1) << 11) | (((h2 >> 12) & 7) << 8) | (h2 & 0xFF)), (h2 >> 8) & 15


cmd, args = sys.argv[1], [int(a, 16) for a in sys.argv[2:]]
if cmd == 'dis':
    dis(*args)
elif cmd == 'xref':
    for a in args:
        print('%x:' % a, ' '.join('%s@%x' % x for x in chamadores(a)) or '(nenhum)')
else:
    for v in args:
        print('%x:' % v, ' '.join('%x' % m.start() for m in re.finditer(re.escape(struct.pack('<I', v)), b)))
