"""Prova no computador: um conteudo qualquer, gravado pelo comando USB de fabrica do Sound Clone (0x07000000, SET = 18),
fica no slot, sobrevive ao religar e sai intacto no envio ao DSP (0x30010015). Codigo ARM original no Unicorn, flash simulada.
Nao cobre: enquadramento USB, SPI real, DSP, tela. uso (na raiz): python -I tools/sim/slot_usb_sim.py"""
import random, struct, sys, zlib
sys.path.insert(0, 'tools'); sys.path.insert(0, 'tools/sim')
from fs_sim import *
import mcu_ram

HANDLER, ENVIA_ARQS, ENVIA_DSP = run(0x23B2A), run(0x27418), run(0x531C)
REC, DADOS, POS, SLOT = 8864, 8840, 3, 29


def boot(flash):
    p = Pedal(flash)
    u = p.u
    for dst, dados in mcu_ram.regions(img).items():
        if dst < 0x80000000: u.mem_write(dst, dados)
    p.call(MOUNT, CFG)
    p.heap, p.envios, p.soltos = 0x200A0000, [], 0

    def malloc(u, *_):
        n = p.regs()[0]; a = p.heap; p.heap += (n + 15) & ~7
        if p.heap > 0x200BF000: p.heap = 0x200A0000; a = p.heap; p.heap += (n + 15) & ~7
        p.ret(a)

    def dsp(u, *_):
        cmd, buf, n = p.regs(); p.envios.append((cmd, bytes(u.mem_read(buf, n)))); p.ret(1)
    fora = {0x750: malloc, 0x531C: dsp}
    for o in (0x7AE, 0x3AB58, 0x24400, 0x1A0E0, 0x44EE, 0x4548, 0x42B4, 0x5960): fora[o] = lambda u, *_: p.ret(1)
    for o, fn in fora.items(): u.hook_add(UC_HOOK_CODE, fn, begin=run(o), end=run(o))
    return p


def grava_usb(p, slot, registro, estraga=False):
    corpo = struct.pack('<I', slot) + registro
    soma = (sum(corpo) + estraga) & 0xFFFF
    msg = struct.pack('<IIHH', 0x07000000, 4 + len(corpo), soma, 0) + corpo
    assert len(msg) == 8880
    p.u.mem_write(0x20090000, msg)
    p.call(HANDLER, 0x20090000, len(msg), 18)


rng = random.Random(7)
dados = b'VFX\0' + rng.randbytes(DADOS - 4)
registro = b'Gain VFX'.ljust(20, b'\0') + struct.pack('<I', 1) + dados
flash = bytearray(b'\xff' * FS_SIZE)
ok = []
def ver(t, c): ok.append(bool(c)); print('%-66s %s' % (t, 'ok' if c else 'FALHOU'))

p = boot(flash)
antes = bytes(flash); grava_usb(p, SLOT, registro, estraga=True)
ver('soma errada: flash nao muda', bytes(flash) == antes)
grava_usb(p, SLOT, registro)
ver('gravado pelo comando USB e lido de volta', p.read(5, SLOT, REC) == (REC, registro))
antes = bytes(flash); grava_usb(p, 30, registro)
ver('slot 30 (nao existe): flash nao muda', bytes(flash) == antes)
p = boot(flash)
ver('apos religar', p.read(5, SLOT, REC) == (REC, registro))
u = p.u
ST = 0x20006570
u.mem_write(0x20004119, b'\x01')
for i in range(12): u.mem_write(ST + 2972 + 4 * i, struct.pack('<I', 0xFFFFFFFF)); u.mem_write(ST + 2957 + i, b'\xff')
u.mem_write(ST + 2972 + 4 * POS, struct.pack('<I', 0x0F000000 + SLOT))
cat = next((c for c in range(18) if p.call(run(0x4228), c, 0x0F000000 + SLOT) & 0xFFFFFFFF == SLOT), None)
print('categoria que converte o ID do Sound Clone:', cat)
u.mem_write(ST + 2957 + POS, bytes([cat if cat is not None else 16]))
u.mem_write(ST + 2812 + 131, bytes(range(12)))        # ordem fisica das posicoes
p.call(ENVIA_ARQS)
print('envios ao DSP:', [(hex(c), len(b)) for c, b in p.envios])
e = [b for c, b in p.envios if c == 0x30010015]
ver('um envio 0x30010015, posicao %d' % POS, len(e) == 1 and struct.unpack_from('<H', e[0])[0] == POS)
ver('os 8840 bytes chegam iguais ao envio', e and e[0][4:4 + DADOS] == dados)
print('RESULTADO:', 'tudo conferiu' if all(ok) else 'HOUVE FALHA'); sys.exit(not all(ok))
