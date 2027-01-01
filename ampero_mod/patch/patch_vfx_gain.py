"""VFX: troca o codigo do drive "Tube Clipper" por um efeito portavel (padrao: gain), nos dois nucleos SHARC.
Parte da imagem descompactada da DIVISAO-v6 e recusa qualquer outra. So altera a secao do DSP e mantem o tamanho.
uso: python -I patch_vfx_gain.py <image_v6.bin> <image_saida.bin> <pasta_de_trabalho> [efeito.c [drive]]
drive: 8 = Tube Clipper (padrao, 3046 bytes, 4 botoes), 36 = Behemoth M (5056 bytes, 8 botoes).
So o gain foi testado no aparelho.
"""
import hashlib, os, re, struct, subprocess, sys
CCES = r'C:\analog\cces\3.1.0'
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SPEC = os.path.join(ROOT, '..', '_vfx_spec', 'vfx-guitar-plugin-spec')
SOURCES = [os.path.join(ROOT, 'target', 'ampero2-stage', 'adapter.c'),
           os.path.join(SPEC, 'examples', 'portable', 'gain.c')]
V6_SHA256 = '2e46c1d641591c26a2c7e29667539d38963a82a80bd1c95008d7e384101b413d'
S3 = 0x5117c0; DRIVE = 8
# por nucleo: blocos LDR na secao do DSP, tabelas create/destroy/process dos drives, funcoes originais, heap
CORES = [
    dict(ini=0x2928, fim=0x5e5c78, tab=(0x8061E078, 0x8061E118, 0x8061E1B8), fn=(0x85c3a6, 0x85c518, 0x85c528),
         prox=0x85c999, malloc=0x8f70c0, free=0x8f6a2a),
    dict(ini=0x5e5c78, fim=0xb14cdc, tab=(0x8860d9a0, 0x8860da40, 0x8860dae0), fn=(0x9f5056, 0x9f51c8, 0x9f51d8),
         prox=0x9f5649, malloc=0xa83bf2, free=0xa83584),
]
ENTRADAS = ('vfx_create.', 'vfx_destroy.', 'vfx_process.')
FLAGS = []                                  # opcoes extras de compilacao
def byteaddr(sw): return 0x80A00000 + (sw - 0x800000) * 2

def localizar(img, c, addr, n):
    """posicao na imagem dos n bytes carregados em addr por um bloco LDR com conteudo"""
    o = c['ini']
    while o < c['fim']:
        code, tgt, cnt, _ = struct.unpack_from('<4I', img, S3 + o)
        k = 0 if code & 0x100 else cnt
        if not code & 0x1100 and tgt <= addr and addr + n <= tgt + cnt:
            return S3 + o + 16 + addr - tgt
        o += 16 + k
    raise SystemExit('endereco %x nao esta num bloco com conteudo' % addr)

def run(args, cwd):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    if r.returncode or re.search(r'\[Error', r.stdout + r.stderr):
        raise SystemExit(r.stdout + r.stderr)
    return r.stdout

LDF = '''ARCHITECTURE(ADSP-SC589)
$OBJECTS = $COMMAND_LINE_OBJECTS;
$LIBRARIES = libcc.dlb, libc.dlb, libdsp.dlb;
MEMORY { mem_drv { TYPE(BW RAM) START(0x%08x) END(0x%08x) WIDTH(8) } }
PROCESSOR p0 {
  KEEP(vfx_create., vfx_destroy., vfx_process.)
  OUTPUT($COMMAND_LINE_OUTPUT_FILE)
  SECTIONS {
    code SW { INPUT_SECTIONS($OBJECTS(seg_swco) $LIBRARIES(seg_swco)) } > mem_drv
    data BW { INPUT_SECTIONS($OBJECTS(seg_dmda) $LIBRARIES(seg_dmda)) } > mem_drv
  }
}
'''

def construir(n, c, work):
    """compila e liga adapter + efeito dentro do trecho do drive -> ([(endereco, bytes)], entradas em SW)"""
    d = os.path.join(work, 'nucleo%d' % (n + 1)); os.makedirs(d, exist_ok=True)
    ini, fim = byteaddr(c['fn'][0]), byteaddr(c['prox'])
    open(os.path.join(d, 'drv.ldf'), 'w').write(LDF % (ini, fim - 1))
    comum = [os.path.join(CCES, 'cc21k.exe'), '-proc', 'ADSP-SC589', '-si-revision', 'any']
    objs = []
    for src in SOURCES:
        obj = os.path.splitext(os.path.basename(src))[0] + '.doj'
        run(comum + ['-Os', '-c99', '-char-size-8', '-I', os.path.join(SPEC, 'include'),
                     '-DAMPERO_MALLOC=0x%x' % c['malloc'], '-DAMPERO_FREE=0x%x' % c['free'],
                     '-c', src, '-o', obj] + FLAGS, d)
        objs.append(obj)
    run(comum + ['-char-size-8'] + objs + ['-T', 'drv.ldf', '-o', 'drv.dxe'], d)
    syms = run([os.path.join(CCES, 'elfsyms.exe'), 'drv.dxe'], d)
    dump = open(os.path.join(d, 'drv.dxe'), 'rb').read()
    # secoes do ELF32 com endereco: nome, endereco, conteudo
    shoff, = struct.unpack_from('<I', dump, 0x20); shsize, shnum, shstr = struct.unpack_from('<3H', dump, 0x2e)
    sh = [struct.unpack_from('<10I', dump, shoff + i * shsize) for i in range(shnum)]
    nomes = dump[sh[shstr][4]:sh[shstr][4] + sh[shstr][5]]
    secs = [(nomes[s[0]:nomes.index(b'\0', s[0])].decode(), s[3], dump[s[4]:s[4] + s[5]])
            for s in sh if s[1] == 1 and s[5] and s[2] & 2]
    return secs, syms, (ini, fim)

def main(src, dst, work):
    img = bytearray(open(src, 'rb').read()); tam = len(img)
    h = hashlib.sha256(img).hexdigest()
    if h != V6_SHA256:
        raise SystemExit('imagem inesperada (sha256 %s): so aplica sobre a DIVISAO-v6' % h)
    for n, c in enumerate(CORES):
        slots = [localizar(img, c, t + 4 * DRIVE, 4) for t in c['tab']]
        atual = tuple(struct.unpack_from('<I', img, p)[0] for p in slots)
        if atual != c['fn']:
            raise SystemExit('nucleo %d: tabela nao confere %s' % (n + 1, [hex(a) for a in atual]))
        secs, syms, (ini, fim) = construir(n, c, work)
        print('nucleo %d: trecho %08x..%08x (%d bytes)' % (n + 1, ini, fim, fim - ini))
        for nome, addr, data in secs:
            print('   secao %-6s endereco %x, %d bytes' % (nome, addr, len(data)))
        for nome, addr, data in secs:
            if nome == 'code':
                # o ELF guarda o codigo na ordem da instrucao; na memoria cada par de bytes fica invertido
                addr, data = byteaddr(addr), b''.join(data[i:i+2][::-1] for i in range(0, len(data), 2))
            assert ini <= addr and addr + len(data) <= fim, 'fora do trecho do drive'
            p = localizar(img, c, addr, len(data))
            img[p:p+len(data)] = data
        for e, slot in zip(ENTRADAS, slots):
            m = re.findall(r'(?m)^\s*%s\s*=\s*(0x[0-9A-Fa-f]+);' % re.escape(e), syms)
            assert len(m) == 1, (e, syms)
            struct.pack_into('<I', img, slot, int(m[0], 16))
            print('   %-13s -> %s' % (e[:-1], m[0]))
    assert len(img) == tam
    open(dst, 'wb').write(img)
    print('ok ->', dst)

# so drives cujo trecho nao tem referencia de fora (docs/firmware-map.md, 2b): tabela e fim do trecho por nucleo
OUTROS = {36: (((0x84321d, 0x8435a8, 0x8435b8), 0x843bfd), ((0x9dbecd, 0x9dc258, 0x9dc268), 0x9dc8ad))}

if __name__ == '__main__':
    if len(sys.argv) > 4:
        SOURCES[1] = os.path.abspath(sys.argv[4])
    if len(sys.argv) > 5 and int(sys.argv[5]) != DRIVE:
        DRIVE = int(sys.argv[5])
        for c, (fn, prox) in zip(CORES, OUTROS[DRIVE]):
            c.update(fn=fn, prox=prox)
    main(*sys.argv[1:4])
