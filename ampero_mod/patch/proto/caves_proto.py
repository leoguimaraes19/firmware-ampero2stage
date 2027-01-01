# Desvios de tela para os prototipos de divisao fixa (k = 2 ou 4).
# Linha de cima: IN, k blocos em comum, Split, 6-k blocos da Cadeia A.
# Linha de baixo: Cadeia B (slots t+1..6) a esquerda ate OUT B; fim da Cadeia A (slots 1..t) a direita ate OUT A.
# uso: python -I caves_proto.py <k>  > asm_in_sz_k.txt
import sys
K = int(sys.argv[1]); assert K in (2, 4)
T = K // 2                          # blocos da Cadeia A na linha de baixo
STEP = 0x44 + 30                    # largura do bloco + espaco
XB0 = 70                            # 1o bloco da Cadeia B
XOB = XB0 + (6 - T) * STEP          # OUT B logo depois da Cadeia B
XA0 = 740 - 24 - 0x44 - (T - 1) * STEP   # 1o bloco do fim da Cadeia A (OUT A em 740)
AE = XA0 - 16                       # descida para o fim da Cadeia A
VX = 715                            # descida no fim da linha de cima
REL = 0x3c
BLOCKS = {
 'F1': (0x80e37908, f'''
  bx lr ;2
cave1:
  ldr r0,[sp,#0x94] ;2
  cmp r0,#0x5 ;2
  bhi c1_done ;2
  adds r0,r6,#0x1 ;2
  bne c1_done ;2
  movs r0,#{K:#x} ;2
  mov r8,r0 ;2
  movw r0,#0x810 ;4
  str r0,[sp,#0x4c] ;2
c1_done:
  cmp.w r8,#0xffffffff ;4
  bx lr ;2
cave2:
  cmp.w r8,#{K:#x} ;4
  bne c2_orig ;2
  adds r0,r6,#0x1 ;2
  bne c2_orig ;2
  cmp r5,#0x1 ;2
  bne c2_b ;2
  movw r11,#{XA0:#x} ;4
  bx lr ;2
c2_b:
  cmp r5,#{T+1:#x} ;2
  bne c2_ret ;2
  movw r11,#{XB0:#x} ;4
c2_ret:
  bx lr ;2
c2_orig:
  cmp r5,#0x1 ;2
  bne c2_ret ;2
  cmp.w r8,#0xffffffff ;4
  beq c2_ret ;2
  add.w r0,r11,r9 ;4
  adds r0,#0x1e ;2
  uxth.w r11,r0 ;4
  bx lr ;2
cave3:
  strb.w r8,[sp,#0x60] ;4
  cmp.w r8,#{K:#x} ;4
  bne c3_ret ;2
  adds r0,r6,#0x1 ;2
  bne c3_ret ;2
  movs r0,#{XB0-16:#x} ;2
  strh.w r0,[sp,#0x58] ;4
  movw r0,#{0x8000+AE:#x} ;4
  strh.w r0,[sp,#0x5e] ;4
  push {{r4,lr}} ;2
  sub sp,#0x8 ;2
  ldr r0,[sp,#0x9c] ;2
  movw r1,#0x810 ;4
  bl 0x80e0000a ;4
  ldr r2,[sp,#0x8c] ;2
  movs r3,#0x38 ;2
  str r3,[sp,#0x0] ;2
  movs r3,#0x32 ;2
  movw r1,#0x2e4 ;4
  bl 0x80e0001e ;4
  ldr r0,[sp,#0x9c] ;2
  movw r1,#0x811 ;4
  bl 0x80e0000a ;4
  ldr r2,[sp,#0x8c] ;2
  movs r3,#0x38 ;2
  str r3,[sp,#0x0] ;2
  movs r3,#0x32 ;2
  movw r1,#{XOB:#x} ;4
  bl 0x80e0001e ;4
  add sp,#0x8 ;2
  pop {{r4,pc}} ;2
c3_ret:
  bx lr ;2
'''),
 'F2': (0x80e2c190, f'''
  bx lr ;2
cave4:
  ldrh.w r12,[sp,#0x1a] ;4
  cmp.w r12,#0x8000 ;4
  bcc c4_norm ;2
  cmp.w r12,#0x9000 ;4
  bcs c4_norm ;2
  push {{r3,r4,r5,r6,r7,lr}} ;2
  mov r6,r2 ;2
  sub.w r7,r12,#0x8000 ;4
  movw r2,#{XOB+25-REL:#x} ;4
  mov r3,r1 ;2
  bl 0x80e014e6 ;4
  mov r0,r7 ;2
  mov r1,r4 ;2
  mov r2,r6 ;2
  mov r3,r4 ;2
  bl 0x80e014e6 ;4
  adds r6,r4,r5 ;2
  lsrs r6,r6,#0x1 ;2
  movw r0,#{VX-REL:#x} ;4
  mov r1,r5 ;2
  mov r2,r0 ;2
  mov r3,r6 ;2
  bl 0x80e014e6 ;4
  mov r0,r7 ;2
  mov r1,r6 ;2
  movw r2,#{VX-REL:#x} ;4
  mov r3,r6 ;2
  bl 0x80e014e6 ;4
  mov r0,r7 ;2
  mov r1,r6 ;2
  mov r2,r7 ;2
  mov r3,r4 ;2
  bl 0x80e014e6 ;4
  pop {{r3,r4,r5,r6,r7,pc}} ;2
c4_norm:
  b.w 0x80e014e6 ;4
'''),
}
labels = {}; items = []
for name, (base, src) in BLOCKS.items():
    a = base
    for ln in src.strip('\n').splitlines():
        ln = ln.strip()
        if not ln: continue
        if ln.endswith(':'):
            labels[ln[:-1]] = a; continue
        ins, sz = ln.rsplit(';', 1)
        items.append((a, ins.strip(), int(sz))); a += int(sz)
    print(name, hex(base), 'bytes', a - base, file=sys.stderr)
items += [(0x80e01a76, 'bl cave1', 4), (0x80e01d26, 'bl cave2', 4),
          (0x80e01e4a, 'bl cave3', 4), (0x80e415d0, 'bl cave4', 4)]
for a, ins, sz in items:
    for k, v in sorted(labels.items(), key=lambda kv: -len(kv[0])):
        ins = ins.replace(' ' + k, ' ' + hex(v)).replace(',' + k, ',' + hex(v))
    print('%x|%s|%d' % (a, ins, sz))
print('K=%d XB0=%d XOB=%d XA0=%d AE=%d' % (K, XB0, XOB, XA0, AE), file=sys.stderr)
