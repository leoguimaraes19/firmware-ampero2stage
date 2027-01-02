"""Prova no computador de patch/patch_vfx_spec.py (parte do MCU), com o codigo do proprio firmware no Unicorn:
  transporte   os quadros das ferramentas da spec (upload.Link) entram pelas leituras USB e Bluetooth; as respostas sao lidas pelas mesmas ferramentas
  blocos       as tabelas que a tela consulta: grupo "VFX", nomes, IDs, custos, botoes e textos; as de fabrica, iguais as da imagem base
  preset->DSP  o montador da mensagem e o envio dos arquivos de slot, com o preset em RAM
Nao cobre: telas (ver tela_sim.py), driver USB, o enlace com o DSP, tempo.
uso (na raiz): python -I tools/sim/vfx_spec_sim.py <image.bin novo> <image.bin base> <pasta tools da spec> <efeito.vfx> [...]"""
import os, random, struct, sys
ARGS = sys.argv[1:]; AQUI = os.path.dirname(os.path.abspath(__file__)); sys.argv = sys.argv[:1]
for p in (AQUI, os.path.dirname(AQUI), os.path.join(AQUI, '../../plataforma'), ARGS[2]): sys.path.insert(0, p)
import fs_sim, mcu_ram, clo, transport, upload, vfxfile, zlib
from fs_sim import *
from unicorn import UC_HOOK_CODE
NOVO, ORIG = (open(a, 'rb').read() for a in ARGS[:2])
TAB = 0x80E91E24
CATS = {0: 'gate', 1: 'pre', 2: 'wah', 3: 'drive', 8: 'eq', 9: 'mod', 10: 'delay', 11: 'reverb'}
ok = []
def ver(t, c, d=''): ok.append(bool(c)); print('%-86s %s %s' % (t, 'ok' if c else 'FALHOU', d if not c else ''), flush=True)


class P(Pedal):
    def __init__(self, imagem, flash):
        self.im = imagem; mcu = imagem[:0x4b6000]
        super().__init__(flash, imagem=mcu)
        u = self.u; u.mem_map(0x80900000, 0x200000); u.mem_map(0x81300000, 0x400000); u.mem_map(0xE000E000, 0x1000)
        for dst, d in mcu_ram.regions(mcu).items():
            u.mem_write(dst, d)
        self.call(MOUNT, CFG)
        self.entrada, self.saida, self.heap, self.vivos, self.fila, self.enviados, self.avisos = [], [], 0x20040000, {}, 999, [], []
        self.semmem = False
        def malloc(u, *_):
            n = (self.regs()[0] + 15) & ~7
            if self.semmem: return self.ret(0)
            if self.heap + n > 0x20090000: self.heap = 0x20040000
            self.vivos[self.heap] = n; self.ret(self.heap); self.heap += n
        def free(u, *_): self.vivos.pop(self.regs()[0], None); self.ret()
        def le(u, *_):
            b = self.entrada.pop(0) if self.entrada else b''; assert len(b) <= self.regs()[1], 'quadro maior que o buffer'
            u.mem_write(self.regs()[0], b); self.ret(len(b))
        def manda(u, *_):
            a, n, _ = self.regs(); assert 0 < n <= 0x1E0
            if self.fila <= 0: return self.ret(0)
            self.fila -= 1; self.saida.append(bytes(u.mem_read(a, n))); self.ret(n)
        self.entrada_bt, self.saida_bt = [], []
        def le_bt(u, *_):
            b = self.entrada_bt.pop(0) if self.entrada_bt else b''; u.mem_write(self.regs()[0], b); self.ret(len(b))
        def manda_bt(u, *_):
            a, n, _ = self.regs(); assert 0 < n <= 0x1E0; self.saida_bt.append(bytes(u.mem_read(a, n))); self.ret(n)
        def aviso(u, *_): self.avisos.append(self.regs()); self.ret()
        def arq(u, *_):
            _, a, pos = self.regs(); self.enviados.append((pos, bytes(u.mem_read(a, 8840)))); self.ret(1)
        for o, f in ((0x734, malloc), (0x792, free), (0x34A6A, le), (0x34AC0, manda), (0x6B8C, le_bt), (0x6BD2, manda_bt), (0x3AB3C, aviso), (0x5060, arq), (0x5300, lambda u, *_: self.ret(1)))     :   # 0x5300: envio pelo SPI, que espera o DSP
            u.hook_add(UC_HOOK_CODE, f, begin=o, end=o)
        for o in (0x24400, 0x1A0E0): u.hook_add(UC_HOOK_CODE, lambda u, *_: self.ret(1), begin=o - 0x1C, end=o - 0x1C)
        from unicorn import UC_HOOK_MEM_UNMAPPED
        u.hook_add(UC_HOOK_MEM_UNMAPPED, lambda u, t, a, n, v, *_: print('memoria %#x, em %#x, de %#x' % (a, u.reg_read(UC_ARM_REG_PC), u.reg_read(UC_ARM_REG_LR))) and False)
        self.usb, = struct.unpack_from('<I', imagem, 0x2429C)          # literais que o boot registra, nao o nome da funcao
        self.bt, = struct.unpack_from('<I', imagem, 0x24288)
    # porta MIDI, para upload.Link
    def send(self, q): self.entrada.append(bytes(q)); self.volta()
    def volta(self): return self.call(self.usb & ~1, 0x200D0000, 0x200)
    def poll(self): self.volta(); s, self.saida = self.saida, []; return s
    # tabelas
    def t(self, tab, c, *a, f=None, r='i'):
        u = self.u
        fn, = struct.unpack('<I', u.mem_read(TAB + 72 * tab + 4 * c, 4))
        if f is not None: u.reg_write(UC_ARM_REG_S0, struct.unpack('<I', struct.pack('<f', f))[0])
        for i, v in enumerate(a[4:]): u.mem_write(0x200F0000 + 4 * i, struct.pack('<I', v & 0xffffffff))
        v = self.call(fn & ~1, *[x & 0xffffffff for x in a[:4]])
        if r == 'f': return struct.unpack('<f', struct.pack('<I', u.reg_read(UC_ARM_REG_S0)))[0]
        if r == 's': return bytes(u.mem_read(v, 40)).split(b'\0')[0].decode('latin1')
        return v - (1 << 32) if r == 'i' and v >> 31 else v
    def pos(self, tab, c, v):
        r = self.t(tab, c, v, 0x200E0000, 0x200E0002); return (r, *struct.unpack('<hh', self.u.mem_read(0x200E0000, 4)))


class Bt:
    """a mesma interface de porta, pelo receptor Bluetooth"""
    def __init__(self, p): self.p = p
    def volta(self): return self.p.call(self.p.bt & ~1, 0x200D0000, 0x200)
    def send(self, q): self.p.entrada_bt.append(bytes(q)); self.volta()
    def poll(self): self.volta(); s, self.p.saida_bt = self.p.saida_bt, []; return s


def troca(raw, off, novo, crc=True):
    b = bytearray(raw); b[off:off + len(novo)] = novo
    if crc: b[12:16] = struct.pack('<I', zlib.crc32(bytes(b[:12]) + bytes(4) + bytes(b[16:])))
    return bytes(b)
def estado(link, slot, raw):
    return transport.write_reply(link.ask(transport.message(transport.P_SET, 0x1000, struct.pack('<HH', slot, 0) + raw), 0x1000))[0]


docs = [vfxfile.load(open(a, 'rb').read()) for a in ARGS[3:]]
ef = [vfxfile.select(d, 'ampero-sharc', 1) for d in docs]
flash = bytearray(b'\xff' * FS_SIZE); p = P(NOVO, flash); link = upload.Link(p, timeout=3)

print('\n-- transporte'); i = link.info()
ver('0x1003: alvo, ABI, 30 slots de 8704 bytes, vazios', (i['target'], i['abi'], len(i['slots'])) == ('ampero-sharc', 1, 30) and all(s['empty'] and s['max_bytes'] == 8704 for s in i['slots']))
for n, (d, (m, raw)) in enumerate(zip(docs, ef), 1): upload.install(link, d, n, say=lambda *_: None)
i = link.info()
ver('0x1000: %d efeitos gravados e listados com bloco, ID e nome' % len(ef), all((s['block'], int(s['id'], 16), s['name']) == (m['block'], int(m['id'], 16), m['name']) for s, (m, _) in zip(i['slots'], ef)) and all(s['empty'] for s in i['slots'][len(ef):]))
ver('o registro do slot guarda o container inteiro', all(p.read(5, n, 8864)[1][160:160 + len(raw)] == raw for n, (_, raw) in enumerate(ef)))
ver('a tela de slots foi avisada a cada gravacao', len(p.avisos) == len(ef))
m0, r0 = ef[0]; antes = bytes(flash)
im0, = struct.unpack_from('<I', r0, 76)
casos = [('slot 0', 0, r0, 1), ('slot 31', 31, r0, 1), ('8708 bytes', 30, troca(r0 + bytes(8708 - len(r0)), 8, struct.pack('<I', 8708)), 2), ('20000 bytes', 30, r0 + bytes(20000 - len(r0)), 2),
         ('magica errada', 30, b'XFV\0' + r0[4:], 3), ('versao 4', 30, troca(r0, 4, b'\4\0'), 3), ('tamanho menor que o declarado', 30, r0[:-4], 3), ('um byte trocado', 30, troca(r0, 200, bytes([r0[200] ^ 1]), False), 4),
         ('outro alvo', 30, troca(r0, 16, b'gp150'.ljust(16, b'\0')), 5), ('ABI 2', 30, troca(r0, 32, b'\2\0'), 5), ('bloco amp', 30, troca(troca(r0, 34, b'\4'), 68, b'\4'), 6),
         ('ID do registro diferente', 30, troca(r0, 64, b'\1\2\3\4'), 8), ('bloco do registro diferente', 30, troca(r0, 68, b'\x08\0\0\0' if m0['block'] != 'reverb' else b'\0'), 8),
         ('imagem maior que o arquivo', 30, troca(r0, 76, struct.pack('<I', 0x7ffffffc)), 8), ('entrada fora da imagem', 30, troca(r0, 92, struct.pack('<I', im0)), 8), ('sem descricao dos botoes', 30, troca(r0, r0.index(b'KNB1'), b'XXXX'), 8)]
for nome, s, raw, quer in casos:
    e = estado(link, s, raw); ver('recusa: %s -> %d (%s)' % (nome, quer, transport.STATUS[quer]), e == quer, 'veio %d' % e)
ver('nenhuma recusa escreveu na flash', bytes(flash) == antes)
qs = transport.packetize(transport.write_request(30, r0), 99)
for q in qs[:5] + qs[6:]: p.send(q)
ver('pedaco perdido: sem confirmacao, nada gravado', not p.poll() and bytes(flash) == antes)
for q in qs[:7]: p.send(q)
ver('transferencia abandonada nao atrapalha a seguinte', link.info()['target'] == 'ampero-sharc')
p.fila = 0
for q in transport.packetize(transport.info_request(), 50): p.send(q)
saiu = len(p.saida); p.fila = 3; p.volta(); saiu3 = len(p.saida); p.fila = 999; r = p.poll()
ver('fila do USB cheia: a resposta espera e sai inteira', saiu == 0 and saiu3 == 3 and len(r) == 1 + (24 + 30 * 40 + 12 + 118) // 119, (saiu, saiu3, len(r)))
link.rx.clear()
outros = [q for q in clo.quadros(clo.mensagem(3, clo.registro('x', clo.embrulha(r0))), 5)][:6] + [b'\xf0\x7e\x7f\x06\x01\xf7', b'\xf0\x7f' + qs[0][2:-3] + b'\x01\x02\xf7']; volta = []
for q in outros: p.entrada.append(q); n = p.volta(); volta.append(bytes(p.u.mem_read(0x200D0000, n)))
ver('mensagens do editor da Hotone e outros SysEx seguem intactos para o firmware', volta == outros and not p.saida)
p.semmem = True; e = estado(link, 30, r0); p.semmem = False
ver('sem memoria livre: responde mesmo assim', e in (0, 7), e)
e = estado(link, 30, troca(r0, 16, b'ampero2-stage'.ljust(16, b'\0'))); ver('arquivo com o nome antigo do alvo (ampero2-stage): aceito', e == 0, e)
bt = Bt(p); lbt = upload.Link(bt, timeout=3); i = lbt.info()
ver('Bluetooth: 0x1003 responde, e nada sai pelo USB', i['target'] == 'ampero-sharc' and not p.saida)
upload.install(lbt, docs[0], 28, say=lambda *_: None); ver('Bluetooth: 0x1000 grava, sem nada pelo USB; o USB ve o efeito', not p.saida and link.info()['slots'][27]['name'] == m0['name'] and not p.saida_bt)
qs2 = transport.packetize(transport.write_request(29, r0), 77); antes2 = bytes(flash)
for q in qs2[:3]: p.send(q)
bt.send(transport.ack_frame(5)); bt.send(qs2[3])
ver('pedaco ou confirmacao do outro canal nao entra na transferencia', not p.saida and not p.saida_bt and bytes(flash) == antes2)
for q in qs2[3:]: p.send(q)
ver('   e ela termina pelo canal dela', p.saida and not p.saida_bt and link.info()['slots'][28]['name'] == m0['name'])
for q in qs2[:3]: p.send(q)
ver('pedido completo no outro canal: respondido; a transferencia parada nao grava', lbt.info()['target'] == 'ampero-sharc' and not p.saida)
p.saida.clear(); p.saida_bt.clear(); p.entrada_bt.append(outros[0]); n = bt.volta()
ver('Bluetooth: mensagem da Hotone segue intacta', bytes(p.u.mem_read(0x200D0000, n)) == outros[0] and not p.saida_bt)
p = P(NOVO, bytearray(antes)); flash = p.flash; link = upload.Link(p, timeout=3)
ver('apos religar', [s['name'] for s in link.info()['slots'][:len(ef)]] == [m['name'] for m, _ in ef])

print('\n-- 0x1001'); ruins = []; total = 0; vistos = {}
for b in vfxfile.BLOCKS:
    n = k = 0
    while True:
        try: q = transport.parse_query(link.ask(transport.query_request(b, n), 0x1001), 'ampero-sharc')
        except vfxfile.BadFile as e: ruins.append((b, n, str(e))); q = {'count': q['count'] if n else 999, 'installed': False, 'manifest': 1}
        if q['manifest'] is None: break
        if q['installed']: vistos[int(q['manifest']['id'], 16)] = q['manifest']
        n += 1; total += 1
    if b == 'amp': ver('amp: nenhum efeito', n == 0)
ver('%d efeitos descritos, todos aceitos por check_manifest' % total, not ruins, ruins[:8])
def limpo(m):
    f = lambda v: struct.unpack('<f', struct.pack('<f', v))[0]
    return [(q['name'], *[f(q[k]) for k in ('min', 'max', 'step', 'default')], q['idx'], q.get('unit'), q.get('sync'), q.get('switch', False), q.get('options')) for q in m['params']]
for m, _ in ef:
    v = vistos.get(int(m['id'], 16))
    ver('%s: o que o pedal responde e o manifesto do .vfx' % m['name'], v and (v['name'], v['block'], v.get('category'), v['cost'], limpo(v)) == (m['name'], m['block'], m.get('category'), m['cost'], limpo(m)), v)

print('\n-- blocos'); o = P(ORIG, bytearray(b'\xff' * FS_SIZE)); dif = []; paradas = set()
def resp(ped, im, c):
    try: return ped.t(im[0], c, *im[2], r=im[1])
    except AssertionError: paradas.add((im[0], c)); return 'assert'
for c in CATS:                                             # as de fabrica: mesmas respostas
    g0, t0 = o.t(4, c), o.t(7, c)
    for n in range(t0):
        a, b = o.pos(8, c, n), p.pos(8, c, n)
        if a != b: dif.append((c, n, a, b)); continue
        _, g, i = a; ident = o.t(10, c, g, i, r='u')
        k = o.t(17, c, g, i)
        for im in ((10, 'u', (g, i)), (14, 's', (g, i)), (15, 'i', (g, i)), (16, 'f', (g, i)), (17, 'i', (g, i)), (12, 'i', (g, i)), (13, 'i', (ident,))) + tuple((t, r, (g, i, x, 0x200E1000)) for x in range(k) for t, r in ((18, 's'), (19, 'i'), (20, 'i'), (21, 'i'), (22, 'f'), (23, 'f'), (24, 'f'), (25, 'f'))):
            if resp(o, im, c) != resp(p, im, c): dif.append((c, n, im))
        if o.pos(11, c, ident) != p.pos(11, c, ident): dif.append((c, n, 'id'))
ver('efeitos de fabrica: mesmas respostas das tabelas da imagem base', not dif, dif[:5]); print('   consultas que o proprio firmware recusa (tabela, categoria):', sorted(paradas))
for c, b in CATS.items():
    meus = sorted((m for m, _ in ef if m['block'] == b), key=lambda m: int(m['id'], 16)); G = o.t(4, c); T = o.t(7, c)
    ver('%-6s grupos %d%s, %d efeitos' % (b, G, ' + "VFX"' if meus else '', len(meus)), p.t(4, c) == G + bool(meus) and p.t(6, c, G) == len(meus) and (not meus or p.t(5, c, G, r='s') == 'VFX'))
    for i, m in enumerate(meus):
        ident = p.t(10, c, G, i, r='u'); ks = m['params']
        ver('   %-12s nome, ID (nao e de Sound Clone), posicao, custo, %d botoes' % (m['name'], len(ks)), p.t(14, c, G, i, r='s') == m['name'] and ident >> 24 == o.t(10, c, 0, 0, r='u') >> 24 != 0x0F
            and p.pos(11, c, ident) == (T + i, G, i) and (p.pos(8, c, T + i)[0] & 0xffffffff, *p.pos(8, c, T + i)[1:]) == (ident, G, i) and p.call(0x80E20DAC, c, T + i) == ident and p.t(13, c, ident) == 0 and abs(p.t(16, c, G, i, r='f') - m['cost'] * 11.2) < .01
            and p.t(17, c, G, i) == len(ks) and [p.t(18, c, G, i, k, r='s') for k in range(len(ks))] == [q['name'] for q in ks])
        for tb, key in ((22, 'min'), (23, 'max'), (24, 'default'), (25, 'step')):
            if any(abs(p.t(tb, c, G, i, k, 0x200E1000, r='f') - q[key]) > 1e-5 * max(1, abs(q[key])) for k, q in enumerate(ks)): ver('      ' + key, False)
        print('      ', ', '.join('%s %s' % (q['name'], p.t(28, c, G, i, k, 0x200E1000, 1, f=q['default'], r='s')) for k, q in enumerate(ks)))

print('\n-- Sound Clone'); nomes = [p.t(14, 16, 0, i, r='s') for i in range(len(ef) + 1)]
ver('a lista nao mostra o efeito como captura', all(x == '(VFX)' for x in nomes[:-1]) and nomes[-1] != '(VFX)', nomes)
print('\n-- preset -> DSP')
def preset(p, cadeia):
    for k in range(12):
        c, ident = cadeia[k] if k < len(cadeia) else (-1, 0)
        p.u.mem_write(0x20006570 + 0xB8D + k, struct.pack('b', c)); p.u.mem_write(0x20006570 + 0xB9C + 4 * k, struct.pack('<I', ident)); p.u.mem_write(0x20006570 + 0xAFC + 0x83 + k, bytes([k]))
    p.enviados = []; p.call(0x273FC)
    p.u.mem_write(0x20004119, b'\1'); p.u.mem_write(0x200E2000, bytes(0x200)); p.call(0x5944, 0x20006570 + 0xAFC, 0x200E2000)
    return [struct.unpack('<hxxi', p.u.mem_read(0x20009C48 + 0x10 + 0x7C * k, 8)) for k in range(12)], p.enviados
cat = {b: c for c, b in CATS.items()}
def ident(p, m): c = cat[m['block']]; return [p.t(10, c, o.t(4, c), i, r='u') for i in range(p.t(6, c, o.t(4, c))) if p.t(14, c, o.t(4, c), i, r='s') == m['name']][0]
cad = [(9, o.t(10, 9, 1, 0, r='u'))] + [(cat[m['block']], ident(p, m)) for m, _ in ef][:4]
msg, env = preset(p, cad)
ver('de fabrica: indice igual ao da imagem base', msg[0] == preset(o, cad[:1])[0][0], msg[0])
ver('VFX: categoria do proprio bloco, indice 0x1000 + slot', msg[1:len(cad)] == [(c, 0x1000 + k) for k, (c, _) in enumerate(cad[1:])], msg)
ver('os containers usados vao ao DSP, com a posicao certa', [(a, d[136:136 + len(ef[a - 1][1])] == ef[a - 1][1]) for a, d in env] == [(k, True) for k in range(1, len(cad))], [(a) for a, _ in env])
oito = [(cat[m['block']], ident(p, m)) for m, _ in ef]; cheia = (oito * 12)[:12]; p.u.mem_write(0x20010988 + 0x280, bytes(range(0xA0, 0xB0)))
msg, env = preset(p, cheia); resto = bytes(p.u.mem_read(0x20010988 + 0x280, 16))
ver('12 efeitos VFX no preset: todos vao, sem escrever sobre a cena (0x20010C0D)', len(env) == 12 and [m[1] >> 12 for m in msg] == [1] * 12 and all(resto[i] == 0xA0 + i for i in (0, 1, 3, 4, 5, 6, 7)), resto.hex())
p.enviados = []; estado(link, 1, ef[0][1]); n1 = len(p.enviados); p.enviados = []; estado(link, 30, ef[0][1])
ver('slot em uso regravado: o DSP recebe de novo; fora de uso: nao', n1 == 12 and not p.enviados, (n1, len(p.enviados))); msg, env = preset(p, cad)
estado(link, 1, ef[1][1]); estado(link, 29, ef[0][1])       # o efeito muda de slot: o preset continua valendo
msg, env = preset(p, cad)
ver('efeito em outro slot: o mesmo preset o encontra', msg[1] == (cad[1][0], 0x1000 + 28), msg[1])
ver('efeito em dois slots: aparece uma vez', p.t(6, cat[ef[1][0]['block']], o.t(4, cat[ef[1][0]['block']])) == sum(m['block'] == ef[1][0]['block'] for m, _ in ef))
falta = (9, o.t(10, 9, 0, 0, r='u') & 0xFF000000 | 0x812345); msg, env = preset(p, [falta])
ver('efeito que falta: indice 0x1000 + 30 e container vazio', msg[0] == (9, 0x101E) and len(env) == 1 and env[0][1][136:140] == b'VFX\0' and not any(env[0][1][140:]), msg[0])
G = o.t(4, 9); _, g, i = p.pos(11, 9, falta[1]); ver('   nome "VFX not found", sem botoes, nao derruba o firmware', p.t(14, 9, g, i, r='s') == 'VFX not found' and p.t(17, 9, g, i) == 0 and p.t(13, 9, falta[1]) == 0)
ver('   ID -> posicao -> ID devolve o mesmo, tambem com dois ausentes', all(p.call(0x80E20DAC, 9, p.pos(11, 9, x)[0]) == x for x in (falta[1], falta[1] + 5, falta[1])))
ver('   o ID do preset nao muda', struct.unpack('<I', p.u.mem_read(0x20006570 + 0xB9C, 4))[0] == falta[1])
ver('memoria devolvida', not p.vivos, p.vivos)
print('RESULTADO:', 'tudo conferiu' if all(ok) else '%d FALHAS' % ok.count(False)); sys.exit(not all(ok))
