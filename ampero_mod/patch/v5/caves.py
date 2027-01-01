# Gera a lista de instruções Thumb dos desvios da tela (v5), com rótulos resolvidos.
# Saída: linhas "endereço|instrução" para o script AsmLines.java do Ghidra.
import sys
BLOCKS = {
 'F1': (0x80e37908, '''
  bx lr ;2
cave1:
  ldr r0,[sp,#0x94] ;2
  cmp r0,#0x5 ;2
  bhi c1_done ;2
  adds r0,r6,#0x1 ;2
  bne c1_done ;2
  movs r0,#0x6 ;2
  mov r8,r0 ;2
  movw r0,#0x810 ;4
  str r0,[sp,#0x4c] ;2
c1_done:
  cmp.w r8,#0xffffffff ;4
  bx lr ;2
cave2:
  cmp.w r8,#0x6 ;4
  bne c2_orig ;2
  adds r0,r6,#0x1 ;2
  bne c2_orig ;2
  ldr r0,[sp,#0x4c] ;2
  cbz r0,c2_orig ;2
  cmp r5,#0x1 ;2
  bne c2_4 ;2
  movs r0,#0x52 ;2
  mov r11,r0 ;2
  bx lr ;2
c2_4:
  cmp r5,#0x4 ;2
  bne c2_ret ;2
  push {r4,lr} ;2
  sub sp,#0x8 ;2
  ldr r0,[sp,#0x9c] ;2
  movw r1,#0x810 ;4
  bl 0x80e0000a ;4
  ldr r2,[sp,#0x8c] ;2
  movs r3,#0x38 ;2
  str r3,[sp,#0x0] ;2
  movs r3,#0x32 ;2
  mov r1,r11 ;2
  bl 0x80e0001e ;4
  add.w r11,r11,r9 ;4
  add.w r11,r11,#0x32 ;4
  add sp,#0x8 ;2
  pop {r4,pc} ;2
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
'''),
 'F2': (0x80e2c190, '''
  bx lr ;2
cave3:
  strb.w r8,[sp,#0x60] ;4
  cmp.w r8,#0x6 ;4
  bne c3_ret ;2
  adds r0,r6,#0x1 ;2
  bne c3_ret ;2
  ldr r0,[sp,#0x4c] ;2
  cbz r0,c3_ret ;2
  movs r0,#0x42 ;2
  strh.w r0,[sp,#0x58] ;4
  movw r0,#0x81b9 ;4
  strh.w r0,[sp,#0x5e] ;4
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
  sub.w r2,r7,#0x28 ;4
  mov r3,r1 ;2
  bl 0x80e014e6 ;4
  mov r0,r7 ;2
  mov r1,r4 ;2
  mov r2,r6 ;2
  mov r3,r4 ;2
  bl 0x80e014e6 ;4
  adds r1,r4,r5 ;2
  lsrs r1,r1,#0x1 ;2
  mov r0,r7 ;2
  mov r2,r7 ;2
  mov r3,r4 ;2
  bl 0x80e014e6 ;4
  pop {r3,r4,r5,r6,r7,pc} ;2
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
    print(name, hex(base), 'fim', hex(a), 'bytes', a - base, file=sys.stderr)
# desvios nas funções originais
sites = [(0x80e01a76, 'bl cave1', 4), (0x80e01d26, 'bl cave2', 4),
         (0x80e01e4a, 'bl cave3', 4), (0x80e415d0, 'bl cave4', 4)]
items += sites
for a, ins, sz in items:
    for k, v in labels.items():
        ins = ins.replace(' ' + k, ' ' + hex(v)).replace(',' + k, ',' + hex(v))
    print('%x|%s|%d' % (a, ins, sz))
print('labels', {k: hex(v) for k, v in labels.items()}, file=sys.stderr)
