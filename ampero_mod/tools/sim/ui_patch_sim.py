"""Simula no Unicorn o codigo C da tela Patch nova (patch/ui, gancho meu_cb/meu_exec) dentro da imagem montada.
- carrega ITCM, SDRAM e os dados RW descomprimidos (tabela do __scatterload em 0x4C4B0);
- funcoes graficas e de janela do firmware viram registradores de chamada; getters de dados do preset rodam de verdade;
- confere: sem acesso invalido, pilha alinhada, registradores r4-r11 preservados, pilha maxima usada;
- grava os comandos de desenho em JS para patch/ui/pc/render.html (como o mock do PC).
NAO roda a biblioteca grafica real nem o resto do firmware: nao prova que a tela aparece no pedal.
uso: python -I tools/sim/ui_patch_sim.py <image.bin com UI-PATCH> <saida_cmds.js>"""
import struct, sys
from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS, UC_HOOK_CODE, UC_HOOK_MEM_INVALID
from unicorn.arm_const import *

B = 0x80DB3AD0
img = open(sys.argv[1], 'rb').read()
saida = sys.argv[2]

meu_cb = struct.unpack_from('<I', img, 0x64040)[0]
assert struct.unpack_from('<I', img, 0x6448C)[0] == meu_cb and meu_cb != 0x80E4D975, 'imagem sem o gancho'
h1, h2 = struct.unpack_from('<HH', img, 0x64942)
s = h1 >> 10 & 1; j1 = h2 >> 13 & 1; j2 = h2 >> 11 & 1
d = (s << 24) | ((1 - (j1 ^ s)) << 23) | ((1 - (j2 ^ s)) << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
if s: d -= 1 << 25
meu_exec = B + 0x64942 + 4 + d
print('meu_cb %#x  meu_exec %#x' % (meu_cb, meu_exec))


def descomprime(src, tam):
    o, p = bytearray(), src
    while len(o) < tam:
        r3 = img[p]; p += 1
        r4 = r3 & 7
        if r4 == 0: r4 = img[p]; p += 1
        r5 = r3 >> 4
        if r5 == 0: r5 = img[p]; p += 1
        for _ in range(r4 - 1): o.append(img[p]); p += 1
        if r3 & 8:
            dd = img[p]; p += 1; q = len(o) - dd
            for _ in range(r5 + 2): o.append(o[q]); q += 1
        else:
            o.extend(b'\0' * r5)
    return bytes(o[:tam])


uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
uc.mem_map(0, 0x100000); uc.mem_write(0, img[0x1C:0x4C388])
uc.mem_map(0x80D00000, 0x600000); uc.mem_write(B, img[:0x4B6000])
uc.mem_map(0x20000000, 0x300000)
for e in range(0x4C4B0, 0x4C530, 16):
    l, x, tam, f = struct.unpack_from('<4I', img, e)
    if f == 0x80000060:
        uc.mem_write(x, descomprime(l - 0x7FFB3C78, tam))
uc.mem_map(0x80900000, 0x100000)                       # buffer de nome lido da flash (0x809771C4)
SP0, FIM, CTX, MSG, TXT, WIN = 0x200F0000, 0x20080000, 0x20030000, 0x20031000, 0x20032000, 0x4000
uc.mem_write(FIM, b'\x00\xbf' * 4)
P = 0x20006570
uc.mem_write(0x812677F8, struct.pack('<I', CTX))
uc.mem_write(CTX + 0x2A0, struct.pack('<I', WIN))
uc.mem_write(P + 0xA90, struct.pack('<h', 57)); uc.mem_write(P + 0xC, struct.pack('<h', 57))
uc.mem_write(0x20007070, b'Ampero To Stage\0')

FONTES = {0x81259950: 16, 0x81256F8C: 20, 0x810F0028: 21, 0x8119C6EC: 23, 0x811A1B90: 30, 0x810A9198: 35,
          0x810C5438: 46, 0x81058A20: 55, 0x810D6884: 80}
estado = dict(cor=0, pen=1, fonte=0)
cmds, chamadas, ocultos, invalida = [], [], [], []
NOMES = {
    0x80E00186: 'SetColor', 0x80E0017C: 'SetPenSize', 0x80E012C0: 'SetTextMode', 0x80E0150E: 'FillRect',
    0x80E014FA: 'AA_FillRoundedRect', 0x80E012AC: 'AA_DrawRoundedRect', 0x80E014E6: 'DrawLine',
    0x80E0155E: 'FillPolygon', 0x80E00BB8: 'SetFont', 0x80E00B5E: 'GetStringDistX', 0x80E012CA: 'DispStringInRect',
    0x80E0000A: 'GetDialogItem', 0x80E00172: 'IsVisible', 0x80E00014: 'HideWindow', 0x80E0003C: 'InvalidateWindow',
    B + 0x4D066: 'PresetTexto', B + 0x4D070: 'PresetNome', B + 0x4C5D0: 'GetUserData', B + 0x4C8D2: 'GUI_Exec',
    0x80E4D974: 'CB_FABRICA'}
ARGS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
PRES = (UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9,
        UC_ARM_REG_R10, UC_ARM_REG_R11)
min_sp = [SP0]


def rgb(c): return (c & 0xFF) << 16 | (c & 0xFF00) | (c >> 16 & 0xFF)
def cstr(u, a): return bytes(u.mem_read(a, 64)).split(b'\0')[0].decode('latin-1')
def s32(v): return v - (1 << 32) if v & 0x80000000 else v


def gancho(u, end, tam, _):
    sp = u.reg_read(UC_ARM_REG_SP)
    if sp < min_sp[0]: min_sp[0] = sp
    nome = NOMES.get(end)
    if not nome: return
    r = [u.reg_read(x) for x in ARGS]
    pilha = list(struct.unpack('<4I', u.mem_read(sp, 16)))
    assert sp % 8 == 0, 'pilha desalinhada em ' + nome
    a = [s32(v) for v in r]
    ret = 0
    if nome == 'SetColor': estado['cor'] = r[0]
    elif nome == 'SetPenSize': ret = estado['pen']; estado['pen'] = r[0] & 0xFF
    elif nome == 'SetFont':
        ret = estado['fonte']; estado['fonte'] = r[0]
        assert r[0] in FONTES, 'fonte desconhecida %#x' % r[0]
    elif nome == 'FillRect': cmds.append(['r', a[0], a[1], a[2] - a[0] + 1, a[3] - a[1] + 1, 0, rgb(estado['cor'])])
    elif nome == 'AA_FillRoundedRect':
        cmds.append(['r', a[0], a[1], a[2] - a[0] + 1, a[3] - a[1] + 1, s32(pilha[0]), rgb(estado['cor'])])
    elif nome == 'AA_DrawRoundedRect':
        p = estado['pen']; cmds.append(['b', a[0] - p // 2, a[1] - p // 2, a[2] - a[0] + 1 + p, a[3] - a[1] + 1 + p,
                                        s32(pilha[0]), p, rgb(estado['cor'])])
    elif nome == 'DrawLine': cmds.append(['l', a[0], a[1], a[2], a[3], estado['pen'], rgb(estado['cor'])])
    elif nome == 'FillPolygon':
        pts = [struct.unpack('<hh', u.mem_read(r[0] + 4 * i, 4)) for i in range(r[1])]
        assert r[1] == 4
        cmds.append(['d', a[2], a[3], pts[1][0], rgb(estado['cor'])])
    elif nome == 'GetStringDistX': ret = int(len(cstr(u, r[0])) * FONTES[estado['fonte']] * 0.5)
    elif nome == 'DispStringInRect':
        x0, y0, x1, y1 = struct.unpack('<4h', u.mem_read(r[1], 8))
        al = r[2] & 3
        cmds.append(['t', x0, y0, x1 - x0 + 1, y1 - y0 + 1, cstr(u, r[0]), FONTES[estado['fonte']], rgb(estado['cor']),
                     {0: 0, 2: 1, 1: 2}[al]])
    elif nome == 'GetDialogItem':
        assert r[0] == WIN and 0x801 <= r[1] <= 0x829, 'GetDialogItem(%#x,%#x)' % (r[0], r[1])
        ret = r[1]
    elif nome == 'IsVisible': ret = 1 if r[0] not in ocultos else 0
    elif nome == 'HideWindow': ocultos.append(r[0])
    elif nome == 'InvalidateWindow': invalida.append(r[0])
    elif nome == 'PresetTexto':
        assert r[0] == 57; u.mem_write(TXT, b'A12-3\0'); ret = TXT
    elif nome == 'PresetNome':
        assert 55 <= r[0] < 60, 'PresetNome(%d)' % r[0]
        u.mem_write(TXT + 0x40, ('Patch %d\0' % r[0]).encode()); ret = TXT + 0x40
    elif nome == 'GetUserData':
        assert r[2] == 0x9C
        k = r[0] - 0x801
        buf = bytearray(0x9C)
        struct.pack_into('<3f', buf, 0x38, 0.0, 100.0, [20.0, 55.5, 70.0][k])
        buf[0x44:0x44 + 12] = [b'4-AMP Gain\0\0', b'8-DLY Mix\0\0\0', b'Volume\0\0\0\0\0\0'][k]
        buf[0x67:0x67 + 5] = [b'20\0\0\0', b'55.5\0', b'70\0\0\0'][k]
        u.mem_write(r[1], bytes(buf)); ret = 0x9C
    chamadas.append(nome)
    for x in ARGS + (UC_ARM_REG_R12,):
        u.reg_write(x, 0xDEADBEEF)
    u.reg_write(UC_ARM_REG_R0, ret)
    u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))


def invalido(u, acesso, end, tam, val, _):
    print('ACESSO INVALIDO em %#x (pc %#x, lr %#x)' % (end, u.reg_read(UC_ARM_REG_PC), u.reg_read(UC_ARM_REG_LR)))
    return False


uc.hook_add(UC_HOOK_CODE, gancho)
uc.hook_add(UC_HOOK_MEM_INVALID, invalido)


def chama(func, *args):
    for i, v in enumerate(args): uc.reg_write(ARGS[i], v)
    for i, x in enumerate(PRES): uc.reg_write(x, 0x11110000 + i)
    uc.reg_write(UC_ARM_REG_SP, SP0); uc.reg_write(UC_ARM_REG_LR, FIM | 1)
    uc.emu_start(func | 1, FIM, count=5_000_000)
    for i, x in enumerate(PRES):
        assert uc.reg_read(x) == 0x11110000 + i, 'registrador r%d nao preservado' % (4 + i)
    assert uc.reg_read(UC_ARM_REG_SP) == SP0, 'pilha nao voltou'
    return uc.reg_read(UC_ARM_REG_R0)


def msg(i):
    uc.mem_write(MSG, struct.pack('<4I', i, WIN, 0, 0)); return MSG


ok = True
try:
    chamadas.clear(); r = chama(meu_exec)
    print('1. meu_exec (modo Patch): GUI_Exec chamado=%s, escondidos=%d, invalidou=%s'
          % ('GUI_Exec' in chamadas, len(ocultos), invalida))
    assert 'GUI_Exec' in chamadas and invalida == [WIN] and 'CB_FABRICA' not in chamadas
    n0 = len(ocultos); chamadas.clear(); invalida.clear(); chama(meu_exec)
    print('2. meu_exec de novo sem mudanca: invalidou=%s, escondeu de novo=%d' % (invalida, len(ocultos) - n0))
    assert not invalida and len(ocultos) == n0
    chamadas.clear(); cmds.clear(); chama(meu_cb, msg(15))
    print('3. pintura: %d comandos de desenho, fabrica chamada=%s' % (len(cmds), 'CB_FABRICA' in chamadas))
    assert cmds and 'CB_FABRICA' not in chamadas
    desenho = list(cmds)
    chamadas.clear(); ocultos.clear(); chama(meu_cb, msg(29))
    print('4. init (29): fabrica chamada=%s, escondidos=%d' % ('CB_FABRICA' in chamadas, len(ocultos)))
    assert chamadas[0] == 'CB_FABRICA' and len(ocultos) == 33
    uc.mem_write(CTX + 0x2C0, b'\x01')
    chamadas.clear(); cmds.clear(); ocultos.clear(); chama(meu_cb, msg(15))
    print('5. modo Stomp, pintura: so fabrica=%s, desenho nosso=%d' % (chamadas == ['CB_FABRICA'], len(cmds)))
    assert chamadas == ['CB_FABRICA'] and not cmds
    chamadas.clear(); chama(meu_exec)
    print('6. modo Stomp, meu_exec: escondeu=%d, GUI_Exec=%s' % (len(ocultos), 'GUI_Exec' in chamadas))
    assert not ocultos and 'GUI_Exec' in chamadas
    chamadas.clear(); chama(meu_cb, msg(576))
    print('7. toque (576): repassado a fabrica=%s' % (chamadas == ['CB_FABRICA']))
    assert chamadas == ['CB_FABRICA']
except (AssertionError, UcError) as e:
    ok = False
    print('FALHOU:', e, 'pc=%#x' % uc.reg_read(UC_ARM_REG_PC))
print('pilha maxima usada: %d bytes' % (SP0 - min_sp[0]))
if ok:
    import json
    open(saida, 'w', encoding='utf-8').write('CMDS.push(' + json.dumps(desenho) + ');\n')
    print('desenho gravado em', saida)
print('PASSOU' if ok else 'NAO PASSOU')
sys.exit(0 if ok else 1)
