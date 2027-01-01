"""Arquivo .clo (Sound Clone) com um efeito VFX dentro, e as mensagens USB que o levam ao pedal. So monta bytes: nao envia nada.
Formato lido do HTUSBTools.dll (FUN_180094d10, cd770, d31b0) e do receptor do pedal (V1.7.0, 0x25CF8).
uso: python -I plataforma/clo.py <efeito.vfx> <saida.clo>"""
import struct, sys

TAM, INICIO = 8840, 0x88            # o cabecalho do .clo vai ate 0x88; o efeito vem depois
LIMITE = TAM - INICIO
PEDACO = 0xB7


def crc(d):
    """CRC-16/Modbus com os dois bytes trocados, como o editor calcula ('123456789' -> 0x374B)."""
    c = 0xFFFF
    for x in d:
        c ^= x
        for _ in range(8): c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return (c & 0xFF) << 8 | c >> 8


def embrulha(vfx):
    if vfx[:4] != b'VFX\0': raise ValueError('nao e um efeito VFX')
    if len(vfx) > LIMITE: raise ValueError('efeito com %d bytes; o limite no .clo e %d' % (len(vfx), LIMITE))
    corpo = bytearray(TAM)
    struct.pack_into('<I', corpo, 20, 0x2200)
    corpo[INICIO:INICIO + len(vfx)] = vfx
    struct.pack_into('<IIHH', corpo, 0, 0x49535456, TAM, crc(corpo[12:]), 0)
    return bytes(corpo)


def confere(a):
    m, n, c, z = struct.unpack_from('<IIHH', a)
    return m == 0x49535456 and n == len(a) == TAM and c == crc(a[12:]) and z == 0


def desembrulha(a):
    if not confere(a): raise ValueError('.clo invalido')
    return a[INICIO:]


def registro(nome, arquivo):
    return nome.encode('ascii')[:19].ljust(20, b'\0') + struct.pack('<I', 1) + arquivo


def lzo_literal(d):
    """LZO1X valido sem compressao: uma sequencia literal e o marcador de fim."""
    n = len(d); assert n > 3 + 15
    k = n - 18; s = bytearray(b'\0')
    while k > 255: s.append(0); k -= 255
    s.append(k)
    return bytes(s) + d + b'\x11\0\0'


def mensagem(slot, reg):
    """SEMPRE em LZO: o pedal descompacta sem conferir, e dados crus escrevem fora da memoria dele (visto no simulador)."""
    if not 0 <= slot < 30 or len(reg) != 24 + TAM: raise ValueError('slot ou registro invalido')
    corpo = struct.pack('<I', slot) + reg
    corpo = struct.pack('<HH', sum(corpo) & 0xFFFF, 0) + corpo
    corpo = lzo_literal(corpo)
    return struct.pack('<II', 0x07000000, len(corpo)) + corpo


def quadros(msg, seq):
    s7 = lambda v: bytes((v & 0x7F, v >> 7))
    r = []
    for o in range(0, len(msg), PEDACO):
        n = b''.join(bytes((x >> 4, x & 15)) for x in msg[o:o + PEDACO])
        r.append(b'\xf0\x21\x25MP' + bytes((seq & 0x7F, 0, sum(n) & 0x7F, 0x12)) + s7(len(msg)) + s7(o) + n + b'\xf7')
    return r


if __name__ == '__main__':
    a = embrulha(open(sys.argv[1], 'rb').read())
    open(sys.argv[2], 'wb').write(a)
    print('%s: %d bytes' % (sys.argv[2], len(a)))
