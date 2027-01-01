"""Percorre os GIFs da secao MCU bloco a bloco e mede a extensao XMP (metadados que o decodificador ignora).
uso (na raiz): python -I tools/analise/mcu_gif.py [pasta_para_copias]"""
import os, re, struct, sys
b = open('extraido_v170/s0_tipo00_mcu_rt1052.bin', 'rb').read()
B = 0x80DB3AD0


def subblocos(p):
    while b[p]:
        p += 1 + b[p]
    return p + 1


def gif(o):
    p = o + 13
    if b[o + 10] & 0x80:
        p += 3 << ((b[o + 10] & 7) + 1)
    xmp, quadros = None, 0
    while b[p] != 0x3B:
        ini = p
        if b[p] == 0x21:
            p = subblocos(p + 2)
            if b[ini + 1] == 0xFF and b[ini + 3:ini + 11] == b'XMP Data':
                xmp = (ini, p - ini)
        elif b[p] == 0x2C:
            f = b[p + 9]
            p += 10 + (3 << ((f & 7) + 1) if f & 0x80 else 0)
            p = subblocos(p + 1)
            quadros += 1
        else:
            raise ValueError('bloco %#x em %#x' % (b[p], p))
    return p + 1 - o, quadros, xmp


total = 0
todos = [m.start() for m in re.finditer(rb'GIF8[79]a', b)]
print(len(todos), 'GIFs')
for o in todos:
    try:
        tam, q, xmp = gif(o)
    except (ValueError, IndexError) as e:
        print(hex(o), 'nao lido:', e)
        continue
    refs = [hex(m.start()) for m in re.finditer(re.escape(struct.pack('<I', B + o)), b)]
    if xmp:
        total += xmp[1]
        print('GIF %#x %d bytes, %d quadros, XMP em %#x com %d bytes, ponteiros em %s, fim %#x' % (o, tam, q, xmp[0], xmp[1], refs, o + tam))
print('espaco recuperavel:', total)
