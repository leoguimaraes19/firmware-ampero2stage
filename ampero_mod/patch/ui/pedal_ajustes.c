/* Ajustes do patch (tela 4), parametro de cada knob (tela 6) e pedal de expressao (tela 7), V1.7.0.
   Incluido no fim de pedal.c. NAO TESTADO NO APARELHO. A fabrica continua tratando toque, knobs, rolagem e gravacao;
   aqui so muda a pintura. Ver docs/ui/TELA-AJUSTES.md. */
#define CB4_FABRICA ((void (*)(GuiMsg *))0x80E4E30Du)
#define AT4_FABRICA ((void (*)(u8 *))0x80E190D1u)
#define CB6_FABRICA ((void (*)(GuiMsg *))0x80E4E8C9u)
#define AT6_FABRICA ((void (*)(u8 *))0x80E1A109u)
#define CB7_FABRICA ((void (*)(GuiMsg *))0x80E49DC5u)
#define AT7_FABRICA ((void (*)(u8 *))0x80E0D5D9u)

static const char *pt(const char *t, const char *const (*T)[2], int n)
{
    for (int i = 0; i < n; i++) {
        int k = 0;
        while (t[k] && t[k] == T[i][0][k]) k++;
        if (t[k] == T[i][0][k]) return T[i][1];
    }
    return t;
}

/* ---------- tela 4 ---------- */
static const u8 *c4;
static void desenho4(int id, int cx, int cy)
{
    if (id == 0x802) {                                         /* footswitch */
        GUI_SetPenSize(4); GUI_SetColor(bgr(C_PRIMARY)); GUI_AA_DrawArc(cx, cy, 34, 34, 0, 360); GUI_SetPenSize(1);
        GUI_AA_FillCircle(cx, cy, 20);
    } else if (id == 0x803) ui_knob(cx, cy + 4, 36, 700, C_ACCENT);
    else if (id == 0x80A) {                                    /* tomada MIDI */
        static const signed char P5[5][2] = {{-20, 2}, {-14, -13}, {0, -19}, {14, -13}, {20, 2}};
        GUI_SetPenSize(4); GUI_SetColor(bgr(C_PRIMARY)); GUI_AA_DrawArc(cx, cy, 34, 34, 0, 360); GUI_SetPenSize(1);
        for (int i = 0; i < 5; i++) GUI_AA_FillCircle(cx + P5[i][0], cy + P5[i][1], 4);
        ui_fill(cx - 6, cy + 24, 13, 7, C_PRIMARY);
    } else {                                                   /* pedal de expressao com o numero */
        static const GuiPoint pe[4] = {{-62, 14}, {22, -26}, {28, -14}, {-56, 26}};
        char n[2] = {(char)('1' + id - 0x804), 0};
        GUI_SetColor(bgr(C_PRIMARY)); GUI_FillPolygon(pe, 4, cx, cy);
        ui_fill(cx - 62, cy + 30, 92, 6, C_PRIMARY);
        ui_texto(cx + 34, cy - 30, 40, 66, n, F_46, C_ACCENT, A_CENTRO);
    }
}
static int skin4(const int *k)
{
    static const char *const N[3] = {"Pedal EXP 1", "Pedal EXP 2", "Pedal EXP 3"};
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win);
    u32 fundo = FN(0x80E00BE0, int, int)(win) == 1 ? C_RAISED : C_SURFACE;
    if (id == 0x807) { ui_borda(0, 0, w, h, UI_RAIO, 2, C_ACCENT); return 0; }                             /* foco */
    ui_fill(0, 0, w, h, C_BG);
    if (id == 0x801) { pilula(0, 14, 68, 50, "<", F_28, fundo, C_ACCENT); return 0; }
    ui_round(4, 4, w - 8, h - 8, UI_RAIO, fundo);
    desenho4(id, w / 2, 70);
    ui_texto(8, h - 56, w - 16, 40, id == 0x802 ? "Footswitches" : id == 0x803 ? "Knobs" : id == 0x80A ? "MIDI do patch" : N[id - 0x804],
             F_22, C_PRIMARY, A_CENTRO);
    return 0;
}
__attribute__((used)) void meu_cb4(GuiMsg *m)
{
    if (m->id == WM_PAINT) {
        ui_fill(0, 0, 800, 480, C_BG);
        ui_texto(104, 14, 400, 50, "Ajustes do patch", F_28, C_PRIMARY, A_ESQ);
        if (c4) ui_texto(560, 9, 220, 54, PresetTexto(*(const short *)(c4 + 0x2A4)), F_34, C_ACCENT, A_DIR);
        return;
    }
    CB4_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) c4 = 0;
}
__attribute__((used)) void at4(u8 *c)
{
    static short antes;
    int w = *(const int *)(c + 0x2A0);
    if (!w) { AT4_FABRICA(c); return; }                        /* a nossa pintura entra antes: a fabrica ja desenha a tela no fim da atualiza */
    if (!c4 || antes != *(short *)(c + 0x2A4)) { antes = *(short *)(c + 0x2A4); c4 = c; WM_InvalidateWindow(w); }
    for (int id = 0x808; id <= 0x809; id++) { int h = WM_GetDialogItem(w, id); if (h && WM_IsVisible(h)) WM_HideWindow(h); }
    for (int id = 0x801; id <= 0x80A; id++) if (id < 0x808 || id == 0x80A) poe_skin(WM_GetDialogItem(w, id), skin4);
    AT4_FABRICA(c);
}

/* ---------- telas 6 e 7: as mesmas tres listas (0x810 knob/alvo, 0x811 bloco, 0x812 parametro) ---------- */
static const u8 *c67;
static int linha67(const int *k)
{
    static const char *const T[][2] = {{"Para1", "Knob 1"}, {"Para2", "Knob 2"}, {"Para3", "Knob 3"}, {"Target 1", "Alvo 1"},
        {"Target 2", "Alvo 2"}, {"Target 3", "Alvo 3"}, {"Target 4", "Alvo 4"}, {"None", "Nenhum"}, {"Patch Volume", "Volume do patch"},
        {"Patch Tempo", "BPM do patch"}, {"Input Level A", "Nivel da entrada A"}, {"Input Level B", "Nivel da entrada B"}};
    static u32 dado[0x13C / 4];                                /* 0x811: +0x20 cores, +0x64 icones, +0xA8 rotulos, +0xEC posicao */
    int win = k[0], cmd = k[1], i = k[2], x = k[4], y = k[5], w = k[6] - x + 1, h = k[7] - y + 1, blocos = WM_GetId(win) == 0x811;
    if (cmd == 5) { ui_fill(x, y, w, h, C_SURFACE); return 0; }
    if (cmd == 6 || cmd == 14) return 0;
    if (cmd != 0x12) return LB_Padrao(k);
    const u16 *d = (const u16 *)dado;                          /* +0 foco, +2 escolhido, +4 cursor */
    char t[40];
    memset(dado, 0, sizeof dado); LB_GetData(win, dado, blocos ? 0x13C : 0x24);
    t[0] = 0; LB_Texto(win, i, 0, t, sizeof t);
    ui_fill(x, y, w, h, C_SURFACE);
    if (!t[0] || (t[0] == ' ' && !t[1])) return 0;             /* linha de enchimento */
    int sel = d[1] == i, x0 = x + 18, pos = blocos && i < 17 ? (int)dado[0xEC / 4 + i] : -1;
    u32 cor = C_ACCENT, fundo = C_ACCBG;
    UiSlot s;
    int c = pos >= 0 && pos < 12 ? le_slot(SlotDaPos(pos), &s) : -1;
    if (c >= 0) { cor = cor_cat(c); fundo = fundo_cat(c); }
    if (sel) ui_round(x + 3, y + 2, w - 6, h - 4, UI_RAIO, fundo);
    if (d[2] == i && (d[0] & 0xFF) == 1) ui_borda(x + 3, y + 2, w - 6, h - 4, UI_RAIO, 2, C_ACCENT);
    if (pos >= 0 && pos < 12) {
        char r[3] = {(char)((const char *)dado)[0xA8 + 4 * i], (char)((const char *)dado)[0xA9 + 4 * i], 0};
        ui_texto(x + 12, y, 34, h, r, F_19, sel ? cor : C_QUIET, A_ESQ);
        ui_bloco(c, x + 50, y + h / 2 - 18, 36, 1, 0);
        x0 = x + 98;
    }
    ui_texto(x0, y, x + w - 8 - x0, h, pt(t, T, sizeof T / sizeof T[0]), F_22, sel ? cor : C_PRIMARY, A_ESQ);
    return 0;
}

static int skin67(const int *k)
{
    static const char *const T[][2] = {{"MIN", "Minimo"}, {"MAX", "Maximo"}, {"CURVE", "Curva"}, {"Auto-OFF", "Auto-desligar"},
        {"OFF Time", "Tempo"}, {"Line", "Linear"}, {"None", "Nenhum"}};
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win);
    if (id == 0x802) { ui_borda(0, 0, w, h, UI_RAIO, c67 && c67[0x2A8] ? 4 : 2, C_ACCENT); return 0; }     /* foco; grosso = editando */
    ui_fill(0, 0, w, h, C_BG);
    u32 fundo = FN(0x80E00BE0, int, int)(win) == 1 ? C_RAISED : C_SURFACE;
    if (id == 0x801) { pilula(0, 14, 68, 50, "<", F_28, fundo, C_ACCENT); return 0; }
    if (id >= 0x813) {                                         /* +2FA pagina, +2FB paginas */
        int ativo = c67 && c67[0x2FB] == 2 && c67[0x2FA] == (id == 0x813);
        pilula(2, 5, w - 4, 90, id == 0x813 ? "<" : ">", F_28, ativo ? fundo : C_SUNK, ativo ? C_ACCENT : C_OFF);
        return 0;
    }
    UiParam p;
    le_param_de(win, &p);
    if (p.rotulo[0] == ' ') p.usado = 0;
    copia(p.rotulo, pt(p.rotulo, T, sizeof T / sizeof T[0]), sizeof p.rotulo);
    copia(p.valor, pt(p.valor, T, sizeof T / sizeof T[0]), sizeof p.valor);
    desenha_cartao(&p, 2, w, C_ACCENT);
    return 0;
}
static void pinta67(const char *titulo, int alt)
{
    ui_fill(0, 0, 800, 480, C_BG);
    ui_texto(104, 14, 600, 50, titulo, F_28, C_PRIMARY, A_ESQ);
    ui_round(12, 82, 152, alt, UI_RAIO, C_SURFACE);
    ui_round(172, 82, 408, alt, UI_RAIO, C_SURFACE);
    ui_round(588, 82, 204, alt, UI_RAIO, C_SURFACE);
}
static void prepara67(int w, u8 *c)
{
    if (c67 != c) { c67 = c; WM_InvalidateWindow(w); }
    int h = WM_GetDialogItem(w, 0x820); if (h && WM_IsVisible(h)) WM_HideWindow(h);
    for (int id = 0x801; id <= 0x814; id++) if (id <= 0x806 || id >= 0x813) poe_skin(WM_GetDialogItem(w, id), skin67);
}
static void listas67(int w)
{
    c67 = 0;
    for (int id = 0x810; id <= 0x812; id++) { int h = WM_GetDialogItem(w, id); if (h) LV_Desenho(h, linha67); }
}
__attribute__((used)) void meu_cb6(GuiMsg *m)
{
    if (m->id == WM_PAINT) { pinta67("Parametro dos knobs", 386); return; }
    CB6_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) listas67(m->win);
}
__attribute__((used)) void at6(u8 *c)
{
    int w = *(const int *)(c + 0x2A0);
    if (w) prepara67(w, c);
    AT6_FABRICA(c);
}
__attribute__((used)) void meu_cb7(GuiMsg *m)
{
    if (m->id == WM_PAINT) {
        char t[] = "Pedal de expressao 1";
        if (c67) t[sizeof t - 2] = (char)('1' + c67[0x2C4]);
        pinta67(t, 286);
        return;
    }
    CB7_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) listas67(m->win);
}
__attribute__((used)) void at7(u8 *c)
{
    static u32 pag;
    int w = *(const int *)(c + 0x2A0);
    if (w) prepara67(w, c);
    AT7_FABRICA(c);
    u32 q = c[0x2FA] | (u32)c[0x2FB] << 8;
    if (w && q != pag) { pag = q; WM_InvalidateWindow(WM_GetDialogItem(w, 0x813)); WM_InvalidateWindow(WM_GetDialogItem(w, 0x814)); }
}
