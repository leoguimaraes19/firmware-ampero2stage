"""Etapa 1 dos favoritos, ponta a ponta no Unicorn: Copy -> desliga -> liga -> Paste, pelos atalhos que a tela usa,
com o Copy/Paste e o sistema de arquivos originais. As funcoes que redesenham a tela e avisam o DSP sao puladas.
uso (na raiz): python -I tools/sim/fav1_e2e.py <image_com_patch.bin> <image_sem_patch.bin>"""
import os, random, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fs_sim as f
from unicorn import UC_HOOK_CODE

novo = open(sys.argv[1], 'rb').read()[:0x4B6000]
velho = open(sys.argv[2], 'rb').read()[:0x4B6000]
ATALHO_PASTE, ATALHO_COPY = f.B + 0x4CAD0, f.B + 0x4CB2A
ESTADO = f.B + 0x4C6E8                               # atalho que a tela usa para decidir se mostra Paste
SET = f.run(0x2E9AC)
CLIP, P = 0x20010C20, 0x20006570                     # area de copia e preset atual na RAM
# chamadas do Copy/Paste para fora dos dados (log, tela, DSP)
PULAR = [f.run(x) for x in (0x42B4, 0x4228, 0x450C, 0x27418, 0x18974, 0x5F2C, 0x2EBBC, 0x8EA4, 0x1462C)]   # 0x1462C: criar a tela, coberto por tela_sim
rng = random.Random(7)


class Boot(f.Pedal):
    def __init__(self, flash, imagem):
        super().__init__(flash, imagem=imagem)
        for a in PULAR:
            self.u.hook_add(UC_HOOK_CODE, lambda *_: self.ret(), begin=a, end=a)

    def modulo(self, s):
        r = lambda a, n: bytes(self.u.mem_read(a, n))
        return (r(P + 2957 + s, 1), r(P + 2972 + 4 * s, 4), r(P + 3028 + 100 * s, 100))

    def poe_modulo(self, s):
        self.u.mem_write(P + 2957 + s, bytes([rng.randrange(1, 12)]))
        self.u.mem_write(P + 2972 + 4 * s, struct.pack('<I', rng.randrange(1, 1 << 28)))
        for cena in range(5):
            self.u.mem_write(P + 3028 + 1400 * cena + 100 * s, struct.pack('<25f', *[rng.uniform(0, 100) for _ in range(25)]))


def cenario(imagem, titulo):
    flash = bytearray(b'\xff' * f.FS_SIZE)
    base = f.Pedal(flash)                            # o pedal ja em uso com o firmware sem patch
    dados = {}
    for t, (size, cnt) in f.STOCK.items():
        for i in range(cnt):
            dados[(t, i)] = rng.randbytes(size)
            assert base.write(t, i, dados[(t, i)]) == size

    # colar sem nunca ter copiado: igual ao original (area de copia vazia)
    a = Boot(flash, imagem)
    sem = a.call(ESTADO) == 0
    a.u.mem_write(P + 2, b'\x0c')
    a.call(ATALHO_PASTE, 7)
    vazio = bytes(a.u.mem_read(CLIP, 539)) == bytes(539)

    a = Boot(flash, imagem)
    a.u.mem_write(P + 2, b'\x0c')
    a.poe_modulo(3)
    origem = a.modulo(3)
    a.call(ATALHO_COPY, 3)
    ligado = a.call(ESTADO) == 1
    copiado = bytes(a.u.mem_read(CLIP, 539))

    b = Boot(flash, imagem)                          # desligou e ligou
    b.u.mem_write(P + 2, b'\x0c')
    b.u.mem_write(CLIP + 539, b'\x5a\x5a\x5a\x5a')   # vizinho da area de copia nao pode mudar
    b.poe_modulo(7)
    mostra = b.call(ESTADO) == 1                     # a tela so oferece Paste se isto for 1
    b.call(SET, 0)                                   # a tela as vezes esconde e depois devolve
    esconde = b.call(ESTADO) == 0
    b.call(SET, 1)
    b.call(ATALHO_PASTE, 7)
    colou = b.modulo(7) == origem
    area = bytes(b.u.mem_read(CLIP, 539)) == copiado
    vizinho = bytes(b.u.mem_read(CLIP + 539, 4)) == b'\x5a' * 4

    b.poe_modulo(5)                                  # copiar de novo substitui
    segundo = b.modulo(5)
    b.call(ATALHO_COPY, 5)
    c = Boot(flash, imagem)
    c.u.mem_write(P + 2, b'\x0c')
    c.call(ATALHO_PASTE, 0)
    subst = c.modulo(0) == segundo
    intactos = all(c.read(*k, len(d)) == (len(d), d) for k, d in dados.items())
    marca = sem and ligado and mostra and esconde
    print('%s Paste oferecido após religar=%s (antes de copiar=%s, após copiar=%s, escondido respeitado=%s)' % (titulo, mostra, not sem, ligado, esconde))
    print('%-22s sem copia prévia inofensivo=%s | colou após religar=%s | área=%s | vizinho intacto=%s | 2ª cópia=%s | %d registros intactos=%s'
          % (titulo, vazio, colou, area, vizinho, subst, len(dados), intactos))
    return all((marca, vazio, colou, area, vizinho, subst, intactos)), (colou or mostra)


ok, _ = cenario(novo, 'COM patch:')
_, colou_velho = cenario(velho, 'SEM patch (controle):')
print('RESULTADO:', 'tudo conferiu' if ok and not colou_velho else 'FALHOU')
