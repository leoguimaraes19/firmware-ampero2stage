"""Executa o codigo da tela de teste (FAV-TELA) no Unicorn, com as funcoes graficas substituidas por registradores
de chamada. Confere argumentos, pilha, registradores preservados, desenho e fechamento pelo toque.
NAO roda a biblioteca grafica: nao prova que a tela aparece.
uso: python -I tools/sim/tela_sim.py <image_tela.bin>"""
import struct, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE
from unicorn.arm_const import *

B = 0x80DB3AD0
img = open(sys.argv[1], 'rb').read()


def imm(o):
    a, c = struct.unpack_from('<HH', img, o)
    return ((a & 0xF) << 12) | ((a >> 10 & 1) << 11) | ((c >> 12 & 7) << 8) | (c & 0xFF)


def alvo(o):
    return ((imm(o + 4) << 16) | imm(o)) - 1


NOMES = dict(CreateDialogBox=0x4C7CE, EndDialog=0x4C800, DefaultProc=0x4DB06, SetBkColor=0x4DB10,
             SetColor=0x4C6B6, SetFont=0x4D0E8, DispStringAt=0x4DACA, GetFont=0x4C670)
stubs = {alvo(o): n for n, o in NOMES.items()}
copia = alvo(0x4CB2A)
fav_copy = 0x80E5A324
stubs[fav_copy] = 'fav_copy'

uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
uc.mem_map(0, 0x100000)
uc.mem_write(0, img[0x1C:0x4C388])
uc.mem_map(0x80D00000, 0x600000)
uc.mem_write(B, img[:0x4B6000])
uc.mem_map(0x20000000, 0x100000)
SP, FIM, MSG, PID = 0x200F0000, 0x20080000, 0x20010000, 0x20010100
uc.mem_write(FIM, b'\x00\xbf' * 4)
chamadas = []
ARGS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
PRESERVA = (UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9)


def gancho(u, end, tam, _):
    nome = stubs.get(end)
    if not nome:
        return
    r = [u.reg_read(x) for x in ARGS]
    sp = u.reg_read(UC_ARM_REG_SP)
    assert sp % 8 == 0, 'pilha desalinhada em ' + nome
    if nome == 'CreateDialogBox':
        r += list(struct.unpack('<II', u.mem_read(sp, 8)))
    if nome == 'DispStringAt':
        r[0] = bytes(u.mem_read(r[0], 32)).split(b'\0')[0].decode()
    chamadas.append((nome, r))
    for x in ARGS + (UC_ARM_REG_R12,):          # a funcao real pode destruir estes
        u.reg_write(x, 0xDEADBEEF)
    u.reg_write(UC_ARM_REG_R0, {'fav_copy': 539, 'GetFont': 0x811A1B90}.get(nome, 0))
    u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))


uc.hook_add(UC_HOOK_CODE, gancho)


def chama(end, r0=0):
    del chamadas[:]
    for i, x in enumerate(PRESERVA):
        uc.reg_write(x, 0x1000 + i)
    uc.reg_write(UC_ARM_REG_SP, SP)
    uc.reg_write(UC_ARM_REG_R0, r0)
    uc.reg_write(UC_ARM_REG_LR, FIM | 1)
    uc.emu_start(end | 1, FIM, count=20000)
    assert uc.reg_read(UC_ARM_REG_PC) == FIM, 'nao retornou'
    assert uc.reg_read(UC_ARM_REG_SP) == SP, 'pilha nao voltou'
    assert [uc.reg_read(x) for x in PRESERVA] == [0x1000 + i for i in range(6)], 'registrador nao preservado'
    return uc.reg_read(UC_ARM_REG_R0), list(chamadas)


def msg(trata, ident, dado=0):
    uc.mem_write(MSG, struct.pack('<IIII', ident, 0x55, 0, dado))
    return chama(trata, MSG)[1]


ret, c = chama(copia)
assert [n for n, _ in c] == ['fav_copy', 'CreateDialogBox'] and ret == 539, c
tabela, n, trata, pai, x, y = c[1][1]
assert (n, pai, x, y) == (1, 0, 0, 0)
pf, _, ident, x0, y0, w, h = struct.unpack_from('<IIhhhhh', img, tabela - B)
assert (ident, x0, y0, w, h) == (0x800, 0, 0, 800, 480) and pf == 0x376DF, 'tabela'
assert trata & 1 and B < trata < B + 0x4B6000
trata -= 1
print('abre: Copy executado, janela 800x480 criada, tratador em %#x' % trata)
c = msg(trata, 29)
assert c[0][0] == 'SetBkColor' and c[0][1][:2] == [0x55, 0x401000]
c = msg(trata, 15)
textos = [(r[0], r[1], r[2]) for n, r in c if n == 'DispStringAt']
assert [n for n, _ in c][:3] == ['SetColor', 'GetFont', 'SetFont'] and c[0][1][0] == 0xFFFFFF
assert c[1][1][0] == 1 and c[2][1][0] == 0x811A1B90


def letras(fonte):
    p, s = struct.unpack_from('<I', img, fonte - B + 28)[0], set()
    while B < p < B + len(img):
        ini, fim, _, p = struct.unpack_from('<HHII', img, p - B)
        s.update(range(ini, fim + 1))
    return s


faltam = {ch for n, r in c if n == 'DispStringAt' for ch in r[0] if ord(ch) not in letras(c[2][1][0])}
assert not faltam, 'a fonte nao tem %r' % faltam
assert b'\xb0\xf5\x10\x7f' in img[0x6D18:0x6DF0], 'o botao do fabricante deveria testar a mensagem 576'
print('desenho:', textos)
assert len(textos) == 6 and all(0 <= x < 800 and 0 <= y < 480 for _, x, y in textos)
for pressionado, fecha in ((1, False), (0, True)):
    uc.mem_write(PID, struct.pack('<iiBB', 400, 240, pressionado, 0))
    c = msg(trata, 576, PID)
    assert (c[0][:1] == ('EndDialog',) and c[0][1][:2] == [0x55, 0]) if fecha else c == [], c
assert msg(trata, 576, 0) == []
print('toque: apertar nao faz nada; soltar fecha; sair arrastando nao faz nada')
for ident in (1, 11, 12, 14, 17, 38, 100):
    c = msg(trata, ident)
    assert [n for n, _ in c] == ['DefaultProc'] and c[0][1][0] == MSG, (ident, c)
print('demais mensagens vao para o tratamento padrao com a mensagem intacta')
print('OK')
