/* Rotina de fabrica 0x4BE0C (marcas, tipos e ordem dos 12 blocos na mensagem ao DSP), refeita para todos os modos:
   duas entradas, Split/Mixer de fabrica, serie, duas cadeias separadas (s + A + B) e "Split At / Parallel":
   s blocos em serie, p na cadeia A em paralelo com p na B, juncao, e o resto em serie numa saida so.
   No preset: Split = s (6 vira 11, porque 6 e a serie), Mixer = 16 + p.
   A geometria vai no campo Split da mensagem: inicio da B | origem da B << 4 | fim da saida A << 8, menos 0x5F7.
   Assim -1 (sem Split) continua -1 e vale 6 / 15 / 5. Quem le: as caves de patch_paralelo.py. */
typedef short s16;
#define MSG ((volatile unsigned char *)0x20009C48)
#define H16(o) (*(volatile s16 *)(MSG + (o)))
#define ORDEM(p) H16(128 + 124 * (p))
#define MARCA(p) H16(132 + 124 * (p))
#define TIPO(p)  H16(134 + 124 * (p))
void nucleos(void);   /* 0x49E54 */
void resto(void);     /* 0x4A4DC */

__attribute__((section(".text.marcas"))) void marcas(void)
{
    int s = H16(0x604), m = H16(0x620), b = 6, src = 15, out = 5, p, n;
    for (p = 0; p < 12; p++) { MARCA(p) = 0; TIPO(p) = 0; ORDEM(p) = (s16)p; }
    if (m > 6) {
        if (s == 11) s = 6;
        if (s < 0) s = 0;
        if (s > 10) s = 10;
        p = m - 16; n = (12 - s) / 2;
        if (p > n) p = n;
        if (p < 1) p = 1;
        b = s + p; n = b + p; out = 11;
        TIPO(b - 1) = 4; TIPO(n - 1) = 5;
        if (n < 12) { TIPO(n) = 6; H16(0x620) = 5; }
        else { out = b - 1; H16(0x620) = 6; }
    } else if (m < 0) {
        if (s == 6) { b = 9; src = 5; out = 8; }
        else if (s >= 0) { if (s == 0 || s > 10) s = 6; b = (s + 13) / 2; out = b - 1; }
        else goto fim;
        if (b == 9 && out == 8 && H16(0x604) == 6) goto fim;
    } else {
        TIPO(m ? m - 1 : 11) = 4; TIPO(11) = 5;
        if (m < 6) {
            TIPO(m) = 6;
            for (p = 6; p < 12; p++) ORDEM(p) = (s16)(p - 6 + m);
            for (p = m; p < 6; p++) ORDEM(p) = (s16)(p + 6);
        }
        if (s < 0) goto fim;
    }
    src = s ? s - 1 : 6;
    if (s) MARCA(s - 1) = 3;
    MARCA(s) = 1; MARCA(b) = 2;
fim:
    H16(0x604) = (s16)((b | src << 4 | out << 8) - 0x5F7);
    nucleos();
    resto();
}
