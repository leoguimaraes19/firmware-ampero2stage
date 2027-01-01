"""Botoes proprios de cada .clo: roda as funcoes do MCU (patch_slot_botoes.py) no Unicorn, com o sistema de arquivos original
e uma flash simulada. Chama pelas funcoes gerais da fabrica, como a tela. Nao cobre: tela, DSP, SPI real.
uso (na raiz): python -I tools/sim/slot_botoes_sim.py <image.bin> <a Botoes.clo> <b Botoes.clo> <antigo.clo>"""
import struct, sys
sys.path.insert(0, 'tools'); sys.path.insert(0, 'tools/sim'); args = sys.argv[1:]; sys.argv = sys.argv[:1]
import fs_sim, mcu_ram
from fs_sim import *
from unicorn.arm_const import *
IMG = open(args[0], 'rb').read()[:4939776]; REC = 8864
ok = []
def ver(t, c, *x): ok.append(bool(c)); print('%-70s %s' % (t, 'ok' if c else 'FALHOU'), *x)
p = Pedal(bytearray(b'\xff' * FS_SIZE), imagem=IMG); u = p.u
for dst, dados in mcu_ram.regions(IMG).items():
    if dst < 0x80000000: u.mem_write(dst, dados)
u.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
p.call(MOUNT, CFG)
pilha = {'n': 0, 'topo': 0x200A0000, 'aberto': 0}
def malloc(u, *_): pilha['n'] += 1; pilha['aberto'] += 1; p.ret(pilha['topo'])
def solta(u, *_): pilha['aberto'] -= 1; p.ret(0)
u.hook_add(UC_HOOK_CODE, malloc, begin=0x734, end=0x734); u.hook_add(UC_HOOK_CODE, solta, begin=0x792, end=0x792)
def fmt(u, *_):                                      # '%.0f' de fabrica: usa double, que este modelo do Unicorn nao tem
    u.mem_write(u.reg_read(UC_ARM_REG_R0), b'%.0f\0' % s0()); p.ret(0)
u.hook_add(UC_HOOK_CODE, fmt, begin=0x35D80, end=0x35D80)
def grava(slot, arq):
    d = open(arq, 'rb').read() if isinstance(arq, str) else arq
    u.mem_write(0x20090000, b'Teste'.ljust(20, b'\0') + struct.pack('<I', 1) + d); return p.call(WRITE, 5, slot, 0x20090000, REC)
PAR = 0x200B0000
def par(v): u.mem_write(PAR, struct.pack('<25f', *(list(v) + [0] * (25 - len(v)))))
def s0(v=None):
    if v is not None: u.reg_write(UC_ARM_REG_S0, struct.unpack('<I', struct.pack('<f', v))[0])
    return struct.unpack('<f', struct.pack('<I', u.reg_read(UC_ARM_REG_S0)))[0]
def texto(a): b = bytes(u.mem_read(a & 0xFFFFFFFF, 40)); return b[:b.index(b'\0')].decode('latin1')
F = lambda a, *x: p.call(a & ~1, *x)
total = lambda s: F(0x80E22138, 16, s)
nome = lambda s, k: texto(F(0x80E22068, 16, s, k))
def num(f, s, k): F(f, 16, s, k, PAR); return round(s0(), 3)
mx = lambda s, k: num(0x80E2DD54, s, k)
mn = lambda s, k: num(0x80E2DED0, s, k)
def dire(tab, *x): return F(struct.unpack('<I', u.mem_read(tab + 64, 4))[0], *x)
def dnum(tab, s, k): dire(tab, 0, s, k, PAR); return round(s0(), 3)
def txt(s, k, v): s0(v); return texto(F(0x80E2E4A4, 16, s, k, PAR))
grava(3, args[1]); grava(7, args[2]); grava(9, args[0 + 3]); par([])
E3 = ['Mix', 'Time', 'Feedback', 'Type', 'Mod', 'Tone', 'Sync', 'Trail']
E7 = ['Mix', 'Pre Delay', 'Decay', 'Type', 'Tone', 'Mod', 'Trail']
FAB = ['Gain', 'Volume', 'Bass', 'Middle', 'Treble']
ver('slot 3: nomes do delay', [nome(3, k) for k in range(total(3))] == E3, [nome(3, k) for k in range(total(3))])
ver('slot 7: nomes do reverb', [nome(7, k) for k in range(total(7))] == E7, [nome(7, k) for k in range(total(7))])
ver('slot 9 (.clo antigo): nomes de fabrica', [nome(9, k) for k in range(total(9))] == FAB)
ver('slot 0 (vazio): nomes de fabrica', [nome(0, k) for k in range(total(0))] == FAB)
ver('faixas do Time', (mn(3, 1), mx(3, 1), dnum(0x80E924E4, 3, 1), dnum(0x80E9252C, 3, 1)) == (40, 1200, 380, 1))
ver('faixas de fabrica no slot 0', (mn(0, 1), mx(0, 1), dnum(0x80E924E4, 0, 1), dnum(0x80E9252C, 0, 1)) == (0, 100, 50, 1))
ver('texto do tempo e do Type', (txt(3, 1, 388), txt(3, 3, 1), txt(3, 6, 1), txt(3, 7, 0), txt(3, 0, 35)) == ('388ms', 'Tape', 'On', 'Off', '35'), txt(3, 1, 388))
ver('opcoes do reverb', [txt(7, 3, i) for i in range(6)] == ['Room', 'Spring', 'Hall', 'Bloom', 'Cloud', 'Shimmer'])
ver('valor fora da faixa', (txt(7, 3, 9), txt(3, 3, -1)) == ('Error', 'Error'))
ver('texto de fabrica no slot 0', txt(0, 0, 50) == '50', txt(0, 0, 50))
v = [35, 380, 35, 0, 30, 60, 1, 1]; par(v)
dire(0x80E92574, 0, 3, 6, PAR); w = struct.unpack('<25f', u.mem_read(PAR, 100))
ver('ligar o Sync leva o Time para 1/4', w[1] == 4 and w[2:8] == tuple(v[2:]))
ver('faixa e textos das figuras', (mn(3, 1), mx(3, 1), [txt(3, 1, i) for i in range(11)]) == (0, 10, '1/1 1/2 1/2D 1/2T 1/4 1/4D 1/4T 1/8 1/8D 1/8T 1/16'.split()))
w = list(w); w[6] = 0; par(w); dire(0x80E92574, 0, 3, 6, PAR); w = struct.unpack('<25f', u.mem_read(PAR, 100))
ver('desligar volta ao padrao em ms', w[1] == 380)
sai = 0x200B0100
def chave(cat, s, k): u.mem_write(sai, b'\xee\xee'); F(0x80E204DC, cat, s, k, sai); return s0(), struct.unpack('<H', u.mem_read(sai, 2))[0]
ver('chave: Sync do slot 3 comanda o botao 1', chave(16, 3, 6) == (1.0, 1), chave(16, 3, 6))
ver('chave: outros botoes e outros slots nao', [chave(16, 3, 0)[0], chave(16, 7, 6)[0], chave(16, 0, 0)[0]] == [0, 0, 0])
ver('chave: delay de fabrica continua', chave(10, 0, 4) == (1.0, 1), chave(10, 0, 4))
ver('chave: outras categorias nao', [chave(c, 0, 0)[0] for c in (0, 3, 11, 15)] == [0] * 4)
ver('ordem dos botoes', [dire(0x80E9237C, 0, 3, k) for k in range(8)] == list(range(8)) and [dire(0x80E923C4, 0, 3, k) for k in range(8)] == list(range(8)))
grava(3, args[2]); ver('outro arquivo no mesmo slot troca os nomes', [nome(3, k) for k in range(total(3))] == E7)
d = bytearray(open(args[1], 'rb').read()); n = struct.unpack_from('<I', d, 0x90)[0]; i = 0x88 + (n + 3 & ~3)
for j, q in enumerate((i + 20, i, i + 4, i + 6)):
    e = bytearray(d); e[q] ^= 0xFF; struct.pack_into('<H', e, 8, j); grava(3, bytes(e)); ver('descricao estragada %d: nomes de fabrica' % j, [nome(3, k) for k in range(total(3))] == FAB)
a = pilha['n']; [nome(7, k) for k in range(7)]; ver('nao le o arquivo inteiro a cada consulta', pilha['n'] == a)
for s in (10, 11, 12, 13, 14, 7): grava(s, args[1] if s != 7 else args[2])
ver('mais slots que a memoria', all([nome(s, k) for k in range(total(s))] == (E3 if s != 7 else E7) for s in (10, 11, 12, 13, 14, 7, 10)))
ver('toda memoria devolvida', pilha['aberto'] == 0)
le = {'n': 0}; u.hook_add(UC_HOOK_CODE, lambda *_: le.__setitem__('n', le['n'] + 1), begin=0x105A0, end=0x105A0)
[total(s) for s in range(8)]; le['n'] = 0; [(total(s), mx(s, 0)) for s in range(8) for _ in range(50)]
ver('consultas repetidas nao leem a flash', le['n'] == 0, le['n'])
grava(20, args[1]); a1 = total(20); grava(20, args[2]); a2 = total(20); u.mem_write(0x20090000, b'\xff' * REC); p.call(WRITE, 5, 20, 0x20090000, REC); a3 = total(20)
ver('troca de arquivo percebida ja na quantidade', (a1, a2, a3) == (8, 7, 5), (a1, a2, a3))
c = {'n': 0}; h = u.hook_add(UC_HOOK_CODE, lambda *_: c.__setitem__('n', c['n'] + 1)); total(10); u.hook_del(h); print('instrucoes por consulta:', c['n'])
print('RESULTADO:', 'tudo conferiu' if all(ok) else 'HOUVE FALHA'); sys.exit(not all(ok))
