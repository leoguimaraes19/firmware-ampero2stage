"""Prova no computador: um efeito dentro de um arquivo .clo, partido em mensagens MIDI SysEx como o editor faz,
atravessa o receptor USB original do pedal (codigo ARM no Unicorn) e chega intacto ao slot do Sound Clone.
Nada e enviado ao pedal. Nao cobre: cabo/driver USB, o importador do editor, DSP.
uso (na raiz): python -I tools/sim/clo_usb_sim.py [arquivo.vfx]"""
import contextlib, io, os, sys
sys.path.insert(0, 'tools'); sys.path.insert(0, 'tools/sim'); sys.path.insert(0, 'plataforma')
arq = sys.argv[1] if len(sys.argv) > 1 else None
sys.argv = sys.argv[:1]
from fs_sim import *
import mcu_ram, clo
from lzo import lzo1x
from unicorn import UC_HOOK_CODE

POLL, RECEBE_INIT, DESPACHA = run(0x25CF8), run(0x25CB4), run(0xA860)
MANDA = run(0x2415C)
SLOT, REC = 29, 8864
LE_USB, ESCREVE_USB = 0x000E0000, 0x000E0010


def boot(flash):
    p = Pedal(flash); u = p.u
    for dst, dados in mcu_ram.regions(img).items():
        if dst < 0x80000000: u.mem_write(dst, dados)
    u.mem_map(0x80900000, 0x200000)
    p.call(MOUNT, CFG)
    p.heap, p.entrada, p.saida, p.assertos = 0x20040000, [], [], []

    def malloc(u, *_):
        n = p.regs()[0]; n = (n + 15) & ~7
        if p.heap + n > 0x200A0000: p.heap = 0x20040000
        a = p.heap; p.heap += n; p.ret(a)

    def le(u, *_):
        b = p.entrada.pop(0) if p.entrada else b''
        assert len(b) <= p.regs()[1]; u.mem_write(p.regs()[0], b) if b else None; p.ret(len(b))

    def manda(u, *_):
        _, buf, n = p.regs(); p.saida.append(bytes(u.mem_read(buf, n))); p.ret(0)
    fora = {0x750: malloc, 0x2415C: manda}
    for o in (0x7AE, 0x3AB58, 0x24400, 0x34840, 0x1A0E0, 0x44EE, 0x4548, 0x42B4, 0x5960): fora[o] = lambda u, *_: p.ret(1)
    for o, fn in fora.items(): u.hook_add(UC_HOOK_CODE, fn, begin=run(o), end=run(o))
    u.hook_add(UC_HOOK_CODE, le, begin=LE_USB, end=LE_USB)
    p.call(RECEBE_INIT, LE_USB | 1, ESCREVE_USB | 1)
    return p


def poll(p):
    """O mesmo passo do laco de fabrica (0x6C2E..0x6C68): recebe e, com a mensagem completa, despacha."""
    p.u.mem_write(0x200D0000, b'\0' * 4)
    n = p.call(POLL, 0, 0, 0) & 0xFFFF
    if not n: return False
    p.u.mem_write(0x20020000, b'\0' * 0x5000)
    p.call(POLL, 0x20020000, n, 0x200D0000)
    tipo = struct.unpack('<H', p.u.mem_read(0x200D0000, 2))[0] >> 8
    p.call(DESPACHA, 0x20020000, n, tipo)
    return True


def envia(p, msg, seq, perde=(), troca=None):
    """Um pedaco por vez, esperando a confirmacao, como o editor."""
    completas = 0
    for i, q in enumerate(clo.quadros(msg, seq)):
        if i in perde: continue
        if troca and i == troca[0]: q = troca[1](q)
        p.entrada.append(q); completas += poll(p)
        if poll(p): completas += 1
    return completas


ok = []
def ver(t, c): ok.append(bool(c)); print('%-72s %s' % (t, 'ok' if c else 'FALHOU'))


ver('CRC igual ao da biblioteca do editor (vetor conferido na DLL)', clo.crc(b'123456789') == 0x374B)
rng = random.Random(7)
if arq: vfx = open(arq, 'rb').read()
else: vfx = b'VFX\0' + rng.randbytes(5364)
arquivo = clo.embrulha(vfx)
ver('.clo: 8840 bytes, marca VTSI, CRC do editor confere', len(arquivo) == 8840 and clo.confere(arquivo))
ver('efeito recuperado do .clo', clo.desembrulha(arquivo)[:len(vfx)] == vfx)
registro = clo.registro('Gain VFX', arquivo)

flash = bytearray(b'\xff' * FS_SIZE); p = boot(flash)
msg = clo.mensagem(SLOT, registro)
corpo = struct.pack('<I', SLOT) + registro
ver('LZO confere com um descompactador independente', bytes(lzo1x(msg[8:])[0]) == struct.pack('<HH', sum(corpo) & 0xFFFF, 0) + corpo)
qs = clo.quadros(msg, 1)
ver('%d bytes em %d pedacos (maior: %d bytes), 1 mensagem entregue' % (len(msg), len(qs), max(map(len, qs))), envia(p, msg, 1) == 1)
ver('slot %d igual ao arquivo' % SLOT, p.read(5, SLOT, REC) == (REC, registro))
tam14 = lambda q, i: q[i] | q[i + 1] << 7
ver('pedal responde uma vez, no fim, com o total recebido', len(p.saida) == 1 and p.saida[0][8] == 0x14 and tam14(p.saida[0], 11) == len(msg))
ver('segunda mensagem, numero novo', envia(p, clo.mensagem(3, registro), 2) == 1 and p.read(5, 3, REC) == (REC, registro))
ver('numero repetido e ignorado', envia(p, clo.mensagem(4, registro), 2) == 0 and p.read(5, 4, REC) != (REC, registro))
ver('apos religar', boot(flash).read(5, SLOT, REC) == (REC, registro))

flash = bytearray(b'\xff' * FS_SIZE); p = boot(flash); antes = bytes(flash)
msg = clo.mensagem(SLOT, registro)
envia(p, msg, 1, perde=(10,))
ver('pedaco perdido: nada gravado', bytes(flash) == antes)
volta = p.saida[0]
ver('pedaco perdido: pedal pede reenvio do ponto certo', volta[8] == 0x13 and tam14(volta, 11) == 10 * clo.PEDACO)
feito = 0
for q in clo.quadros(msg, 1)[tam14(volta, 11) // clo.PEDACO:]: p.entrada.append(q); feito += poll(p) + poll(p)
ver('reenvio a partir dali completa a gravacao', feito == 1 and p.read(5, SLOT, REC) == (REC, registro))
flash = bytearray(antes)
def estraga(q): q = bytearray(q); q[40] ^= 1; return bytes(q)
p = boot(flash); envia(p, msg, 1, troca=(10, estraga))
ver('byte trocado no caminho: nada gravado', bytes(flash) == antes)
print('RESULTADO:', 'tudo conferiu' if all(ok) else 'HOUVE FALHA'); sys.exit(not all(ok))
