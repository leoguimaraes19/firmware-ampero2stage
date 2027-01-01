"""Etapa 1 dos favoritos (v2): o Copy de modulo passa a ser gravado na flash e o Paste le de la.
A v1 nao restaurava o indicador "ha algo copiado", e a tela nao mostrava Paste depois de religar.
Aplica sobre a imagem da VFX-REVERB-v2 (v6 + reverb). So muda a secao do MCU:
- 8o tipo de registro no sistema de arquivos (544 B x 100; a etapa 1 usa so o registro 0);
- os atalhos da tela para Copy, Paste e leitura do indicador passam por tres funcoes novas, no fim do trecho que a v6 ja usa.
uso: python -I patch_fav1.py <image_rvb2.bin> <image_saida.bin> <pasta_de_trabalho>
NAO TESTADO NO APARELHO.
"""
import hashlib, os, struct, subprocess, sys

B = 0x80DB3AD0
BIN = r'C:\analog\cces\3.1.0\ARM\arm-none-eabi\bin\arm-none-eabi-'
CAVE, FIM = 0x80E5A324, 0x80E5A486          # sobra da funcao sem referencias usada pela v6
CFG = 0x80E5D304
ATALHO_PASTE, ATALHO_COPY, ATALHO_ESTADO = 0x4CAD0, 0x4CB2A, 0x4C6E8
ESTADO, MARCA = 0x19B38 - 0x1C, 0x20010988 + 646   # GetPresetCopyState e o byte que ele le
COPY, PASTE, READ, WRITE = 0xAAB8 - 0x1C, 0x262D8 - 0x1C, 0x105BC - 0x1C, 0x10930 - 0x1C
CLIP, TAM = 0x20010C20, 539                 # o Copy preenche os bytes 0..538

ASM = f"""
.syntax unified
.thumb
.macro chama alvo
  movw ip, #((\\alvo + 1) & 0xffff)
  movt ip, #((\\alvo + 1) >> 16)
  blx ip
.endm
.macro args
  movs r0, #7
  movs r1, #0
  movw r2, #{CLIP & 0xFFFF}
  movt r2, #{CLIP >> 16}
  movw r3, #{TAM}
.endm
fav_copy:
  push {{r4, lr}}
  chama {COPY}
  mov r4, r0
  args
  chama {WRITE}
  mov r0, r4
  pop {{r4, pc}}
.balign 4
fav_paste:
  push {{r4, lr}}
  mov r4, r0
  args
  chama {READ}
  mov r0, r4
  chama {PASTE}
  pop {{r4, pc}}
.balign 4
fav_estado:                    @ devolve o indicador; na 1a consulta apos ligar, restaura a copia da flash
  movw r1, #{MARCA & 0xFFFF}
  movt r1, #{MARCA >> 16}
  ldrsb.w r0, [r1]
  cmp r0, #0
  bne 9f
  movw r1, #{CLIP & 0xFFFF}     @ area de copia ainda zerada = nada copiado nem restaurado neste boot
  movt r1, #{CLIP >> 16}
  movs r2, #16
1:
  ldr r3, [r1], #4
  orrs r0, r3
  subs r2, #1
  bne 1b
  cmp r0, #0
  bne 8f
  push {{r4, lr}}
  args
  chama {READ}
  movw r1, #{TAM}
  cmp r0, r1
  ite eq
  moveq r0, #1
  movne r0, #0
  bne 2f
  movw r1, #{MARCA & 0xFFFF}
  movt r1, #{MARCA >> 16}
  strb r0, [r1]
2:
  pop {{r4, pc}}
8:
  movs r0, #0
9:
  bx lr
"""


def atalho(alvo):
    """movw ip, #lo; movt ip, #hi; bx ip"""
    def mov(op, v):
        return struct.pack('<HH', op | ((v >> 11 & 1) << 10) | (v >> 12), ((v >> 8 & 7) << 12) | 0x0C00 | (v & 0xFF))
    return mov(0xF240, (alvo + 1) & 0xFFFF) + mov(0xF2C0, (alvo + 1) >> 16) + b'\x60\x47'


def montar(pasta):
    s, o, raw = (os.path.join(pasta, 'fav1.' + e) for e in ('s', 'o', 'bin'))
    open(s, 'w').write(ASM)
    subprocess.run([BIN + 'as.exe', '-mcpu=cortex-m7', '-mthumb', '-o', o, s], check=True)
    subprocess.run([BIN + 'objcopy.exe', '-O', 'binary', '-j', '.text', o, raw], check=True)
    nm = subprocess.run([BIN + 'nm.exe', o], capture_output=True, text=True, check=True).stdout
    rot = {l.split()[2]: int(l.split()[0], 16) for l in nm.splitlines()}
    return open(raw, 'rb').read(), rot


def main():
    img = bytearray(open(sys.argv[1], 'rb').read())
    os.makedirs(sys.argv[3], exist_ok=True)
    orig = open(os.path.join(os.path.dirname(__file__), '..', 'extraido_v170', 'image.bin'), 'rb').read()
    cod, rot = montar(sys.argv[3])
    ini, fim = CAVE - B, FIM - B
    assert len(cod) <= fim - ini, 'codigo nao cabe'
    assert img[ini:fim] == orig[ini:fim], 'o trecho livre ja foi alterado'
    for off, alvo in ((ATALHO_PASTE, PASTE), (ATALHO_COPY, COPY), (ATALHO_ESTADO, ESTADO)):
        assert img[off:off + 10] == atalho(alvo), 'atalho em %#x nao confere' % off
    c = CFG - B
    assert img[c + 8] == 7 and img[c + 24:c + 26] == b'\0\0' and img[c + 40:c + 42] == b'\0\0', 'tabela nao confere'

    img[ini:ini + len(cod)] = cod
    img[ATALHO_COPY:ATALHO_COPY + 10] = atalho(CAVE + rot['fav_copy'])
    img[ATALHO_PASTE:ATALHO_PASTE + 10] = atalho(CAVE + rot['fav_paste'])
    img[ATALHO_ESTADO:ATALHO_ESTADO + 10] = atalho(CAVE + rot['fav_estado'])
    img[c + 8] = 8
    struct.pack_into('<H', img, c + 24, 544)
    struct.pack_into('<H', img, c + 40, 100)
    open(sys.argv[2], 'wb').write(img)
    base = open(sys.argv[1], 'rb').read()
    dif = [i for i in range(len(img)) if img[i] != base[i]]
    assert max(dif) < 0x4B6000, 'mudou fora da secao do MCU'
    print('codigo novo: %d bytes; %d bytes alterados; sha256 %s' % (len(cod), len(dif), hashlib.sha256(img).hexdigest()))


main()
