"""Tela Favorites (FAV-TELA etapa C) no Unicorn. Roda o codigo original de arquivo, Copy, Paste e nomes de efeito;
so as funcoes graficas sao substituidas. NAO prova como a tela aparece nem o redesenho da cadeia depois de colar.
uso (na raiz): python -X utf8 -I tools/sim/fav3_sim.py <image_fav3.bin>"""
import json, random, struct, sys
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *
sys.path.insert(0, 'tools'); sys.path.insert(0, 'tools/sim')
import fs_sim as f
import mcu_ram

img = open(sys.argv[1], 'rb').read()[:0x4B6000]              # so a secao do MCU
RAM = mcu_ram.regions(open('extraido_v170/s0_tipo00_mcu_rt1052.bin', 'rb').read())
CAT = json.load(open('docs/categories_v170.json', encoding='utf-8'))


def alvo(o):
    def imm(p):
        a, c = struct.unpack_from('<HH', img, p)
        return ((a & 0xF) << 12) | ((a >> 10 & 1) << 11) | ((c >> 12 & 7) << 8) | (c & 0xFF)
    return ((imm(o + 4) << 16) | imm(o)) - 1


COPIAR, COLAR = f.B + 0x4CB2A, f.B + 0x4CAD0
CLIP, P = 0x20010C20, 0x20006570
PULAR = [f.run(x) for x in (0x42B4, 0x4228, 0x450C, 0x27418, 0x18974, 0x5F2C, 0x2EBBC, 0x8EA4)]
GUI = {n: alvo(o) for n, o in dict(Cria=0x4C7CE, Fim=0x4C800, Padrao=0x4DB06, Fundo=0x4DB10, Id=0x4DB2E,
                                   Cor=0x4C6B6, Fonte=0x4C670, PoeFonte=0x4D0E8, Texto=0x4DACA, Assert=0x4C530).items()}
MSG, PID = 0x200D0000, 0x200D0100
rng = random.Random(3)


class Boot(f.Pedal):
    def __init__(self, flash):
        super().__init__(flash, imagem=img)
        for base, dados in RAM.items():
            self.u.mem_write(base, dados)
        for a in PULAR:
            self.u.hook_add(UC_HOOK_CODE, lambda *_: self.ret(), begin=a, end=a)
        for n, a in GUI.items():
            self.u.hook_add(UC_HOOK_CODE, lambda u, e, s, n: self.gui(n), n, begin=a, end=a)
        self.janela, self.textos, self.fechou, self.sp_min = None, [], False, 0x200F0000

    def gui(self, n):
        r = [self.u.reg_read(x) for x in (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]
        self.sp_min = min(self.sp_min, self.u.reg_read(UC_ARM_REG_SP))
        assert n != 'Assert', 'assert do firmware (chamado de %#x)' % self.u.reg_read(UC_ARM_REG_LR)
        v = 0
        if n == 'Cria':
            assert r[1] == 1 and r[3] == 0
            t = struct.unpack('<IIhhhhhHiI', self.u.mem_read(r[0], 28))
            assert t[0] == 0x376DF and t[3:7] == (0, 0, 800, 480), t
            self.janela, self.ident, self.trata, self.fechou = 0x55, t[2], r[2], False
        elif n == 'Id':
            v = self.ident
        elif n == 'Fim':
            self.fechou = True
        elif n == 'Texto':
            self.textos.append(bytes(self.u.mem_read(r[0], 80)).split(b'\0')[0].decode('utf-8', 'replace'))
        elif n == 'Fonte':
            v = 0x811A1B90
        self.ret(v)

    def msg(self, ident, dado=0):
        self.u.mem_write(MSG, struct.pack('<IIII', ident, 0x55, 0, dado))
        self.call(self.trata, MSG)

    def desenha(self):
        del self.textos[:]
        self.msg(15)
        return list(self.textos)

    def toca(self, y, pressionado=0):
        self.u.mem_write(PID, struct.pack('<iiBB', 300, y, pressionado, 0))
        self.msg(576, PID)
        return self.fechou

    def linha(self, i):
        return self.toca(20 + 60 * i + 30)

    def poe(self, slot, cat, ident):
        self.u.mem_write(P + 2957 + slot, bytes([cat]))
        self.u.mem_write(P + 2972 + 4 * slot, struct.pack('<I', ident))
        for c in range(5):
            self.u.mem_write(P + 3028 + 1400 * c + 100 * slot, struct.pack('<25f', *[rng.uniform(0, 100) for _ in range(25)]))

    def modulo(self, s):
        r = lambda a, n: bytes(self.u.mem_read(a, n))
        return (r(P + 2957 + s, 1), r(P + 2972 + 4 * s, 4), r(P + 3028 + 100 * s, 100))


flash = bytearray(b'\xff' * f.FS_SIZE)
base = f.Pedal(flash)
dados = {}
for t, (size, cnt) in f.STOCK.items():
    for i in range(cnt):
        dados[(t, i)] = rng.randbytes(size)
        assert base.write(t, i, dados[(t, i)]) == size


def efeito(c, i):
    e = CAT[str(c)]['effects'][i]
    return c, int(e['id'], 16), e['name']


escolha = [efeito(3, 0), efeito(11, 2), efeito(10, 5), efeito(9, 1), efeito(4, 7)]
a = Boot(flash)
origem = []
for n, (c, ident, nome) in enumerate(escolha):
    a.poe(3, c, ident)
    origem.append(a.modulo(3))
    a.call(COPIAR, 3)
    assert a.janela and a.ident == 0x803
    t = a.desenha()
    assert t[n] == '%d  (vazio)' % (n + 1) and t[5:] == ['Sair sem salvar', 'SALVAR EM'], t
    assert not a.toca(20 + 60 * n + 30, pressionado=1)
    assert a.linha(n), 'nao fechou ao salvar'
print('salvar: 5 favoritos gravados')

b = Boot(flash)                                          # desligou e ligou
b.u.mem_write(P + 2, b'\x0c')
b.poe(7, 0, 0)
antes = b.modulo(7)
b.call(COLAR, 7)
assert b.janela and b.ident == 0x817 and b.modulo(7) == antes, 'Paste nao pode colar antes da escolha'
t = b.desenha()
print('lista apos religar:', t)
assert t[0] == 'Ultimo copiado' and t[6:] == ['Sair', 'CARREGAR']
for n, (c, ident, nome) in enumerate(escolha):
    assert t[n + 1].startswith('%d  %s' % (n + 1, CAT[str(c)]['category'])) and (c == 5 or t[n + 1].endswith(nome[:24])), (t[n + 1], nome)
for n in (1, 3, 0, 4, 2):
    b.call(COLAR, 7)
    assert b.linha(n + 1) and b.modulo(7) == origem[n], 'favorito %d' % (n + 1)
print('carregar: cada favorito devolve categoria, efeito e ajustes originais')
b.call(COLAR, 0)
assert b.linha(0) and b.modulo(0) == origem[4], 'ultimo copiado'
b.poe(5, 3, 0x1234)
antes = b.modulo(5)
b.call(COLAR, 5)
assert b.linha(6) and b.modulo(5) == antes, 'Sair nao pode mudar nada'
b.call(COPIAR, 5)
assert b.linha(5) and b.desenha()[0].startswith('1  '), 'Sair sem salvar'
assert Boot(flash).read(7, 5, 539)[0] == 539
print('ultimo copiado, Sair e Sair sem salvar: ok')

c = Boot(flash)
assert all(c.read(*k, len(d)) == (len(d), d) for k, d in dados.items())
print('%d registros do pedal intactos' % len(dados))

# linha vazia continua aberta e nao muda nada
flash2 = bytearray(b'\xff' * f.FS_SIZE)
d = Boot(flash2)
d.u.mem_write(P + 2, b'\x0c')
antes = d.modulo(4)
d.call(COLAR, 4)
assert not d.linha(3) and d.modulo(4) == antes
print('tocar em linha vazia: nada muda e a lista continua aberta')

# nome de todos os efeitos de todas as categorias, sem assert do firmware
g = Boot(flash)
g.call(COPIAR, 0)
total, sem_nome, errados = 0, [], []
for k, v in CAT.items():
    for e in v['effects']:
        reg = bytearray(539)
        reg[3] = int(k)
        struct.pack_into('<I', reg, 4, int(e['id'], 16))
        assert g.write(7, 1, bytes(reg)) == 539
        t = g.desenha()[0]
        total += 1
        resto = t[3 + len(v['category']):].strip()
        if not resto:
            sem_nome.append((v['category'], e['id']))
        elif e['name'] and resto != e['name'][:24]:
            errados.append((v['category'], resto, e['name']))
print('nomes: %d efeitos, %d sem nome, %d diferentes' % (total, len(sem_nome), len(errados)), sem_nome[:6])
fora = [x for x in errados if not x[2].startswith('User IR')]
print('fora IR de usuario:', len(fora), fora)
print('pilha usada ate as chamadas graficas: ~%d bytes' % (0x200F0000 - min(a.sp_min, b.sp_min, g.sp_min)))
print('OK')
