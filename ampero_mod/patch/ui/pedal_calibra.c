/* Calibrar pedal de expressao (tela 8) e buscar aparelhos Bluetooth (tela 21), V1.7.0. Incluido no fim de pedal.c.
   NAO TESTADO NO APARELHO. A fabrica continua medindo, gravando e conectando; aqui so muda a pintura. Ver docs/ui/TELA-CALIBRA.md. */
#define CB8_FABRICA  ((void (*)(GuiMsg *))0x80E49B41u)
#define AT8_FABRICA  ((void (*)(u8 *))0x80E0C7A5u)
#define CB21_FABRICA ((void (*)(GuiMsg *))0x80E46A3Du)
#define AT21_FABRICA ((void (*)(u8 *))0x80E06CDDu)
#define LinhaEstado  FN(0x80E01306, int, int, int)                     /* (lista, linha): 0 nada, 1 conectando, 2 conectado */

static const u8 *c8, *c21;
static u8 etapa8 = 0xFF;                                       /* 0 levantar, 1 abaixar, 2 pronto, 3 falhou */

static void esconde8(int w, int id) { int h = WM_GetDialogItem(w, id); if (h && WM_IsVisible(h)) WM_HideWindow(h); }

static int skin8(const int *k)
{
    static const GuiPoint alto[4] = {{24, 66}, {214, 10}, {218, 24}, {28, 80}}, baixo[4] = {{24, 66}, {220, 58}, {220, 72}, {24, 80}};
    static const GuiPoint sobe[3] = {{252, 14}, {236, 44}, {268, 44}}, desce[3] = {{252, 78}, {236, 48}, {268, 48}};
    static const GuiPoint v1[4] = {{-16, 0}, {-10, -6}, {-2, 4}, {-6, 12}}, v2[4] = {{-6, 12}, {-8, 2}, {12, -14}, {18, -8}};
    static const GuiPoint x1[4] = {{-14, -9}, {-9, -14}, {14, 9}, {9, 14}}, x2[4] = {{9, -14}, {14, -9}, {-9, 14}, {-14, 9}};
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win), e = c8 ? c8[0x2A8] : 0;
    u32 fundo = FN(0x80E00BE0, int, int)(win) == 1 ? C_RAISED : C_SURFACE;
    if (id == 0x813) { ui_borda(0, 0, w, h, UI_RAIO, 2, C_ACCENT); return 0; }
    ui_fill(0, 0, w, h, C_BG);
    if (id == 0x810) { pilula(0, 14, 68, 50, "<", F_28, fundo, C_ACCENT); return 0; }
    if (id == 0x811) {
        pilula(2, 10, w - 6, 50, e == 2 ? "Concluir" : e == 3 ? "Repetir" : "Proximo", F_19, fundo == C_RAISED ? C_RAISED : C_ACCENT,
               fundo == C_RAISED ? C_PRIMARY : C_ONFILL);
        return 0;
    }
    GUI_SetColor(bgr(e == 3 ? C_QUIET : C_PRIMARY)); GUI_FillPolygon(e ? baixo : alto, 4, 0, 0);
    ui_round(16, 94, 212, 46, UI_RAIO, C_RAISED);
    GUI_SetColor(bgr(C_RAISED)); GUI_AA_FillCircle(80, 86, 16);
    if (e < 2) { GUI_SetColor(bgr(C_ACCENT)); GUI_FillPolygon(e ? desce : sobe, 3, 0, 0); ui_fill(248, e ? 18 : 44, 9, 32, C_ACCENT); }
    else {
        GUI_SetColor(bgr(e == 2 ? C_ACCENT : C_CLIP)); GUI_AA_FillCircle(252, 74, 32);
        GUI_SetColor(bgr(e == 2 ? C_ONFILL : C_PRIMARY));
        GUI_FillPolygon(e == 2 ? v1 : x1, 4, 252, 74); GUI_FillPolygon(e == 2 ? v2 : x2, 4, 252, 74);
    }
    return 0;
}
static void veste8(int w)
{
    esconde8(w, 0x801); esconde8(w, 0x802);
    for (int id = 0x810; id <= 0x813; id++) poe_skin(WM_GetDialogItem(w, id), skin8);
}
__attribute__((used)) void meu_cb8(GuiMsg *m)
{
    if (m->id == WM_PAINT) {
        static const char *const T[4] = {"Levante o pedal ate o fim", "Pise ate o fim", "Pedal calibrado", "Nao deu certo"};
        static const char *const D[4] = {"Calcanhar para baixo. Toque em Proximo.", "Ponta do pe para baixo. Toque em Proximo.",
                                         "O curso inteiro do pedal foi medido.", "O pedal se moveu pouco. Toque em Repetir."};
        int e = c8 ? c8[0x2A8] & 3 : 0;
        ui_fill(0, 0, 800, 480, C_BG);
        ui_texto(104, 14, 420, 50, c8 && c8[0x2AA] ? "Calibrar pedal EXP 2" : "Calibrar pedal EXP 1", F_28, C_PRIMARY, A_ESQ);
        if (e < 2) ui_texto(530, 14, 136, 50, e ? "Passo 2 de 2" : "Passo 1 de 2", F_19, C_SECOND, A_DIR);
        ui_texto(40, 344, 720, 46, T[e], F_28, e == 2 ? C_ACCENT : e == 3 ? C_CLIP : C_PRIMARY, A_CENTRO);
        ui_texto(40, 392, 720, 34, D[e], F_19, C_SECOND, A_CENTRO);
        return;
    }
    CB8_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) { c8 = 0; etapa8 = 0xFF; veste8(m->win); }   /* a criacao ja desenha: vestir antes */
}
__attribute__((used)) void at8(u8 *c)
{
    int w = *(const int *)(c + 0x2A0);
    if (w) {
        c8 = c;
        veste8(w);
        if (etapa8 != c[0x2A8]) { etapa8 = c[0x2A8]; WM_InvalidateWindow(w); }
    }
    AT8_FABRICA(c);
    if (w && etapa8 != c[0x2A8]) {                             /* a medida pode falhar dentro da propria atualiza */
        for (int id = 0x811; id <= 0x812; id++) WM_InvalidateWindow(WM_GetDialogItem(w, id));
    }
}

/* ---------- tela 21 ---------- */
static int linha21(const int *k)
{
    static u32 dado[0x24 / 4];
    int win = k[0], cmd = k[1], i = k[2], x = k[4], y = k[5], w = k[6] - x + 1, h = k[7] - y + 1;
    if (cmd == 5) { ui_fill(x, y, w, h, C_SURFACE); return 0; }
    if (cmd == 6 || cmd == 14) return 0;
    if (cmd != 0x12) return LB_Padrao(k);
    const u16 *d = (const u16 *)dado;
    char t[40];
    LB_GetData(win, dado, sizeof dado);
    t[0] = 0; LB_Texto(win, i, 0, t, sizeof t);
    ui_fill(x, y, w, h, C_SURFACE);
    if (!t[0] || (t[0] == ' ' && !t[1]) || !c21 || i >= c21[0x2AF]) return 0;
    int e = LinhaEstado(win, i);
    if (e == 2) ui_round(x + 4, y + 2, w - 8, h - 4, UI_RAIO, C_ACCBG);
    if (d[2] == i && (d[0] & 0xFF) == 1) ui_borda(x + 4, y + 2, w - 8, h - 4, UI_RAIO, 2, C_ACCENT);
    ui_texto(x + 22, y, w - 300, h, t, F_22, e ? C_ACCENT : C_PRIMARY, A_ESQ);
    if (e) ui_texto(x + w - 270, y, 190, h, e == 2 ? "Conectado" : "Conectando...", F_19, e == 2 ? C_ACCENT : C_SECOND, A_DIR);
    if (e == 2) {                                              /* lixeira de fabrica: a fabrica trata o toque nela (x 711..784) */
        GUI_SetFont(*(const void *const *)0x80E40CACu); GUI_SetColor(bgr(C_CLIP)); GUI_SetTextMode(2);
        GUI_DispStringAt((const char *)0x80E40CB0u, x + w - 61, y + (h - GUI_GetFontSizeY()) / 2);
    }
    return 0;
}
static int skin21(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win), ap = FN(0x80E00BE0, int, int)(win) == 1;
    if (id == 0x805) {
        ui_round(0, 0, w, h, UI_RAIO, C_RAISED); ui_borda(0, 0, w, h, UI_RAIO, 2, C_EDGE);
        ui_texto(20, 20, w - 40, 50, "Desconectar o aparelho atual?", F_22, C_PRIMARY, A_CENTRO);
        return 0;
    }
    ui_fill(0, 0, w, h, id >= 0x806 ? C_RAISED : C_BG);
    if (id == 0x801) pilula(0, 14, 68, 50, "<", F_28, ap ? C_RAISED : C_SURFACE, C_ACCENT);
    else if (id == 0x802) pilula(0, 14, w, 50, "Buscar", F_17, ap ? C_RAISED : C_SURFACE, C_ACCENT);
    else if (id == 0x806) pilula(0, 4, w, h - 8, "Sim", F_22, ap ? C_EDGE : C_ACCENT, ap ? C_PRIMARY : C_ONFILL);
    else pilula(0, 4, w, h - 8, "Nao", F_22, ap ? C_EDGE : C_SURFACE, C_PRIMARY);
    return 0;
}
static void veste21(int w)
{
    esconde8(w, 0x810); esconde8(w, 0x812);
    for (int id = 0x801; id <= 0x807; id++) if (id < 0x803 || id > 0x804) poe_skin(WM_GetDialogItem(w, id), skin21);
}
__attribute__((used)) void meu_cb21(GuiMsg *m)
{
    if (m->id == WM_PAINT) {
        char t[24] = "Nenhum aparelho ainda";
        int n = c21 ? c21[0x2AF] : 0;
        ui_fill(0, 0, 800, 480, C_BG);
        ui_texto(104, 14, 340, 50, "Buscar Bluetooth", F_28, C_PRIMARY, A_ESQ);
        if (n) { inteiro(t, n); int i = 0; while (t[i]) i++; copia(t + i, n > 1 ? " aparelhos" : " aparelho", (int)sizeof t - i); }
        ui_texto(450, 14, 246, 50, t, F_19, C_SECOND, A_DIR);
        ui_round(10, 82, 780, 384, UI_RAIO, C_SURFACE);
        return;
    }
    CB21_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) {
        int h = WM_GetDialogItem(m->win, 0x820);
        c21 = 0;
        if (h) { LV_Desenho(h, linha21); WM_HideWindow(h); }        /* sem linhas ela sai preta no 1o desenho: volta na atualiza */
        veste21(m->win);
    }
}
__attribute__((used)) void at21(u8 *c)
{
    static u8 n;
    int w = *(const int *)(c + 0x2A0);
    if (w) {
        veste21(w);
        int l = WM_GetDialogItem(w, 0x820);
        if (l && !WM_IsVisible(l)) FN(0x80E00046, void, int)(l);
        if (c21 != c) { c21 = c; WM_InvalidateWindow(w); }
    }
    AT21_FABRICA(c);
    if (w && n != c[0x2AF]) { n = c[0x2AF]; WM_InvalidateWindow(w); }
}
