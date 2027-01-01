"""Roda o FileSys.c do proprio firmware V1.7.0 (codigo ARM original, no Unicorn) sobre uma flash NOR simulada.
Testa o acrescimo de um 8o tipo de registro (favoritos) sem perder os dados existentes.
uso (na raiz): python -I tools/sim/fs_sim.py [gravacoes_aleatorias] [semente]
Limites: a flash e criada pelo proprio firmware a partir de apagada (nao e um dump do pedal);
nao simula queda de energia, temporizacao nem o restante do boot."""
import random, struct, sys
from unicorn import *
from unicorn.arm_const import *

B = 0x80DB3AD0
img = open('extraido_v170/s0_tipo00_mcu_rt1052.bin', 'rb').read()
CFG = 0x80E5D304
FS_BASE, FS_SIZE = struct.unpack_from('<II', img, CFG - B)
run = lambda off: off - 0x1C                       # bloco 1 roda em offset - 0x1C
F_READ, F_PROG, F_ERASE, F_ASSERT = run(0x26238), run(0x10E10), run(0x0E0B8), run(0x47244)
MOUNT, READ, WRITE = run(0x10528), run(0x105BC), run(0x10930)
STOP, BUF = 0x000F0000, 0x200C0000

STOCK = {0: (2048, 300), 1: (2632, 1), 2: (8224, 50), 3: (168, 5), 4: (2048, 5), 5: (8864, 30), 6: (8004, 30)}
FAV = 7
FAV_REC, FAV_N = 544, 100


class Pedal:
    """Um boot: RAM nova, mesma flash."""

    def __init__(self, flash, favoritos=False, imagem=None):
        imagem = img if imagem is None else imagem
        self.flash = flash
        self.erases, self.progs = set(), 0
        u = self.u = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
        u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M7)
        u.mem_map(0, 0x100000)
        u.mem_write(0, imagem[0x1C:0x4C388])
        u.mem_map(0x80D00000, 0x600000)
        u.mem_write(B, imagem)
        for base in (0x20000000, 0x20200000):
            u.mem_map(base, 0x100000)
        u.mem_map(0x40000000, 0x600000)
        for addr, fn in ((F_READ, self.f_read), (F_PROG, self.f_prog), (F_ERASE, self.f_erase), (F_ASSERT, self.f_assert)):
            u.hook_add(UC_HOOK_CODE, fn, begin=addr, end=addr)
        if favoritos:
            assert u.mem_read(CFG + 8, 1)[0] == 7
            for off in (10 + 2 * FAV, 26 + 2 * FAV):
                assert bytes(u.mem_read(CFG + off, 2)) == b'\0\0', 'vaga do 8o tipo nao esta livre'
            u.mem_write(CFG + 8, b'\x08')
            u.mem_write(CFG + 10 + 2 * FAV, struct.pack('<H', FAV_REC))
            u.mem_write(CFG + 26 + 2 * FAV, struct.pack('<H', FAV_N))
        self.call(MOUNT, CFG)

    def regs(self):
        return [self.u.reg_read(r) for r in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2)]

    def ret(self, v=0):
        self.u.reg_write(UC_ARM_REG_R0, v)
        self.u.reg_write(UC_ARM_REG_PC, self.u.reg_read(UC_ARM_REG_LR) | 1)

    def off(self, addr, n):
        assert FS_BASE <= addr and addr + n <= FS_BASE + FS_SIZE, 'acesso fora do sistema de arquivos %#x+%d' % (addr, n)
        return addr - FS_BASE

    def f_read(self, u, *_):
        addr, n, buf = self.regs()
        o = self.off(addr, n)
        u.mem_write(buf, bytes(self.flash[o:o + n]))
        self.ret()

    def f_prog(self, u, *_):
        src, addr, n = self.regs()
        o = self.off(addr, n)
        data = u.mem_read(src, n) if n else b''
        for i, v in enumerate(data):               # NOR: gravar so leva bit de 1 para 0
            self.flash[o + i] &= v
        self.progs += 1
        self.ret()

    def f_erase(self, u, *_):
        addr = self.regs()[0]
        o = self.off(addr, 4096)
        assert o % 4096 == 0
        self.flash[o:o + 4096] = b'\xff' * 4096
        self.erases.add(o)
        self.ret()

    def f_assert(self, u, *_):
        raise AssertionError('assert do firmware, chamado de %#x' % u.reg_read(UC_ARM_REG_LR))

    def call(self, fn, *args):
        u = self.u
        for r, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), args):
            u.reg_write(r, v)
        u.reg_write(UC_ARM_REG_SP, 0x200F0000)
        u.reg_write(UC_ARM_REG_LR, STOP | 1)
        u.emu_start(fn | 1, STOP, count=50_000_000)
        assert u.reg_read(UC_ARM_REG_PC) == STOP, 'nao retornou'
        return u.reg_read(UC_ARM_REG_R0)

    def write(self, t, i, data):
        self.u.mem_write(BUF, data)
        return self.call(WRITE, t, i, BUF, len(data))

    def read(self, t, i, n):
        self.u.mem_write(BUF, b'\xaa' * n)
        r = self.call(READ, t, i, BUF, n)
        return r, bytes(self.u.mem_read(BUF, n))


def confere(p, ref, titulo):
    ruins = [k for k, d in ref.items() if p.read(*k, len(d)) != (len(d), d)]
    print('%-58s %4d registros, %d diferentes %s' % (titulo, len(ref), len(ruins), ruins[:6] if ruins else ''))
    return not ruins


def main():
    n_rand = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    flash = bytearray(b'\xff' * FS_SIZE)
    ref, fav, ok = {}, {}, []

    def grava(p, destino, t, i, size):
        d = rng.randbytes(size)
        r = p.write(t, i, d)
        assert r == size, 'gravacao falhou tipo %d indice %d: %#x' % (t, i, r)
        destino[(t, i)] = d

    def embaralha(p, destino, tipos, vezes):
        for _ in range(vezes):
            t = rng.choice(list(tipos))
            grava(p, destino, t, rng.randrange(tipos[t][1]), tipos[t][0])

    p = Pedal(flash)
    for t, (size, cnt) in STOCK.items():
        for i in range(cnt):
            grava(p, ref, t, i, size)
    embaralha(p, ref, STOCK, n_rand)
    ok.append(confere(p, ref, '1. firmware original: tudo gravado'))
    ok.append(confere(Pedal(flash), ref, '2. firmware original: apos reiniciar'))

    antes = bytes(flash)
    p = Pedal(flash, favoritos=True)
    mud = [o for o in range(0, FS_SIZE, 4096) if flash[o:o + 4096] != antes[o:o + 4096]]
    print('   primeiro boot com favoritos: setores alterados (offset):', [hex(o) for o in mud])
    ok.append(confere(p, ref, '3. primeiro boot com o 8o tipo'))
    print('   leitura de favorito ainda nao gravado devolve', p.read(FAV, 0, FAV_REC)[0])
    for i in range(FAV_N):
        grava(p, fav, FAV, i, FAV_REC)
    embaralha(p, ref, STOCK, n_rand)
    embaralha(p, fav, {FAV: (FAV_REC, FAV_N)}, n_rand // 3)
    ok.append(confere(p, ref, '4. patches etc. apos gravar favoritos e regravar'))
    ok.append(confere(p, fav, '5. favoritos'))
    p = Pedal(flash, favoritos=True)
    ok.append(confere(p, ref, '6. apos reiniciar: patches etc.'))
    ok.append(confere(p, fav, '7. apos reiniciar: favoritos'))

    p = Pedal(flash)
    ok.append(confere(p, ref, '8. volta ao firmware original'))
    embaralha(p, ref, STOCK, n_rand)
    ok.append(confere(p, ref, '9. original, apos mais gravacoes'))
    p = Pedal(flash, favoritos=True)
    ok.append(confere(p, ref, '10. de novo com favoritos: patches etc.'))
    sobrou = sum(p.read(*k, len(d)) == (len(d), d) for k, d in fav.items())
    print('    favoritos que sobreviveram a ida e volta: %d de %d' % (sobrou, len(fav)))
    print('RESULTADO:', 'tudo conferiu' if all(ok) else 'HOUVE DIFERENCA')


if __name__ == '__main__':
    main()
