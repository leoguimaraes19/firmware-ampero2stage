"""Suporte a VFX conforme a spec (tonefx-hub/vfx-guitar-plugin-spec): os efeitos instalados aparecem no proprio bloco (MOD, DLY, RVB...),
num grupo "VFX", o preset guarda o identificador, e o pedal responde aos comandos 0x1000, 0x1001 e 0x1003 por USB e por Bluetooth.
Os slots de Sound Clone ficam so como armazenamento. NAO TESTADO NO PEDAL.
Aplica sobre a imagem descompactada de UI-QUAD-v29-SLOT-v2-BOTOES (precisa do carregador do DSP, patch_slot.py). Troca:
  MCU  27 tabelas por categoria, o teste de categoria, os ponteiros de leitura de SysEx (USB e Bluetooth) e 8 pontos do envio do preset (patch/vfx/vfx.c);
  DSP  um desvio por nucleo na fabrica de modulos: indice 0x1000 + slot de qualquer categoria vai ao carregador de containers;
       e o carregador passa a aceitar os dois nomes do alvo.
uso: python -I patch/patch_vfx_spec.py <image.bin base> <image.bin saida> <image.bin original V1.7.0> <pasta de trabalho>      (usa zig: $ZIG ou o do PATH)"""
import hashlib, os, shutil, struct, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
B, S3 = 0x80DB3AD0, 0x5117c0
BASE_SHA = '5078ec32'                                       # comeco do sha256 da imagem UI-QUAD-v29-SLOT-v2-BOTOES
TAB, NT = 0x80E91E24, 29                                    # 29 tabelas de 18 funcoes
CATS = (0, 1, 2, 3, 8, 9, 10, 11)
INI, FIM = 0x364000, 0x36D000                               # meio vazio do QR B; a v31 (sem carregador) usa ate 0x363F2B
VELHO = (0x360800, 0x362000)                                # patch_slot_botoes.py, substituido por vfx.c
# por canal: literal com a funcao que entrega um SysEx, funcao de fabrica, literal e funcao do envio (registradas juntas), funcao nova
CANAIS = [(0x2429C, 0x34A6B, 0x24298, 0x34AC1, 'vfx_usb_le'),       # USB, registrado por 0x34C68
          (0x24288, 0x6B8D, 0x24284, 0x6BD3, 'vfx_bt_le')]          # Bluetooth (esp32\\bluetooth.c), por 0x25C98
CATEG = 0x80E20512                                          # mov r0, r4; bl b16_categoria; ...
VEN, VEN_FIM = 0x275A8, 0x275EC                             # textos de tres avisos de depuracao (a funcao que os recebe so retorna)
run = lambda a: a + 0x1C                                    # ITCM -> posicao na imagem
# ITCM: (endereco, bytes de fabrica, funcao nova)
CHAMADAS = [(0x59D6, None, 'vfx_indice'), (0x274CA, None, 'vfx_slot'), (0x274AA, None, 'vfx_slot_da_posicao'), (0x274DE, None, 'vfx_le_slot'),
            (0x27430, bytes.fromhex('00f07f40'), 'vfx_tipo')]      # and r0, r0, #0xff000000
ALVOS = {0x59D6: 0x420C, 0x274CA: 0x420C, 0x274AA: 0x1A0C4, 0x274DE: 0x27A50}
AVISOS = (0x274A0, 0x274FE, 0x2755A)                        # adr r0, texto; bl 0x4298
# DSP, por nucleo: ponto (R2 = FEXT R1 BY 0:16 (SE)), lugar do desvio (zeros depois do carregador) e codigo.
# R2 = FEXT R1 BY 0:16 (SE); R0 = FEXT R1 BY 12:20; R0 = R0 - 1; IF NE JUMP ponto + 3; JUMP caso 16 da fabrica
DSP = [(0x8F0263, 0x80BFC700, '3e02122021003e021028010c00c620068f0066023e068f005204'),
       (0xA80868, 0x80BFC720, '3e02122021003e021028010c00c62006a8006b083e06a8005a0a')]
FEXT = bytes.fromhex('3e0212202100')
# O carregador compara os 16 bytes do nome do alvo com "ampero2-stage" em quatro palavras. Os saltos das tres ultimas viram NOP: fica o "ampe"
# do comeco (e ABI, CRC e limites), para aceitar tambem "ampero-sharc". O nome inteiro e conferido no MCU. (constante comparada, salto)
NOME = [(0x80BFBD18 + 0x386, bytes.fromhex('000f322d726f20c320070000c101')), (0x80BFBD18 + 0x398, bytes.fromhex('000f6167737420c320070000b801')),
        (0x80BFBD18 + 0x3AA, bytes.fromhex('800f650020c320070000b001'))]
LDR = ((0x2928, 0x5e5c78), (0x5e5c78, 0xb14cdc))

def bl(de, para):
    d = para - (de + 4); assert -(1 << 24) <= d < (1 << 24) and not d & 1
    s, i1, i2 = d >> 24 & 1, d >> 23 & 1, d >> 22 & 1
    return struct.pack('<HH', 0xF000 | s << 10 | (d >> 12 & 0x3FF), 0xD000 | ((~i1 ^ s) & 1) << 13 | ((~i2 ^ s) & 1) << 11 | (d >> 1 & 0x7FF))
def salto(a):                                               # movw ip; movt ip; bx ip
    m = lambda op, v: struct.pack('<HH', op | (v >> 11 & 1) << 10 | v >> 12, (v >> 8 & 7) << 12 | 0xC00 | v & 255)
    return m(0xF240, a & 0xffff) + m(0xF2C0, a >> 16) + b'\x60\x47'
def no_dsp(img, addr, n):
    """posicao na imagem de n bytes que o boot carrega em addr, em qualquer dos dois fluxos"""
    for o, fim in LDR:
        o += S3; fim += S3
        while o < fim:
            c, t, k, _ = struct.unpack_from('<4I', img, o); z = 0 if c & 0x100 else k
            if z and not c & 0x1000 and t <= addr and addr + n <= t + k: return o + 16 + addr - t
            o += 16 + z
    raise SystemExit('endereco %x nao esta na imagem do DSP' % addr)

def contagens(img):
    """pergunta as funcoes de fabrica, no Unicorn: grupos, total e primeiro ID de cada categoria"""
    from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB, UC_MODE_MCLASS
    from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP, UC_ARM_REG_LR
    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS); u.mem_map(0x80D00000, 0x600000); u.mem_write(B, img[:0x4b6000]); u.mem_map(0x20000000, 0x10000)
    def f(t, c, *a):
        for r, v in zip((UC_ARM_REG_R0, UC_ARM_REG_R1), a): u.reg_write(r, v)
        u.reg_write(UC_ARM_REG_SP, 0x2000F000); u.reg_write(UC_ARM_REG_LR, 0x20000001)
        u.emu_start(struct.unpack_from('<I', img, TAB + 72 * t + 4 * c - B)[0], 0x20000000, count=100000); return u.reg_read(UC_ARM_REG_R0)
    return {c: (f(4, c), f(7, c), f(10, c, 0, 0)) for c in CATS}

def main():
    base, saida, origf, pasta = sys.argv[1:5]; os.makedirs(pasta, exist_ok=True)
    img = bytearray(open(base, 'rb').read()); antes = bytes(img); orig = open(origf, 'rb').read(); pode = []
    if not hashlib.sha256(antes).hexdigest().startswith(BASE_SHA): raise SystemExit('a base nao e a UI-QUAD-v29-SLOT-v2-BOTOES')
    def troca(o, velho, novo):
        assert velho is None or antes[o:o + len(velho)] == velho, 'bytes inesperados em %#x' % o
        img[o:o + len(novo)] = novo; pode.append((o, o + len(novo)))
    assert not any(img[INI:FIM]), 'o meio do QR B nao esta livre'
    w = lambda d, a: struct.unpack_from('<I', d, a - B)[0]
    fab = [[w(orig if c == 16 else antes, TAB + 72 * t + 4 * c) for c in range(18)] for t in range(NT)]
    assert all(w(antes, TAB + 72 * t + 4 * c) == w(orig, TAB + 72 * t + 4 * c) for t in range(NT) for c in range(18) if c != 16), 'tabela de categoria alterada'
    for a, n in ((0x105A0, 16), (0x3ACE4, 16), (0x3AB3C, 16), (0x34824, 42), (0x273FC, 16), (0x734, 16), (0x792, 16), (0x10328, 16), (0x10388, 4), (0x6B8C, 16), (0x6BD2, 8), (0x34A6A, 86), (0x34AC0, 50), (0x2422C, 60), (0x27A50, 16)):
        assert antes[run(a):run(a) + n] == orig[run(a):run(a) + n], 'rotina de fabrica alterada %#x' % a
    q = contagens(antes)
    arr = lambda nome, f, tipo: 'static const %s %s[18] = { %s };\n' % (tipo, nome, ', '.join(str(f(c)) for c in range(18)))
    open(os.path.join(pasta, 'fabrica.h'), 'w').write(
        'static const u32 FAB[29][18] = {\n%s};\n' % ''.join('{ %s },\n' % ', '.join('0x%Xu' % v for v in l) for l in fab)
        + arr('NGRUPOS', lambda c: q[c][0] if c in q else 0, 'short') + arr('NTOTAL', lambda c: q[c][1] if c in q else 0, 'short')
        + arr('FAB_ID0', lambda c: '0x%Xu' % q[c][2] if c in q else '0u', 'u32'))
    elf, ld = os.path.join(pasta, 'vfx.elf'), os.path.join(pasta, 'vfx.ld')
    open(ld, 'w').write('SECTIONS { . = %#x; .tudo : { KEEP(*(.manter .manter.*)) *(.text*) *(.rodata*) *(.data*) . = ALIGN(8); } .bss : { *(.bss .bss.*) *(COMMON) } . = %#x; .bss2 (NOLOAD) : { *(.bss2) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }' % (B + INI, B + VELHO[0]))
    zig = os.environ.get('ZIG') or shutil.which('zig') or 'zig'
    subprocess.run([*zig.split(), 'cc', '-target', 'thumb-freestanding-eabihf', '-mcpu=cortex_m7+fp_armv8d16sp-fp64', '-Os', '-g', '-ffreestanding', '-fno-builtin', '-fno-common', '-fno-jump-tables',
                    '-fno-strict-aliasing', '-fno-sanitize=all', '-fno-stack-protector', '-Wall', '-Werror', '-nostdlib', '-I', pasta, '-Wl,-T,' + ld, '-Wl,-e,vfx_usb_le', '-o', elf, os.path.join(AQUI, 'vfx', 'vfx.c')], check=True)
    d = open(elf, 'rb').read(); so, = struct.unpack_from('<I', d, 32); sz, n, _ = struct.unpack_from('<3H', d, 46)
    sh = [struct.unpack_from('<10I', d, so + i * sz) for i in range(n)]; fim = 0; sim = {}
    for s in sh:
        if s[2] & 2 and s[5]:
            if s[1] == 8 and s[3] == B + VELHO[0]: assert s[5] <= VELHO[1] - VELHO[0]; continue
            assert s[3] >= B + INI and s[3] + s[5] <= B + FIM, 'nao coube: ate %#x' % (s[3] + s[5] - B)
            fim = max(fim, s[3] + s[5] - B)
            if s[1] == 1: img[s[3] - B:s[3] - B + s[5]] = d[s[4]:s[4] + s[5]]; cod = s[5]
        if s[1] == 2:
            tx = d[sh[s[6]][4]:]
            for o in range(s[4], s[4] + s[5], 16): a, v = struct.unpack_from('<II', d, o); sim[tx[a:tx.index(b'\0', a)].decode()] = v
    pode.append((INI, FIM)); print('MCU: %d bytes de codigo e dados, ate %#x com a memoria (livre ate %#x)' % (cod, fim, FIM))
    img[VELHO[0]:VELHO[1]] = bytes(VELHO[1] - VELHO[0]); pode.append(VELHO)
    for c in CATS + (16,):                                  # tabelas
        for t in range(NT):
            f = struct.unpack_from('<I', img, sim['NOVA_%d' % c] - B + 4 * t)[0]
            if f: troca(TAB + 72 * t + 4 * c - B, None, struct.pack('<I', f))
    troca(CATEG + 2 - B, None, bl(CATEG + 2, sim['vfx_tem_chave'] & ~1))
    for lit, fab_le, lit_envia, envia, nome in CANAIS:
        assert struct.unpack_from('<I', antes, lit_envia)[0] == envia, 'par leitura/envio inesperado: ' + nome
        troca(lit, struct.pack('<I', fab_le), struct.pack('<I', sim[nome] | 1))
    assert orig[run(0x80):run(0x80)] == b'' and antes[run(VEN):run(VEN) + 12] == b'Send IR file'
    img[run(VEN):run(VEN_FIM)] = bytes(VEN_FIM - VEN); pode.append((run(VEN), run(VEN_FIM))); v = VEN
    for a in AVISOS: troca(run(a) + 2, bl(a + 2, 0x4298), b'\xaf\xf3\x00\x80')          # nop.w
    for a, velho, nome in CHAMADAS:
        img[run(v):run(v) + 10] = salto(sim[nome] | 1)
        troca(run(a), velho or bl(a, ALVOS[a]), bl(a, v)); v += 12
    assert v <= VEN_FIM
    troca(run(0x274B6), bytes.fromhex('81f88002'), b'\xaf\xf3\x00\x80')     # strb r0, [r1, #0x280]: a lista de dois slots em uso
    troca(run(0x34824), None, salto(sim['vfx_em_uso'] | 1))
    for ponto, onde, cod in DSP:
        cod = bytes.fromhex(cod); p = no_dsp(img, onde, len(cod)); troca(p, bytes(len(cod)), cod)
        sw = 0x800000 + (onde - 0x80A00000) // 2
        troca(no_dsp(img, 0x80A00000 + (ponto - 0x800000) * 2, 6), FEXT, struct.pack('<3H', 0x063E, sw >> 16, sw & 0xffff))
    for a, velho in NOME: troca(no_dsp(img, a, len(velho)), velho, velho[:-6] + b'\x01\x00' * 3)
    assert len(img) == len(antes) and all(any(a <= i < b for a, b in pode) for i in range(len(img)) if img[i] != antes[i]), 'mudou fora do previsto'
    open(saida, 'wb').write(img); print('sha256', hashlib.sha256(img).hexdigest())
    import json; json.dump({k: v for k, v in sim.items() if k.startswith('vfx_')}, open(os.path.join(pasta, 'simbolos.json'), 'w'))

if __name__ == '__main__': main()
