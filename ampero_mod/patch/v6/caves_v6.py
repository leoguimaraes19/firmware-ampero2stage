# Desvios de tela da v6: valem para qualquer posicao do Split (r8 = blocos em comum, 1..6).
# Linha de baixo: Cadeia B a esquerda ate OUT B; fim da Cadeia A (T = (r8+1)>>1 blocos) a direita ate OUT A.
# XA0 = 746 - 98*T ; AE = XA0 - 16 ; XOB = AE - 72 ; XB0 = 70.
import sys
BASE = 0x80e5a1d8          # funcao sem nenhuma referencia (686 bytes de codigo)
LIMITE = 686
src = '''
  bx lr ;2
cave1:
  ldr r0,[sp,#0x94] ;2
  cmp r0,#0x5 ;2
  bhi c1_done ;2
  adds r0,r6,#0x1 ;2
  bne c1_done ;2
  ldr r0,[sp,#0x94] ;2
  cmp r0,#0x0 ;2
  bne c1_set ;2
  movs r0,#0x6 ;2
c1_set:
  mov r8,r0 ;2
  movw r0,#0x810 ;4
  str r0,[sp,#0x4c] ;2
c1_done:
  cmp.w r8,#0xffffffff ;4
  bx lr ;2
cave2:
  adds r0,r6,#0x1 ;2
  bne c2_orig ;2
  cmp.w r8,#0xffffffff ;4
  beq c2_orig ;2
  ldr r0,[sp,#0x4c] ;2
  cmp r0,#0x0 ;2
  beq c2_orig ;2
  cmp r5,#0x1 ;2
  bne c2_b ;2
  adds.w r0,r8,#0x1 ;4
  lsrs r0,r0,#0x1 ;2
  mov.w r11,#0x62 ;4
  mul r0,r0,r11 ;4
  movw r11,#0x2ea ;4
  sub.w r11,r11,r0 ;4
  bx lr ;2
c2_b:
  adds.w r0,r8,#0x1 ;4
  lsrs r0,r0,#0x1 ;2
  adds r0,#0x1 ;2
  cmp r5,r0 ;2
  bne c2_ret ;2
  movw r11,#0x46 ;4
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
  adds r0,r6,#0x1 ;2
  bne c3_ret ;2
  cmp.w r8,#0xffffffff ;4
  beq c3_ret ;2
  ldr r0,[sp,#0x4c] ;2
  cmp r0,#0x0 ;2
  beq c3_ret ;2
  movs r0,#0x36 ;2
  strh.w r0,[sp,#0x58] ;4
  adds.w r0,r8,#0x1 ;4
  lsrs r0,r0,#0x1 ;2
  movs r1,#0x62 ;2
  mul r0,r0,r1 ;4
  movw r1,#0x82da ;4
  subs r0,r1,r0 ;2
  strh.w r0,[sp,#0x5e] ;4
  push {r4,lr} ;2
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
  ldrh.w r1,[sp,#0x6e] ;4
  sub.w r1,r1,#0x8000 ;4
  subs r1,#0x48 ;2
  bl 0x80e0001e ;4
  add sp,#0x8 ;2
  pop {r4,pc} ;2
c3_ret:
  bx lr ;2
cave4:
  ldrh.w r12,[sp,#0x1a] ;4
  cmp.w r12,#0x8000 ;4
  bcc c4_norm ;2
  cmp.w r12,#0x9000 ;4
  bcs c4_norm ;2
  push {r3,r4,r5,r6,r7,lr} ;2
  mov r6,r2 ;2
  sub.w r7,r12,#0x8000 ;4
  sub.w r2,r7,#0x2f ;4
  mov r3,r1 ;2
  bl 0x80e014e6 ;4
  mov r0,r7 ;2
  mov r1,r4 ;2
  mov r2,r6 ;2
  mov r3,r4 ;2
  bl 0x80e014e6 ;4
  adds r6,r4,r5 ;2
  lsrs r6,r6,#0x1 ;2
  movw r0,#0x28f ;4
  mov r1,r5 ;2
  mov r2,r0 ;2
  mov r3,r6 ;2
  bl 0x80e014e6 ;4
  mov r0,r7 ;2
  mov r1,r6 ;2
  movw r2,#0x28f ;4
  mov r3,r6 ;2
  bl 0x80e014e6 ;4
  mov r0,r7 ;2
  mov r1,r6 ;2
  mov r2,r7 ;2
  mov r3,r4 ;2
  bl 0x80e014e6 ;4
  pop {r3,r4,r5,r6,r7,pc} ;2
c4_norm:
  b.w 0x80e014e6 ;4
'''
labels = {}; items = []; a = BASE
for ln in src.strip('\n').splitlines():
    ln = ln.strip()
    if ln.endswith(':'): labels[ln[:-1]] = a; continue
    ins, sz = ln.rsplit(';', 1)
    items.append((a, ins.strip(), int(sz))); a += int(sz)
assert a - BASE <= LIMITE, a - BASE
print('bytes', a - BASE, {k: hex(v) for k, v in labels.items() if k.startswith('cave')}, file=sys.stderr)
items += [(0x80e01a76, 'bl cave1', 4), (0x80e01d26, 'bl cave2', 4), (0x80e01e4a, 'bl cave3', 4), (0x80e415d0, 'bl cave4', 4)]
for a, ins, sz in items:
    for k, v in sorted(labels.items(), key=lambda kv: -len(kv[0])):
        ins = ins.replace(' ' + k, ' ' + hex(v)).replace(',' + k, ',' + hex(v))
    print('%x|%s|%d' % (a, ins, sz))
