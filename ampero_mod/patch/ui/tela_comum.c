/* Partes comuns das telas: barra de cima, medidores, cartoes de parametro (dock). Layout de prototipo_ui/index.html. */
#include "ui.h"

const char *const ui_cat_nome[K_N] = {"DYN","FREQ","WAH","DRV","AMP","PRE","CAB","IR","EQ","MOD","DLY","RVB"};
const u32 ui_cat_cor[K_N]   = {0xFFD02E,0x7FD0FF,0xD0D0D0,0xFF8A2E,0xFF3B3B,0xFF6A4D,0x6C6CFF,0x9A8CFF,0x2F8CFF,0xB46CFF,0x1ED2C8,0x36E0A8};
const u32 ui_cat_fundo[K_N] = {0x3A2F08,0x12303F,0x303030,0x3D1E08,0x3D0E0E,0x3D1910,0x1A1A40,0x26224A,0x0A2445,0x2C1842,0x07332F,0x0B3828};

static char *num(char *p, int v)
{
    char t[12]; int n = 0;
    if (v < 0) { *p++ = '-'; v = -v; }
    do { t[n++] = '0' + v % 10; v /= 10; } while (v);
    while (n) *p++ = t[--n];
    *p = 0;
    return p;
}

static void botao(int x, int w, u32 fundo) { ui_round(x, 12, w, 48, UI_RAIO, fundo); }

void ui_titulo(const char *n, const char *nome, int x, int w)
{
    ui_texto(x, 9, 116, 54, n, F_34, C_ACCENT, A_ESQ);
    ui_texto(x + 122, 9, w - 122, 54, nome, F_28, C_PRIMARY, A_ESQ);
}
/* uso do DSP, 0..100 % do processador mais carregado: rotulo, barra e numero (222 x 18), com o meio em y + 9 */
void ui_medidor_dsp(int x, int y, int pct)
{
    char b[8];
    u32 cor = pct >= 90 ? 0xFF3B3B : pct >= 70 ? C_SCENE : C_ACCENT;
    ui_texto(x, y, 50, 18, "DSP", F_17, C_SECOND, A_ESQ);
    ui_round(x + 52, y + 5, 100, 8, 4, C_RAISED);
    if (pct > 0) ui_round(x + 52, y + 5, pct < 8 ? 8 : pct, 8, 4, cor);
    char *p = num(b, pct); *p++ = '%'; *p = 0;
    ui_texto(x + 160, y, 62, 18, b, F_17, pct >= 70 ? cor : C_PRIMARY, A_ESQ);
}
void ui_titulo_dsp(const char *n, const char *nome, int x, int w, int pct)
{
    ui_texto(x, 9, 116, 54, n, F_34, C_ACCENT, A_ESQ);
    ui_texto(x + 122, 2, w - 122, 44, nome, F_28, C_PRIMARY, A_ESQ);
    ui_medidor_dsp(x + 122, 48, pct);
}
void ui_disquete(int cx, int cy, u32 cor)
{
    ui_borda(cx - 11, cy - 11, 22, 22, 3, 2, cor);
    ui_fill(cx - 5, cy - 11, 10, 7, cor); ui_fill(cx - 6, cy + 2, 12, 9, cor);
}
void ui_menu(int cx, int cy, u32 cor) { for (int i = -1; i < 2; i++) ui_fill(cx - 11, cy + 8 * i - 1, 22, 3, cor); }

void ui_topbar(const UiDados *d)
{
    char b[12];
    ui_titulo_dsp(d->preset, d->nome, 12, TB_MODO - 20, d->dsp);
    botao(TB_MODO, 86, C_SURFACE);
    ui_texto(TB_MODO + 2, 12, 82, 48, d->modo_stomp ? "STOMP" : "PATCH", F_17, C_PRIMARY, A_CENTRO);
    botao(TB_BPM, 138, C_SURFACE);
    num(b, d->bpm);
    ui_texto(TB_BPM, 14, 72, 28, b, F_22, C_PRIMARY, A_CENTRO); ui_texto(TB_BPM, 40, 72, 16, "BPM", F_14, C_SECOND, A_CENTRO);
    num(b, d->volume);
    ui_texto(TB_VOL, 14, 66, 28, b, F_22, C_PRIMARY, A_CENTRO); ui_texto(TB_VOL, 40, 66, 16, "VOL", F_14, C_SECOND, A_CENTRO);
    num(b, d->cena + 1);
    botao(TB_CENA, 42, C_SCENE); ui_texto(TB_CENA, 12, 42, 48, b, F_28, C_ONFILL, A_CENTRO);
    botao(TB_BAT, 42, C_SURFACE); ui_texto(TB_BAT, 12, 42, 48, "BAT", F_14, C_PRIMARY, A_CENTRO);
    botao(TB_SALVAR, 42, C_SURFACE); ui_disquete(TB_SALVAR + 21, 36, C_PRIMARY);
    botao(TB_MENU, 42, C_SURFACE); ui_menu(TB_MENU + 21, 36, C_PRIMARY);
}

void ui_dock(const UiDados *d, int y)                          /* tres celulas com botao giratorio */
{
    for (int i = 0; i < 3; i++) {
        const UiParam *p = &d->param[i];
        int x = 8 + i * 262;
        ui_round(x, y, 260, 108, UI_RAIO, p->usado ? C_SURFACE : C_SUNK);
        if (!p->usado) continue;
        ui_texto(x + 14, y + 10, 232, 24, p->rotulo, F_19, C_SECOND, A_ESQ);
        ui_texto(x + 14, y + 46, 140, 50, p->valor, F_34, C_PRIMARY, A_ESQ);
        ui_knob(x + 210, y + 66, 32, p->fracao_mil, p->cor ? p->cor : C_ACCENT);
    }
}
