"""Efeito VFX dentro de um slot do Sound Clone, e o carregador que o executa. PROTOTIPO: so no simulador.
empacotar(): fonte .c -> container VFX v5 de ate 8704 bytes (clo.py o poe num arquivo .clo). carregador(): codigo por nucleo + 3 trocas na fabrica.
uso: python -I plataforma/slot.py <efeito.c> <saida.vfx> <pasta_de_trabalho> [tap|botoes]
     botoes: todos os botoes do efeito, com nomes e faixas proprios (precisa do firmware com patch/patch_slot_botoes.py).
     tap: o botao do tempo (parametro VFX_TEMPO_SYNCED) escolhe a figura e o tempo segue o BPM do pedal."""
import json, os, re, struct, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI)
sys.path[:0] = [os.path.join(RAIZ, 'patch'), AQUI]
os.environ.setdefault('ZIG', r'C:\Tools\zig-x86_64-windows-0.14.1\zig.exe')
import patch_vfx_gain as g
sys.path.insert(0, os.path.join(g.SPEC, 'tools'))
import vfxfile, botoes as descricao
SLOT = os.path.join(RAIZ, 'target', 'ampero2-stage', 'slot')
ALVO, ABI, MAX = 'ampero2-stage', 1, 8840 - 0x88
COMUM = [os.path.join(g.CCES, 'cc21k.exe'), '-proc', 'ADSP-SC589', '-si-revision', 'any', '-char-size-8']
JANELAS = 24              # WINDOWS em slot.h
LOADER = 0x80BFBD18      # DDR livre, logo depois do bloco da DIVISAO-v6 do nucleo 1; os dois nucleos executam daqui
# resto = fim do trecho do Pleximaker, ja cedido ao B1gSky e sem uso; poke = rotina de fabrica na L1; tabela = zerada no boot
# por nucleo: create/destroy/process de fabrica, alocador, carregador, janelas, ponto da fabrica (byte) com os 3 imediatos
NUCLEOS = [dict(fab=(0xb88134, 0xb88323, 0xb88353), alloc=0x8f70c0, release=0x8f6a2a, poke=0x12eac8, resto=0x80AAAAB0, tabela=0x80C00000, janelas=0x80C08000, gancho=0x80BE08A4),
           dict(fab=(0xbd012e, 0xbd031d, 0xbd034d), alloc=0xa83bf2, release=0xa83584, poke=0x12e4c8, resto=0x80DDC410, tabela=0x80F20000, janelas=0x80F28000, gancho=0x80F014B4)]
LDF = '''ARCHITECTURE(ADSP-SC589)
$OBJECTS = $COMMAND_LINE_OBJECTS;
$LIBRARIES = libcc.dlb, libc.dlb, libdsp.dlb;
MEMORY { m { TYPE(BW RAM) START(0x%08x) END(0x%08x) WIDTH(8) } }
PROCESSOR p0 {
  KEEP(%s)
  OUTPUT($COMMAND_LINE_OUTPUT_FILE)
  SECTIONS {
    code SW { INPUT_SECTIONS($OBJECTS(seg_swco) $LIBRARIES(seg_swco seg_int_code_sw seg_int_code)) } > m
    data BW { ___l2_uncached_start = .; ___l2_uncached_end = .;   /* faixa vazia: as janelas ficam na DDR */
              INPUT_SECTIONS($OBJECTS(seg_dmda) $LIBRARIES(seg_dmda seg_int_data)) } > m
  }
}
'''
def swaddr(b): return 0x800000 + (b - 0x80A00000) // 2

def ligar(objs, base, tam, entradas, pasta, nome):
    """-> (imagem como fica na memoria, [faixas de codigo em bytes], {entrada: SW})"""
    open(os.path.join(pasta, nome + '.ldf'), 'w').write(LDF % (base, base + tam - 1, ', '.join(e + '.' for e in entradas)))
    g.run(COMUM + objs + ['-T', nome + '.ldf', '-o', nome + '.dxe'], pasta)
    syms = g.run([os.path.join(g.CCES, 'elfsyms.exe'), nome + '.dxe'], pasta)
    d = open(os.path.join(pasta, nome + '.dxe'), 'rb').read()
    off, = struct.unpack_from('<I', d, 0x20); sz, n, st = struct.unpack_from('<3H', d, 0x2e)
    sh = [struct.unpack_from('<10I', d, off + i * sz) for i in range(n)]
    nomes = d[sh[st][4]:sh[st][4] + sh[st][5]]
    img, cod = bytearray(), []
    for s in sh:
        if not (s[2] & 2 and s[5]): continue
        assert s[1] == 1, 'secao sem conteudo (bss)'
        nm = nomes[s[0]:nomes.index(b'\0', s[0])].decode(); dados = d[s[4]:s[4] + s[5]]; a = s[3]
        if nm == 'code':
            a = g.byteaddr(a); dados = b''.join(dados[i:i+2][::-1] for i in range(0, len(dados), 2)); cod.append((a - base, a - base + len(dados)))
        assert base <= a and a + len(dados) <= base + tam, (nm, hex(a))
        fim = a - base + len(dados); img.extend(bytes(max(0, fim - len(img)))); img[a - base:fim] = dados
    img.extend(bytes(-len(img) % 4))
    pega = lambda e: int(re.findall(r'(?m)^\s*%s\.\s*=\s*(0x[0-9A-Fa-f]+);' % re.escape(e), syms)[0], 16)
    return bytes(img), cod, {e: pega(e) for e in entradas}

def realocar(a, b, cod, passo):
    """compara a mesma imagem ligada em dois enderecos -> lista de realocacoes; recusa diferenca que nao entenda"""
    ha, hb = (struct.unpack('<%dH' % (len(x) // 2), x) for x in (a, b)); out = []; i = 0
    assert len(ha) == len(hb), 'tamanho muda com o endereco'
    tipos = {passo // 2: 0, passo: 0x4000}
    while i < len(ha):
        if ha[i] == hb[i]: i += 1; continue
        if any(x <= 2 * i < y for x, y in cod):
            dif, o, t = ((hb[i] << 16 | hb[i+1]) - (ha[i] << 16 | ha[i+1])) & 0xffffffff, i, 0
        else:
            assert i % 2 == 0, 'palavra de dados desalinhada'
            dif, o, t = ((hb[i+1] << 16 | hb[i]) - (ha[i+1] << 16 | ha[i])) & 0xffffffff, i, 0x2000
        if dif not in tipos or o > 0x1fff: raise SystemExit('realocacao nao entendida em %x: %x' % (2 * i, dif))
        out.append(o | t | tipos[dif]); i += 2
    return out

def empacotar(fonte, pasta, ident=0x56460001, nome=None, tap=False, botoes=False, sem_texto=False):
    os.makedirs(pasta, exist_ok=True)
    r = subprocess.run([sys.executable, '-I', os.path.join(AQUI, 'info.py'), os.path.join(g.SPEC, 'tools'), os.path.abspath(fonte), os.path.join(os.path.abspath(pasta), 'pc')],
                       capture_output=True, text=True, errors='replace')
    if r.returncode: raise SystemExit(r.stdout + r.stderr)
    info = json.loads(r.stdout.strip().splitlines()[-1])
    if info['needs'] & 3: raise SystemExit('usa dry ou background, que o adaptador nao oferece')
    extra = []
    if tap:
        t = [i for i, q in enumerate(info['params'][:5]) if q.get('sync') is not None]
        if len(t) != 1: raise SystemExit('tap: preciso de um parametro de tempo entre os cinco primeiros')
        extra = ['-DAMPERO_TAP=%d' % t[0]]
    if botoes:
        extra = ['-DAMPERO_RAW']
        t = [(i, q['sync']) for i, q in enumerate(info['params']) if q.get('sync') is not None]
        if len(t) > 2 or len(t) == 2 and (t[0][1] == t[1][1] or any(info['params'][i]['unit'] == 4 for i, _ in t)): raise SystemExit('botoes: ate dois tempos com Sync, em ms, cada um com a sua chave')
        if t: extra += ['-DAMPERO_SYNC=%d' % t[0][0], '-DAMPERO_SYNC_SWITCH=%d' % t[0][1]]
        if len(t) == 2: extra += ['-DAMPERO_SYNC2=%d' % t[1][0], '-DAMPERO_SYNC2_SWITCH=%d' % t[1][1]]
        if t and info['params'][t[0][0]]['unit'] == 4: extra.append('-DAMPERO_SYNC_HZ')      # VFX_HZ: a figura vira frequencia
    if sem_texto: extra = extra + ['-DVFX_SEM_TEXTO']
    fontes = [os.path.join(SLOT, 'slot_adapter.c'), os.path.abspath(fonte)]; objs = []
    for f in fontes:
        o = os.path.splitext(os.path.basename(f))[0] + '.doj'; objs.append(o)
        g.run(COMUM + extra + ['-Os', '-c99', '-I', os.path.join(g.SPEC, 'include'), '-I', SLOT, '-c', f, '-o', o], pasta)
    ent = ('slot_create', 'vfx_destroy', 'vfx_process'); B0, passo = 0x80C10000, 0x21000
    a, cod, e = ligar(objs, B0, 0x4000, ent, pasta, 'a'); b, _, e2 = ligar(objs, B0 + passo, 0x4000, ent, pasta, 'b')
    rel = realocar(a, b, cod, passo)
    assert all(e2[k] - e[k] == passo // 2 for k in ent)
    bloco = info.get('block'); bloco = vfxfile.BLOCKS[bloco] if isinstance(bloco, int) else (bloco or 'drive')
    rec = struct.pack('<8I', ident, vfxfile.BLOCKS.index(bloco), B0, len(a), len(rel), *[e[k] - swaddr(B0) for k in ent])
    c = vfxfile.pack_container(ALVO, ABI, bloco, ident, nome or info['name'], rec + a + struct.pack('<%dH' % len(rel), *rel))
    if botoes: c += bytes(-len(c) % 4) + descricao.monta(info, os.path.abspath(fonte))
    if len(c) > MAX and not sem_texto: return empacotar(fonte, pasta, ident, nome, tap, botoes, True)      # os nomes ja estao na descricao
    if len(c) > MAX: raise SystemExit('%s: %d bytes, o slot aceita %d' % (info['name'], len(c), MAX))
    return c, dict(info, imagem=len(a), realocacoes=len(rel), total=len(c))

def carregador(pasta):
    """uma copia para os dois nucleos -> (endereco, imagem, por nucleo: dados e desvios [(byte, bytes)], trocas na fabrica [(byte, antigo, novo)])"""
    os.makedirs(pasta, exist_ok=True)
    g.run(COMUM + ['-Os', '-c99', '-I', SLOT, '-c', os.path.join(SLOT, 'loader.c'), '-o', 'loader.doj'], pasta)
    ent = ('slot_create_hook', 'slot_destroy_hook', 'slot_process_hook')
    img, _, e = ligar(['loader.doj'], LOADER, 0x1000, ent, pasta, 'loader')
    ins = lambda op, v: struct.pack('<3H', op, v >> 16, v & 0xffff); out = []
    for c in NUCLEOS:
        a = c['resto']                                      # 32 bytes de dados e tres desvios: R12 = dados; JUMP comum
        d = struct.pack('<8I', *c['fab'], c['alloc'], c['release'], c['poke'], c['tabela'], c['janelas'])
        d += b''.join(ins(0x0f0c, a) + ins(0x063e, e[x]) for x in ent)
        trocas = [(c['gancho'] + 6 * i, ins(op, c['fab'][i]), ins(op, swaddr(a + 32 + 12 * i))) for i, op in enumerate((0x0f1c, 0x0f1d, 0x0f2c))]
        out.append(([(a, d)], trocas))
    return LOADER, img, out

if __name__ == '__main__':
    c, i = empacotar(sys.argv[1], sys.argv[3], tap=sys.argv[4:] == ['tap'], botoes=sys.argv[4:] == ['botoes']); open(sys.argv[2], 'wb').write(c)
    print('%s: %d bytes no slot (imagem %d, %d realocacoes)' % (i['name'], i['total'], i['imagem'], i['realocacoes']))
