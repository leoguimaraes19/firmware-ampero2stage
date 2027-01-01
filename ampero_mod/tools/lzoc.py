"""Compressor LZO1X (formato padrao, compativel com lzo1x_decompress / minilzo).
Usa so instrucoes M2/M3/M4 + corridas de literais; nunca emite M1.
"""
import sys

M2_MAX_OFF = 0x0800
M3_MAX_OFF = 0x4000
M4_MAX_OFF = 0xBFFF
MAX_CHAIN = 16


def _ext(out, n):
    # n >= 1 : zeros de 255 em 255, depois o resto (nao-zero)
    while n > 255:
        out.append(0)
        n -= 255
    out.append(n)


def compress(src):
    n = len(src)
    out = bytearray()
    head = {}
    prev = [0] * n if n < (1 << 26) else None
    prev = {}
    lit_start = 0
    i = 0
    last_s_pos = -1  # posicao em out do byte que carrega os bits S da ultima instrucao de match
    first = True

    def emit_literals(start, end):
        nonlocal first, last_s_pos
        L = end - start
        if L == 0:
            return
        if first:
            first = False
            if L <= 238:
                out.append(L + 17)
            else:
                out.append(0)
                _ext(out, L - 18) if L > 18 else None
            out.extend(src[start:end])
            last_s_pos = -1
            return
        if L <= 3 and last_s_pos >= 0:
            out[last_s_pos] |= L
            out.extend(src[start:end])
            return
        if L <= 18:
            out.append(L - 3)
        else:
            out.append(0)
            _ext(out, L - 18)
        out.extend(src[start:end])
        last_s_pos = -1

    def emit_match(dist, ln):
        nonlocal last_s_pos, first
        first = False
        if ln <= 8 and dist <= M2_MAX_OFF:
            d1 = dist - 1
            out.append(((ln - 1) << 5) | ((d1 & 7) << 2))
            last_s_pos = len(out) - 1
            out.append(d1 >> 3)
        elif dist <= M3_MAX_OFF:
            if ln <= 33:
                out.append(32 | (ln - 2))
            else:
                out.append(32)
                _ext(out, ln - 33)
            d1 = dist - 1
            out.append((d1 & 0x3f) << 2)
            last_s_pos = len(out) - 1
            out.append(d1 >> 6)
        else:
            d1 = dist - 0x4000
            hi = (d1 >> 14) & 1
            if ln <= 9:
                out.append(16 | (hi << 3) | (ln - 2))
            else:
                out.append(16 | (hi << 3))
                _ext(out, ln - 9)
            out.append((d1 & 0x3fff) << 2 & 0xff)
            last_s_pos = len(out) - 1
            out.append((d1 & 0x3fff) >> 6)

    def insert(p):
        if p + 3 <= n:
            k = src[p:p + 3]
            old = head.get(k)
            if old is not None:
                prev[p] = old
            head[k] = p

    while i < n:
        best_len = 0
        best_dist = 0
        if i + 3 <= n:
            k = src[i:i + 3]
            cand = head.get(k)
            chain = 0
            while cand is not None and chain < MAX_CHAIN:
                dist = i - cand
                if dist > M4_MAX_OFF:
                    break
                if dist != 0x4000:  # M4 com d1==0 seria marcador de fim
                    l = 3
                    mx = n - i
                    while l < mx and src[cand + l] == src[i + l]:
                        l += 1
                        if l >= 2048:
                            break
                    # M3/M4 pagam 3 bytes; M2 so ate 8
                    if l > best_len or (l == best_len and dist < best_dist):
                        best_len, best_dist = l, dist
                cand = prev.get(cand)
                chain += 1
        # match de 3 longe demais nao compensa; exige >=4 se nao couber em M2
        if best_len >= 3 and not (best_len == 3 and best_dist > M2_MAX_OFF):
            emit_literals(lit_start, i)
            emit_match(best_dist, best_len)
            for p in range(i, i + best_len):
                insert(p)
            i += best_len
            lit_start = i
        else:
            insert(i)
            i += 1
    emit_literals(lit_start, n)
    # marcador de fim: M4 com distancia 0
    out.extend(b'\x11\x00\x00')
    return bytes(out)


if __name__ == '__main__':
    sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
    from lzo import lzo1x
    import os, random
    random.seed(1)
    tests = [b'', b'a', b'abc', b'abcd' * 1000, bytes(range(256)) * 50, os.urandom(5000),
             b'\0' * 70000, bytes(random.choice(b'ab\0') for _ in range(100000))]
    for t in tests:
        c = compress(t)
        if not t:
            continue
        d, ip = lzo1x(c, 0)
        assert bytes(d) == t and ip == len(c), (len(t), len(d))
    print('selftest ok')
