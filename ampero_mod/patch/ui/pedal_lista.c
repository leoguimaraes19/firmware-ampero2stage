/* Volume de saida (tela 12) e lista de patches (tela 25), V1.7.0. Incluido no fim de pedal.c. NAO TESTADO NO APARELHO.
   A fabrica continua tratando toque, knobs, rolagem e gravacao; aqui so muda a pintura. Ver docs/ui/TELA-LISTA.md. */
#define CB12_FABRICA ((void (*)(GuiMsg *))0x80E55FE1u)
#define AT12_FABRICA ((void (*)(u8 *))0x80E1DB99u)
#define ICONES12     (*(const char *const *const *)0x80E5631Cu)
#define FONTE12(i)   (*(const void *const *)((i) == 2 ? 0x80E56338u : 0x80E56328u))
static const u8 *c12;

static int skin12(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win);
    if (id == 0x809) {
        ui_round(0, 0, w, h, UI_RAIO, C_SURFACE); ui_borda(0, 0, w, h, UI_RAIO, 2, C_EDGE);
        ui_texto(4, h - 46, w - 8, 38, "Volume de saida", F_19, C_PRIMARY, A_CENTRO);
        return 0;
    }
    if (id == 0x80E) { ui_borda(0, 0, w, h, UI_RAIO, 2, C_ACCENT); return 0; }
    if (id >= 0x801 && id <= 0x804) {                                             /* valor em cima, barra embaixo */
        int v = c12 ? (signed char)c12[0x1DC + 2 * (id - 0x801)] : 0, n = v < 0 ? 0 : v > 100 ? 100 : v, alt = h - 48;
        char b[8];
        inteiro(b, v);
        ui_texto(0, 2, w, 34, b, F_28, C_PRIMARY, A_CENTRO);
        ui_round(w / 2 - 13, 42, 26, alt, UI_RAIO, C_SUNK); ui_borda(w / 2 - 13, 42, 26, alt, UI_RAIO, 2, C_EDGE);
        int a = (alt - 8) * n / 100;
        if (a) ui_fill(w / 2 - 9, 42 + alt - 4 - a, 18, a, C_ACCENT);
        return 0;
    }
    GuiRect r = {0, 0, (short)(w - 1), (short)(h - 1)};
    GUI_SetFont(FONTE12(id - 0x805)); GUI_SetTextMode(GUI_TM_TRANS); GUI_SetColor(bgr(C_PRIMARY));
    GUI_DispStringInRect(ICONES12[id - 0x805], &r, GUI_TA_HCENTER | GUI_TA_VCENTER);
    return 0;
}
__attribute__((used)) void meu_cb12(GuiMsg *m) { CB12_FABRICA(m); }
__attribute__((used)) void at12(u8 *c)
{
    int w = *(const int *)(c + 0x1D8);
    if (w) { c12 = c; for (int id = 0x801; id <= 0x80E; id++) if (id < 0x80A || id == 0x80E) poe_skin(WM_GetDialogItem(w, id), skin12); }
    AT12_FABRICA(c);
}

/* ---------- lista de patches: ctx +0x2A0 janela, +0x2C2 gerenciar aberto, +0x2B6 acao (0 mover, 1 trocar, 3 copiado, 5 nada) ---------- */
#define CB25_FABRICA ((void (*)(GuiMsg *))0x80E53AFDu)
#define AT25_FABRICA ((void (*)(u8 *))0x80E18819u)
#define LV_Desenho   FN(0x80E015EA, void, int, int (*)(const int *))
#define TextoCor     FN(0x80E00794, void, int, u32)
#define TextoPoe     FN(0x80E00492, void, int, const char *)
static const u8 *c25;
static u32 r25;

static int linha25(const int *k)
{
    int win = k[0], cmd = k[1], i = k[2], x = k[4], y = k[5], w = k[6] - x + 1, h = k[7] - y + 1;
    if (cmd == 5) { ui_fill(x, y, w, h, C_SURFACE); return 0; }
    if (cmd == 6 || cmd == 14) return 0;
    if (cmd != 0x12) return LB_Padrao(k);
    u16 d[26];                                                 /* +0 foco, +2 escolhido, +4 cursor, +8 copiado, +0xA acao */
    char t[40];
    memset(d, 0, sizeof d); LB_GetData(win, d, 0x34);
    t[0] = 0; LB_Texto(win, i, 0, t, sizeof t);
    int sel = d[1] == i, foco = d[2] == i && (d[0] & 0xFF) == 1;
    ui_fill(x, y, w, h, C_SURFACE);
    if (WM_GetId(win) == 0x821) {                              /* acoes */
        static const char *const PT[5] = {"Mover", "Trocar", "Renomear", "Copiar", "Colar"};
        int nao = (LB_Estado(win, i) & 0xFFFF) == 1 || (i == 4 && (!c25 || *(const u16 *)(c25 + 0x28E) >= 300));   /* nada copiado */
        u32 cor = nao ? C_OFF : sel ? C_ACCENT : C_PRIMARY;
        ui_round(x + 2, y + 4, w - 8, h - 8, UI_RAIO, sel ? C_ACCBG : nao ? C_SUNK : C_RAISED);
        if (foco) ui_borda(x + 2, y + 4, w - 8, h - 8, UI_RAIO, 2, C_ACCENT);
        if (i >= 0 && i < 5) {
            GuiRect r = {(short)(x + 8), (short)y, (short)(x + 54), (short)(y + h - 1)};
            GUI_SetFont(*(const void *const *)((u8 *)d + 0x30)); GUI_SetTextMode(GUI_TM_TRANS); GUI_SetColor(bgr(cor));
            GUI_DispStringInRect((*(const char *const *const *)((u8 *)d + 0x28))[i], &r, GUI_TA_LEFT | GUI_TA_VCENTER);
            ui_texto(x + 58, y, w - 70, h, PT[i], F_19, cor, A_ESQ);
        }
        return 0;
    }
    char n[10];
    int j = 0;
    while (t[j] && t[j] != ' ' && t[j] != ':' && j < 9) { n[j] = t[j]; j++; }
    n[j] = 0;
    while (t[j] == ' ' || t[j] == ':') j++;
    if (sel) ui_round(x + 5, y + 3, w - 10, h - 6, UI_RAIO, C_ACCBG);
    if (foco) ui_borda(x + 5, y + 3, w - 10, h - 6, UI_RAIO, 2, C_ACCENT);
    int acao = d[5] & 0xFF;
    const char *q = sel && acao == 0 ? "Mover" : sel && acao == 1 ? "Trocar" : d[4] == i ? "Copiado" : 0;
    ui_texto(x + 22, y, 104, h, n, F_28, sel ? C_ACCENT : C_QUIET, A_ESQ);
    ui_texto(x + 134, y, w - 150 - (q ? 90 : 0), h, t + j, F_22, C_PRIMARY, A_ESQ);
    if (q) ui_texto(x + w - 110, y, 90, h, q, F_17, C_WARN, A_DIR);
    return 0;
}

static int skin25(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win), ger = c25 && c25[0x2C2] == 1;
    u32 fundo = FN(0x80E00BE0, int, int)(win) == 1 ? C_RAISED : C_SURFACE;
    if (id == 0x802) { ui_fill(0, 0, w, h, C_BG); return 0; }
    if (id == 0x830) { ui_fill(0, 0, w, h, C_BG); ui_round(0, 0, w, h, UI_RAIO, C_SURFACE); ui_borda(0, 0, w, h, UI_RAIO, 2, C_ACCENT); return 0; }
    if (id == 0x834 || id == 0x835) {
        int s = id == 0x835;
        ui_fill(0, 0, w, h, C_SURFACE);
        pilula(0, 8, w, h - 16, s ? "Sim" : "Nao", F_22, s ? C_ACCENT : C_RAISED, s ? C_ONFILL : C_PRIMARY);
        return 0;
    }
    ui_fill(0, 0, w, h, C_BG);
    if (id == 0x810) pilula(0, 14, 68, 50, "<", F_28, fundo, C_ACCENT);
    else pilula(0, 14, w - 4, 50, ger ? "Pronto" : "Gerenciar", F_19, ger ? C_ACCENT : fundo, ger ? C_ONFILL : C_PRIMARY);
    return 0;
}

__attribute__((used)) void meu_cb25(GuiMsg *m)
{
    if (m->id == WM_PAINT) {
        int a = c25 ? *(const short *)(c25 + 0x2B6) : 5;
        ui_fill(0, 0, 800, 480, C_BG);
        ui_texto(104, 14, 540, 50, a == 0 ? "Mover: toque no destino" : a == 1 ? "Trocar: toque no outro patch" : "Patches", F_28,
                 a < 2 ? C_WARN : C_PRIMARY, A_ESQ);
        ui_round(12, 82, 776, 386, UI_RAIO, C_SURFACE);
        return;
    }
    CB25_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) {
        int h = WM_GetDialogItem(m->win, 0x801); if (h) WM_HideWindow(h);
        h = WM_GetDialogItem(m->win, 0x820); if (h) LV_Desenho(h, linha25);
        h = WM_GetDialogItem(m->win, 0x821); if (h) { LV_Desenho(h, linha25); WM_SetWindowPos(h, 613, 85, 172, 295); }
        h = WM_GetDialogItem(m->win, 0x831); if (h) TextoCor(h, bgr(C_WARN));
        h = WM_GetDialogItem(m->win, 0x832); if (h) TextoPoe(h, "Atencao");
        h = WM_GetDialogItem(m->win, 0x833); if (h) TextoPoe(h, "Colar por cima deste patch?");
        c25 = 0; r25 = 0;
    }
}
__attribute__((used)) void at25(u8 *c)
{
    static const u16 IDS[] = {0x810, 0x811, 0x802, 0x830, 0x834, 0x835};
    int w = *(const int *)(c + 0x2A0);
    if (w) {
        c25 = c;
        for (unsigned i = 0; i < sizeof IDS / sizeof *IDS; i++) poe_skin(WM_GetDialogItem(w, IDS[i]), skin25);
        u32 h = mistura(2166136261u, c + 0x2B6, 2);
        if (h != r25) { static const GuiRect R = {90, 0, 660, 78}; r25 = h; WM_InvalidaRet(w, &R); }
    }
    AT25_FABRICA(c);
}
