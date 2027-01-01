"""Etapa B dos favoritos (TESTE): depois do Copy abre uma tela com 5 linhas; um toque em qualquer lugar fecha.
Nao salva nem carrega nada de novo. Aplica sobre a imagem da FAV-COPY-v2. So muda a secao do MCU.
uso: python -I patch_fav2.py <image_fav_v2.bin> <image_saida.bin> <pasta_de_trabalho>
v1 no pedal (20/12): abriu, mas com fonte de icones e sem fechar pelo toque. v2 corrige os dois.
v2 NAO TESTADA NO APARELHO.
"""
import hashlib, os, re, struct, subprocess, sys

B = 0x80DB3AD0
BIN = r'C:\analog\cces\3.1.0\ARM\arm-none-eabi\bin\arm-none-eabi-'
FIM = 0x80E5A486                  # fim do trecho sem referencias usado pela v6 e pela etapa 1
ATALHO_COPY = 0x4CB2A
TABELA = 0x80FB2300               # registro 0 da tela id 6 do fabricante: WINDOW 800x480
WM_TOQUE = 576                    # neste firmware o toque chega como 0x240, nao como 12 (os botoes tratam 576)
# atalhos (no proprio MCU) para as funcoes da GUI
GUI = dict(CreateDialogBox=0x4C7CE, EndDialog=0x4C800, DefaultProc=0x4DB06, SetBkColor=0x4DB10,
           SetColor=0x4C6B6, SetFont=0x4D0E8, DispStringAt=0x4DACA, GetFont=0x4C670)


def atalho(alvo):
    def mov(op, v):
        return struct.pack('<HH', op | ((v >> 11 & 1) << 10) | (v >> 12), ((v >> 8 & 7) << 12) | 0x0C00 | (v & 0xFF))
    return mov(0xF240, (alvo + 1) & 0xFFFF) + mov(0xF2C0, (alvo + 1) >> 16) + b'\x60\x47'


def destino(b):
    """endereco para onde um atalho movw/movt/bx aponta"""
    def imm(o):
        a, c = struct.unpack_from('<HH', b, o)
        return ((a & 0xF) << 12) | ((a >> 10 & 1) << 11) | ((c >> 12 & 7) << 8) | (c & 0xFF)
    return ((imm(4) << 16) | imm(0)) - 1


def asm(fav_copy, onde):
    alvos = dict({n: B + o for n, o in GUI.items()}, fav_copy=fav_copy)
    texto = f""".syntax unified
.thumb
L0:

.global copia_e_lista
.thumb_func
copia_e_lista:                 @ Copy de sempre (etapa 1) e depois abre a lista
  push {{r4, lr}}
  bl fav_copy
  mov r4, r0
  movs r2, #0
  movs r3, #0
  push {{r2, r3}}           @ x0, y0
  ldr r0, ={TABELA:#x}
  movs r1, #1
  adr r2, trata
  adds r2, #1
  bl CreateDialogBox
  add sp, #8
  mov r0, r4
  pop {{r4, pc}}

.balign 4
trata:                         @ r0 = WM_MESSAGE {{id, janela, origem, dado}}
  push {{r2, r3, r4, r5, r6, lr}}     @ r2,r3 reservam 8 bytes para o texto
  ldr r1, [r0]
  cmp r1, #29                  @ WM_INIT_DIALOG
  beq inicio
  cmp r1, #15                  @ WM_PAINT
  beq pinta
  cmp.w r1, #{WM_TOQUE}
  beq toque
  bl DefaultProc
  b fim
inicio:
  ldr r0, [r0, #4]
  ldr r1, =0x00401000          @ fundo azul escuro (BGR)
  bl SetBkColor
  b fim
toque:
  ldr r1, [r0, #12]            @ GUI_PID_STATE {{x, y, pressionado}}
  cbz r1, fim
  ldrb r1, [r1, #8]
  cbnz r1, fim
  ldr r0, [r0, #4]             @ soltou o dedo: fecha
  movs r1, #0
  bl EndDialog
  b fim
pinta:
  mvn r0, #0xff000000
  bl SetColor
  movs r0, #1                  @ fonte de texto do idioma (ASCII completo)
  bl GetFont
  bl SetFont
  ldr r0, =0x20766146          @ "Fav "
  str r0, [sp]
  movs r4, #0x31
  movs r5, #60
linha:
  strh r4, [sp, #4]
  mov r0, sp
  movs r1, #60
  mov r2, r5
  bl DispStringAt
  adds r5, #60
  adds r4, #1
  cmp r4, #0x36
  bne linha
  adr r0, voltar
  movs r1, #60
  mov r2, r5
  bl DispStringAt
fim:
  pop {{r2, r3, r4, r5, r6, pc}}
.balign 4
voltar:
  .asciz "Sair"
.balign 4
.ltorg
"""
    # saltos para enderecos fixos: deslocamento relativo ao inicio do codigo (L0 fica em `onde`)
    for n, a in alvos.items():
        texto = re.sub(r'bl %s\n' % n, 'bl.w L0 + (%d)\n' % (a - onde), texto)
    return texto


def montar(pasta, texto):
    s, o, raw = (os.path.join(pasta, 'fav2.' + e) for e in ('s', 'o', 'bin'))
    open(s, 'w').write(texto)
    subprocess.run([BIN + 'as.exe', '-mcpu=cortex-m7', '-mthumb', '-o', o, s], check=True)
    rel = subprocess.run([BIN + 'objdump.exe', '-r', o], capture_output=True, text=True, check=True).stdout
    assert 'R_ARM' not in rel, 'sobraram saltos por resolver: ' + rel
    subprocess.run([BIN + 'objcopy.exe', '-O', 'binary', '-j', '.text', o, raw], check=True)
    return open(raw, 'rb').read()


def main():
    base = open(sys.argv[1], 'rb').read()
    img = bytearray(base)
    os.makedirs(sys.argv[3], exist_ok=True)
    orig = open(os.path.join(os.path.dirname(__file__), '..', 'extraido_v170', 'image.bin'), 'rb').read()
    fav_copy = destino(img[ATALHO_COPY:ATALHO_COPY + 10])
    assert img[ATALHO_COPY:ATALHO_COPY + 10] == atalho(fav_copy) and 0x80E5A324 <= fav_copy < FIM, 'base nao e a FAV-COPY-v2'
    livre = fav_copy - B          # primeiro byte, alinhado, ainda original depois do codigo da etapa 1
    while img[livre:FIM - B] != orig[livre:FIM - B]:
        livre += 4
    onde = B + livre
    assert struct.unpack_from('<I', orig, TABELA - B + 8)[0] == 0x800, 'tabela da janela nao confere'
    for n, o in GUI.items():
        assert orig[o + 8:o + 10] == b'\x60\x47', 'atalho %s nao confere' % n
    cod = montar(sys.argv[3], asm(fav_copy, onde))
    print('livre a partir de %#x: %d bytes; codigo: %d' % (onde, FIM - onde, len(cod)))
    assert len(cod) <= FIM - onde, 'codigo nao cabe'
    img[livre:livre + len(cod)] = cod
    img[ATALHO_COPY:ATALHO_COPY + 10] = atalho(onde)
    open(sys.argv[2], 'wb').write(img)
    dif = sum(a != b for a, b in zip(img, base))
    print('%d bytes alterados; sha256 %s' % (dif, hashlib.sha256(img).hexdigest()))


main()
