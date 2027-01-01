/* Bateria (tela 15) e troca de banco no modo Stomp (tela 9), V1.7.0. Incluido no fim de pedal.c. NAO TESTADO NO APARELHO.
   A fabrica continua tratando toque, knobs e som; aqui so muda a pintura. Ver docs/ui/TELA-BATERIA.md. */
#define CB15_FABRICA ((void (*)(GuiMsg *))0x80E47F01u)
#define AT15_FABRICA ((void (*)(u8 *))0x80E07C91u)
static const u8 *c15;                                          /* +2AC BPM, +2AE tocando, +2AF sincronia, +2B0 volume, +2A9 editando */

static int linha15(const int *k)
{
    int win = k[0], cmd = k[1], i = k[2], x = k[4], y = k[5], w = k[6] - x + 1, h = k[7] - y + 1;
    if (cmd == 5) { ui_fill(x, y, w, h, C_SURFACE); return 0; }
    if (cmd == 6 || cmd == 14) return 0;
    if (cmd != 0x12) return LB_Padrao(k);
    u16 d[26];
    char t[40];
    memset(d, 0, sizeof d); LB_GetData(win, d, 0x34);
    t[0] = 0; LB_Texto(win, i, 0, t, sizeof t);
    int sel = d[1] == i;
    ui_fill(x, y, w, h, C_SURFACE);
    if (sel) ui_round(x + 5, y + 2, w - 10, h - 4, UI_RAIO, C_ACCBG);
    if (d[2] == i && (d[0] & 0xFF) == 1) ui_borda(x + 5, y + 2, w - 10, h - 4, UI_RAIO, 2, C_ACCENT);
    ui_texto(x + 20, y, w - 36, h, t, F_22, sel ? C_ACCENT : C_PRIMARY, A_ESQ);
    return 0;
}

static int skin15(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win);
    u32 fundo = FN(0x80E00BE0, int, int)(win) == 1 ? C_RAISED : C_SURFACE;
    char b[8];
    if (id == 0x806) { ui_borda(0, 0, w, h, UI_RAIO, c15 && c15[0x2A9] ? 4 : 2, C_ACCENT); return 0; }      /* foco; grosso = editando */
    ui_fill(0, 0, w, h, C_BG);
    if (!c15) return 0;
    if (id == 0x803) { pilula(0, 14, 68, 50, "<", F_28, fundo, C_ACCENT); return 0; }
    if (id == 0x804) {
        int toca = c15[0x2AE] == 1, cx = w / 2, cy = 64;                 /* a moldura de foco da fabrica vai ate y=280 */
        ui_round(4, 1, w - 8, 126, UI_RAIO, toca ? C_ACCENT : fundo);
        if (toca) ui_fill(cx - 22, cy - 22, 44, 44, C_ONFILL);
        else { GuiPoint t[3] = {{-20, -30}, {32, 0}, {-20, 30}}; GUI_SetColor(bgr(C_ACCENT)); GUI_FillPolygon(t, 3, cx, cy); }
        return 0;
    }
    ui_round(4, 2, w - 8, h - 10, UI_RAIO, C_SURFACE);
    if (id == 0x805) {
        int l = c15[0x2AF] == 1;
        ui_texto(18, 8, w - 36, 26, "Sincronia", F_17, C_SECOND, A_ESQ);
        ui_texto(18, 40, 110, 46, l ? "Ligada" : "Desligada", F_22, C_PRIMARY, A_ESQ);
        ui_round(w - 80, 48, 58, 30, UI_RAIO, l ? C_ACCENT : C_RAISED);
        ui_round(l ? w - 48 : w - 77, 51, 23, 24, UI_RAIO, l ? C_ONFILL : C_PRIMARY);
        return 0;
    }
    int bpm = id == 0x801, v = bpm ? *(const short *)(c15 + 0x2AC) : c15[0x2B0], l = w - 36;
    int mil = bpm ? (v - 40) * 1000 / 260 : v * 10;
    if (mil < 0) mil = 0;
    if (mil > 1000) mil = 1000;
    ui_texto(18, 8, 110, 26, bpm ? "BPM" : "Volume", F_17, C_SECOND, A_ESQ);
    inteiro(b, v); ui_texto(w - 118, 8, 100, 44, b, F_34, C_PRIMARY, A_DIR);
    ui_round(18, 68, l, 14, 7, C_RAISED);
    if (l * mil / 1000 > 0) ui_round(18, 68, l * mil / 1000 < 14 ? 14 : l * mil / 1000, 14, 7, C_ACCENT);
    return 0;
}

__attribute__((used)) void meu_cb15(GuiMsg *m)
{
    if (m->id == WM_PAINT) {
        ui_fill(0, 0, 800, 480, C_BG);
        ui_texto(104, 14, 400, 50, "Bateria", F_28, C_PRIMARY, A_ESQ);
        ui_round(400, 86, 384, 278, UI_RAIO, C_SURFACE);
        return;
    }
    CB15_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) {
        c15 = 0;
        int h = WM_GetDialogItem(m->win, 0x807); if (h) WM_HideWindow(h);
    }
}
__attribute__((used)) void at15(u8 *c)
{
    int w = *(const int *)(c + 0x2A0);
    if (w) {
        c15 = c;
        int h = WM_GetDialogItem(w, 0x807); if (h && WM_IsVisible(h)) WM_HideWindow(h);
        for (int id = 0x801; id <= 0x806; id++) poe_skin(WM_GetDialogItem(w, id), skin15);
        h = WM_GetDialogItem(w, 0x808);
        if (h) {
            u8 *o = WM_Trava(h);
            int ja = *(u32 *)(o + 0x7C) == ((u32)linha15 | 1);
            WM_Solta(&o);
            if (!ja) LV_Desenho(h, linha15);
        }
    }
    AT15_FABRICA(c);
}

/* ---------- troca de banco: ctx +0x2A0 janela, +0x2A8 patch atual, +0x2AA banco mostrado (0..59) ---------- */
#define CB9_FABRICA ((void (*)(GuiMsg *))0x80E4E62Du)
#define AT9_FABRICA ((void (*)(u8 *))0x80E1954Du)
#define BancoTexto  FN(0x80E013BA, const char *, int)
static const u8 *c9;

static int skin9(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win);
    ui_fill(0, 0, w, h, C_BG);
    if (!c9) return 0;
    int n = *(const short *)(c9 + 0x2AA) * 5, i = id - 0x803;
    u32 fundo = FN(0x80E00BE0, int, int)(win) == 1 ? C_RAISED : C_SURFACE;
    if (id == 0x808) {
        ui_texto(0, 6, w, 30, "Banco", F_19, C_SECOND, A_CENTRO);
        ui_texto(0, 30, w, h - 40, BancoTexto(n), F_96, C_PRIMARY, A_CENTRO);
        return 0;
    }
    if (id < 0x803) {
        int mais = id == 0x802;
        ui_round(0, 0, w, h, UI_RAIO, fundo);
        ui_texto(12, 6, 60, 56, mais ? "7" : "6", F_46, C_SECOND, A_ESQ);
        ui_texto(0, 70, w, 60, mais ? ">" : "<", F_46, C_ACCENT, A_CENTRO);
        ui_texto(0, h - 40, w, 30, mais ? "Proximo" : "Anterior", F_19, C_PRIMARY, A_CENTRO);
        return 0;
    }
    int sel = n + i == *(const short *)(c9 + 0x2A8);
    char b[2] = {(char)('1' + i), 0};
    ui_round(0, 0, w, h, UI_RAIO, sel ? C_ACCENT : fundo);
    ui_texto(12, 6, 60, 56, b, F_46, sel ? C_ONFILL : ui_cor_patch[i], A_ESQ);
    ui_paragrafo(12, 72, w - 20, 28, 3, PresetNome(n + i), sel ? C_ONFILL : C_PRIMARY);
    return 0;
}

__attribute__((used)) void meu_cb9(GuiMsg *m)
{
    if (m->id == WM_PAINT) {
        ui_fill(0, 0, 800, 480, C_BG);
        if (c9) ui_titulo(PresetTexto(*(const short *)(c9 + 0x2A8)), PresetNome(*(const short *)(c9 + 0x2A8)), 16, 500);
        ui_texto(520, 9, 266, 54, "Escolha o patch: 1 a 5", F_19, C_SECOND, A_DIR);
        return;
    }
    CB9_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) c9 = 0;
}
__attribute__((used)) void at9(u8 *c)
{
    int w = *(const int *)(c + 0x2A0);
    if (w) {
        if (!c9) WM_InvalidateWindow(w);
        c9 = c;
        for (int id = 0x809; id <= 0x80A; id++) { int h = WM_GetDialogItem(w, id); if (h && WM_IsVisible(h)) WM_HideWindow(h); }
        for (int id = 0x801; id <= 0x808; id++) poe_skin(WM_GetDialogItem(w, id), skin9);
    }
    AT9_FABRICA(c);
}
