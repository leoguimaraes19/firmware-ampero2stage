/* Simulacao no PC: as funcoes ui_* gravam comandos (uma linha JSON por chamada) que render.html desenha.
   uso: mock.exe patch|cadeia [split] > cmds.js */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "../ui.h"

static const int px[F_N] = {14, 17, 19, 22, 28, 34, 46, 52, 96};
static void str(const char *s) { putchar('"'); for (; *s; s++) { if (*s == '"' || *s == '\\') putchar('\\'); putchar(*s); } putchar('"'); }
void ui_fill(int x, int y, int w, int h, u32 c) { printf("['r',%d,%d,%d,%d,0,%u],\n", x, y, w, h, c); }
void ui_round(int x, int y, int w, int h, int r, u32 c) { printf("['r',%d,%d,%d,%d,%d,%u],\n", x, y, w, h, r, c); }
void ui_borda(int x, int y, int w, int h, int r, int e, u32 c) { printf("['b',%d,%d,%d,%d,%d,%d,%u],\n", x, y, w, h, r, e, c); }
void ui_linha(int a, int b, int c2, int d, int e, u32 c) { printf("['l',%d,%d,%d,%d,%d,%u],\n", a, b, c2, d, e, c); }
void ui_losango(int x, int y, int r, u32 c) { printf("['d',%d,%d,%d,%u],\n", x, y, r, c); }
void ui_texto(int x, int y, int w, int h, const char *s, int f, u32 c, int a)
{ printf("['t',%d,%d,%d,%d,", x, y, w, h); str(s); printf(",%d,%u,%d],\n", px[f], c, a); }

static void cp(char *d, const char *s) { strcpy(d, s); }
int main(int argc, char **argv)
{
    UiDados d; memset(&d, 0, sizeof d);
    cp(d.preset, "A01-1"); cp(d.nome, "Ampero To Stage");
    const char *bn[5] = {"Ampero To Stage", "Limpo Brilhante", "Crunch 70", "Solo Delay", "Ambiente"};
    for (int i = 0; i < 5; i++) cp(d.banco[i], bn[i]);
    d.bpm = 120; d.volume = 70; d.medidor[0] = 620; d.medidor[1] = 550; d.medidor[2] = 700;
    struct { int c, on; const char *n; } s[12] = {
        {K_DYN,1,"Compressor"},{K_WAH,0,"Clay Wah"},{K_DRV,1,"Green Drive"},{K_AMP,1,"Black Twin"},{K_CAB,1,"Voxy 1x10 A"},
        {K_EQ,1,"Guitar EQ 1"},{K_MOD,0,"Aozora Chorus"},{K_DLY,1,"Analog Delay M"},{K_RVB,1,"Studio"},{K_AMP,1,"Tweed Champ"},{K_CAB,1,"TWD 1x10"},{-1,0,""}};
    for (int i = 0; i < 12; i++) if (s[i].c >= 0) { d.slot[i].usado = 1; d.slot[i].cat = s[i].c; d.slot[i].ligado = s[i].on; cp(d.slot[i].nome, s[i].n); }
    d.sel = 3; d.split = argc > 2 ? atoi(argv[2]) : 6;
    cp(d.param[0].rotulo, "AMP Volume"); cp(d.param[0].valor, "20"); d.param[0].fracao_mil = 200; d.param[0].cor = 0xF4A25C; d.param[0].usado = 1;
    cp(d.param[1].rotulo, "DLY Mix");    cp(d.param[1].valor, "50"); d.param[1].fracao_mil = 500; d.param[1].cor = 0x73BDFF; d.param[1].usado = 1;
    cp(d.param[2].rotulo, "Volume do patch"); cp(d.param[2].valor, "70"); d.param[2].fracao_mil = 700; d.param[2].usado = 1;
    printf("CMDS.push([\n");
    if (argc > 1 && !strcmp(argv[1], "cadeia")) { d.modo_stomp = 1; tela_cadeia(&d); } else tela_patch(&d);
    printf("]);\n");
    return 0;
}
