"""O plugin CLAP (plataforma/reaper.py) contra as capturas do DSP simulado: o som que o arquivo .clo produziu no CCES (slot_um_efeito.py com BOTOES=1)
comparado com o plugin, pela interface CLAP, mais estado, blocos irregulares, desvio, mono e taxas.
uso: python -I tools/sim/reaper_confere.py <plugin.clap> <pasta com as capturas> """
import ctypes as C, glob, math, os, random, re, struct, sys
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); V, U, D, I = C.c_void_p, C.c_uint32, C.c_double, C.c_int32
class Ver(C.Structure): _fields_ = [('v', U * 3)]
class Desc(C.Structure): _fields_ = [('v', Ver), ('id', C.c_char_p), ('name', C.c_char_p), ('vendor', C.c_char_p), ('u', C.c_char_p * 3), ('version', C.c_char_p), ('desc', C.c_char_p), ('feat', V)]
class Par(C.Structure): _fields_ = [('size', U), ('time', U), ('space', C.c_uint16), ('type', C.c_uint16), ('flags', U), ('id', U), ('cookie', V), ('note', I), ('p', C.c_int16 * 3), ('value', D)]
class Tra(C.Structure): _fields_ = [('size', U), ('time', U), ('space', C.c_uint16), ('type', C.c_uint16), ('hf', U), ('flags', U), ('beats', C.c_int64), ('secs', C.c_int64), ('tempo', D), ('inc', D), ('resto', C.c_char * 80)]
class Aud(C.Structure): _fields_ = [('d32', V), ('d64', V), ('ch', U), ('lat', U), ('const', C.c_uint64)]
SZ, GT = C.CFUNCTYPE(U, V), C.CFUNCTYPE(V, V, U)
class Ein(C.Structure): _fields_ = [('ctx', V), ('size', SZ), ('get', GT)]
class Proc(C.Structure): _fields_ = [('steady', C.c_int64), ('n', U), ('tr', V), ('i', V), ('o', V), ('ni', U), ('no', U), ('ein', V), ('eout', V)]
class Info(C.Structure): _fields_ = [('id', U), ('flags', U), ('cookie', V), ('name', C.c_char * 256), ('mod', C.c_char * 1024), ('min', D), ('max', D), ('def_', D)]
SIO = C.CFUNCTYPE(C.c_int64, V, V, C.c_uint64)
class Str(C.Structure): _fields_ = [('ctx', V), ('io', SIO)]
class Plug(C.Structure): _fields_ = [('desc', C.POINTER(Desc)), ('data', V), ('init', C.CFUNCTYPE(C.c_bool, V)), ('destroy', C.CFUNCTYPE(None, V)), ('activate', C.CFUNCTYPE(C.c_bool, V, D, U, U)), ('deactivate', C.CFUNCTYPE(None, V)),
    ('start', C.CFUNCTYPE(C.c_bool, V)), ('stop', C.CFUNCTYPE(None, V)), ('reset', C.CFUNCTYPE(None, V)), ('process', C.CFUNCTYPE(I, V, V)), ('ext', C.CFUNCTYPE(V, V, C.c_char_p)), ('main', C.CFUNCTYPE(None, V))]
class Fac(C.Structure): _fields_ = [('count', C.CFUNCTYPE(U, V)), ('desc', C.CFUNCTYPE(C.POINTER(Desc), V, U)), ('create', C.CFUNCTYPE(C.POINTER(Plug), V, V, C.c_char_p))]
class Ent(C.Structure): _fields_ = [('v', Ver), ('init', C.CFUNCTYPE(C.c_bool, C.c_char_p)), ('deinit', C.CFUNCTYPE(None)), ('factory', C.CFUNCTYPE(V, C.c_char_p))]
class Pars(C.Structure): _fields_ = [('count', C.CFUNCTYPE(U, V)), ('info', C.CFUNCTYPE(C.c_bool, V, U, C.POINTER(Info))), ('get', C.CFUNCTYPE(C.c_bool, V, U, C.POINTER(D))), ('text', C.CFUNCTYPE(C.c_bool, V, U, D, C.c_char_p, U)),
    ('from_', C.CFUNCTYPE(C.c_bool, V, U, C.c_char_p, C.POINTER(D))), ('flush', V)]
class Sta(C.Structure): _fields_ = [('save', C.CFUNCTYPE(C.c_bool, V, V)), ('load', C.CFUNCTYPE(C.c_bool, V, V))]
dll = C.CDLL(os.path.abspath(sys.argv[1])); ent = Ent.in_dll(dll, 'clap_entry'); assert ent.init(b''); fac = C.cast(ent.factory(b'clap.plugin-factory'), C.POINTER(Fac)); F = C.cast(fac, V)
nomes = {}
for i in range(fac.contents.count(F)): d = fac.contents.desc(F, i).contents; nomes[d.desc.decode().replace('Mesmo codigo de ', '')] = (d.id, d.name.decode())
falhas = []
def ok(c, t): print('ok   ' if c else 'FALHA', t); falhas.append(t) if not c else None

class Inst:
    def __init__(s, ident, taxa=44100):
        s.h = fac.contents.create(F, None, ident); s.p = s.h.contents; s.v = C.cast(s.h, V); assert s.p.init(s.v); s.ativo = s.p.activate(s.v, taxa, 1, 4096)
        s.par = C.cast(s.p.ext(s.v, b'clap.params'), C.POINTER(Pars)).contents; s.sta = C.cast(s.p.ext(s.v, b'clap.state'), C.POINTER(Sta)).contents; s.ps = []
        for i in range(s.par.count(s.v)): x = Info(); assert s.par.info(s.v, i, C.byref(x)); s.ps.append(x)
    def roda(s, lr, ev=(), ms=500, mono=False):
        """lr: lista intercalada; ev: [(amostra, id, valor)]"""
        n = len(lr) // 2; a = [(C.c_float * n)(*lr[c::2]) for c in (0, 1)]; b = [(C.c_float * n)() for _ in (0, 1)]; nc = 1 if mono else 2
        pa = (V * 2)(*[C.addressof(x) for x in a]); pb = (V * 2)(*[C.addressof(x) for x in b]); ia = Aud(C.addressof(pa), None, nc, 0, 0); oa = Aud(C.addressof(pb), None, 2, 0, 0)
        es = [Par(C.sizeof(Par), t, 0, 5, 0, i, None, -1, (C.c_int16 * 3)(-1, -1, -1), v) for t, i, v in ev]; ein = Ein(None, SZ(lambda _: len(es)), GT(lambda _, i: C.addressof(es[i])))
        tr = Tra(C.sizeof(Tra), 0, 0, 9, 0, 1, 0, 0, 60000 / ms, 0, b''); c = Proc(0, n, C.addressof(tr), C.addressof(ia), C.addressof(oa), 1, 1, C.addressof(ein), None)
        s.p.process(s.v, C.byref(c)); return [x for t in zip(b[0], b[1]) for x in t]
    def salva(s):
        b = bytearray(); f = SIO(lambda _, p, n: (b.extend(C.string_at(p, n)), n)[1]); assert s.sta.save(s.v, C.byref(Str(None, f))); return bytes(b)
    def abre(s, d):
        at = [0]
        def le(_, p, n): n = min(n, 5, len(d) - at[0]); C.memmove(p, d[at[0]:at[0] + n], n); at[0] += n; return n
        f = SIO(le); return s.sta.load(s.v, C.byref(Str(None, f)))
    def valor(s, i): x = D(); assert s.par.get(s.v, i, C.byref(x)); return x.value
    def texto(s, i, v): b = C.create_string_buffer(64); assert s.par.text(s.v, i, v, b, 64); return b.value.decode()
    def fim(s): s.p.deactivate(s.v); s.p.destroy(s.v)

f32 = lambda x: struct.unpack('<f', struct.pack('<f', x))[0]
sinal = lambda b: [f32(f32(f32(0.001) * (i + 1)) + f32(f32(0.002) * b)) for i in range(64)]
clos = {n: open(os.path.join(RAIZ, 'efeitos', 'clo', n), 'rb').read() for n in nomes if n.endswith('.clo')}; vistos = {}       # o painel (Ampero II Stage) tem o proprio teste: reaper_painel_confere.py
for cap in sorted(glob.glob(os.path.join(sys.argv[2], '*', 'cap.bin'))):
    w = os.path.dirname(cap); seg = os.path.join(w, '87000000.bin'); t = os.path.join(w, 't.c')
    if not (os.path.exists(seg) and os.path.exists(t)): continue
    c = open(seg, 'rb').read(); t = open(t).read(); n = next((n for n, a in clos.items() if c[:6000] in a), None); tap = re.search(r'beat=b<(\d+)\?(\d+):(\d+)', t)
    if not n: continue
    nb = [int(x) for x in re.search(r'nb\[NP\]=\{(.*?)\}', t)[1].split(',')]; kn = [[float(y.strip('f')) for y in x.split(',')] for x in re.findall(r'\{([^{}]*)\}', re.search(r'kn\[NP\]\[12\]=(.*?);', t)[1])]
    d = open(cap, 'rb').read(); meio, t1, t2 = map(int, tap.groups()) if tap else (1 << 30, 500, 500)
    if len(d) != 256 * sum(nb): continue
    it = iter(struct.unpack_from('<64f', d, 256 * i) for i in range(len(d) // 256)); som = [[] for _ in nb]
    for b in range(max(nb)):
        for p in range(len(nb)):
            if b < nb[p]: som[p].append(next(it))
    for p, x in enumerate(kn):
        z = Inst(nomes[n][0]); notas = {q.id - 100: q.id for q in z.ps if 100 <= q.id < 200}; ids = [q.id for q in z.ps if q.id < 100]; ev = [(0, 200, 0)]
        nom = {q.id: q.name.decode() for q in z.ps}; chave = lambda i: next(j for j in ids if nom[j] == ('Sync' if 'Sync' in nom.values() else 'Sync' + nom[i][-2:]))
        for i in ids: ev.append((0, notas[i] if i in notas and x[chave(i)] >= .5 else i, x[i]))
        pior = 0; ig = tot = 0
        for b in range(nb[p] + 1):          # a saida sai um bloco depois
            y = z.roda(sinal(b), ev + ([(0, 200, 1)] if b == nb[p] - 2 else []), t1 if b < meio else t2); ev = []
            if b: 
                for u, v in zip(y, som[p][b - 1]): pior = max(pior, abs(u - v)); ig += u == v; tot += 1
        z.fim(); vistos.setdefault(n, 0); vistos[n] += 1
        ok(pior < 1e-5, '%-20s %s ajuste %d: %d de %d amostras identicas ao DSP simulado, maior diferenca %.2g' % (n, os.path.basename(w), p, ig, tot, pior))
ok(set(vistos) == set(clos), 'os %d efeitos comparados com capturas: %s' % (len(clos), vistos))
random.seed(1); ruido = [random.uniform(-.3, .3) for _ in range(2 * 44100)]
for n, (ident, nome) in nomes.items():
    z = Inst(ident); print('\n' + nome + ': ' + ', '.join('%s=%s' % (q.name.decode(), z.texto(q.id, q.def_)) for q in z.ps))
    ref = z.roda(ruido); y = []; w = Inst(ident); i = 0
    while i < len(ruido) // 2: k = random.randint(1, 700); y += w.roda(ruido[2 * i:2 * (i + k)]); i += k
    ok(y == ref, 'blocos de tamanho irregular dao o mesmo som'); ok(all(map(math.isfinite, ref)) and max(map(abs, ref)) < 2, 'saida finita, pico %.2f' % max(map(abs, ref)))
    ev = [(0, q.id, random.choice((q.min, q.max)) if q.id < 200 else 0) for q in z.ps]; z.roda(ruido[:64], ev); s = z.salva(); w2 = Inst(ident)
    ok(w2.abre(s) and w2.salva() == s and all(w2.valor(q.id) == z.valor(q.id) for q in z.ps), 'salvar e abrir o projeto mantem os valores'); ok(not w2.abre(b'lixo1234'), 'estado estranho recusado')
    x = D(); ok(all(z.par.from_(z.v, q.id, z.texto(q.id, v).encode(), C.byref(x)) and abs(x.value - v) < 1e-9 for q in z.ps for v in (q.min, q.max, q.def_)), 'texto digitado volta ao mesmo valor')
    w3 = Inst(ident, 48000); ok(w3.ativo and all(map(math.isfinite, w3.roda(ruido))), 'toca em 48 kHz'); w4 = Inst(ident, 96000); ok(not w4.ativo, 'recusa 96 kHz')
    w5 = Inst(ident); m = w5.roda(ruido, mono=True); w6 = Inst(ident); ok(m == w6.roda([v for v in ruido[::2] for _ in (0, 1)]), 'entrada mono = os dois lados iguais')
    for q in (z, w, w2, w3, w4, w5, w6): q.fim()
print('\n%s' % ('HOUVE FALHA: %d' % len(falhas) if falhas else 'TUDO CONFERIU')); sys.exit(bool(falhas))
