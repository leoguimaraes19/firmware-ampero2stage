/* MIDI do patch (tela 29) e MIDI de cada footswitch (tela 28, janela por cima), V1.7.0. Incluido no fim de pedal.c.
   NAO TESTADO NO APARELHO. A fabrica continua tratando toque, knobs e gravacao; aqui so muda a pintura. Ver docs/ui/TELA-MIDI.md. */
#define CB28_FABRICA ((void (*)(GuiMsg *))0x80E513C5u)
#define AT28_FABRICA ((void (*)(u8 *))0x80E0F67Du)
#define CB29_FABRICA ((void (*)(GuiMsg *))0x80E54299u)
#define AT29_FABRICA ((void (*)(u8 *))0x80E18C3Du)
#define MidiDoPatch  FN(0x80E00E1A, void, int, u8 *)                   /* (0..5, {canal com sinal, comando, valor}) */
#define PAGINAS28 3

static const u8 *c28, *c29;

static const char *const N_MIDI[3] = {"Canal", "Comando", "Valor"};
static void cartao_midi(int win, int w, int q)
{
    UiParam p;
    le_param_de(win, &p);
    copia(p.rotulo, N_MIDI[q], sizeof p.rotulo);
    p.usado = 1;
    if (p.valor[0] == 'O' && p.valor[1] == 'F') copia(p.valor, "Desl.", sizeof p.valor);
    if (p.valor[0] == 'O' && p.valor[1] == 'm') copia(p.valor, "Todos", sizeof p.valor);
    desenha_cartao(&p, 2, w, C_ACCENT);
}

static int skin29(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win);
    u32 fundo = FN(0x80E00BE0, int, int)(win) == 1 ? C_RAISED : C_SURFACE;
    if (id >= 0x80C) { ui_borda(0, 0, w, h, UI_RAIO, 2, C_ACCENT); return 0; }                 /* 0x80C escolhido, 0x80D foco */
    ui_fill(0, 0, w, h, C_BG);
    if (id == 0x802) { pilula(0, 14, 68, 50, "<", F_28, fundo, C_ACCENT); return 0; }
    if (id >= 0x809) { cartao_midi(win, w, id - 0x809); return 0; }
    u8 d[4] = {0};
    char t[3][8] = {"Desl.", "PC", ""}, m[] = "MIDI 1";
    MidiDoPatch(id - 0x803, d);
    int canal = (signed char)d[0] + 1;
    if (canal == 17) copia(t[0], "Todos", 8); else if (canal) inteiro(t[0], canal);
    if (d[1] < 128) { copia(t[1], "CC ", 8); inteiro(t[1] + 3, d[1]); }
    inteiro(t[2], d[2]);
    m[5] = (char)('1' + id - 0x803);
    ui_round(4, 4, w - 8, h - 8, UI_RAIO, fundo);
    ui_texto(18, 12, 150, 36, m, F_22, canal ? C_ACCENT : C_SECOND, A_ESQ);
    if (canal) GUI_SetColor(bgr(C_ACCENT)), GUI_AA_FillCircle(w - 24, 30, 5);
    for (int i = 0; i < 3; i++) {
        int x = 18 + i * 78;
        ui_texto(x, 56, 74, 18, N_MIDI[i], F_14, C_QUIET, A_ESQ);
        ui_texto(x, 74, 74, 36, t[i], F_22, canal ? C_PRIMARY : C_QUIET, A_ESQ);
    }
    return 0;
}
__attribute__((used)) void meu_cb29(GuiMsg *m)
{
    if (m->id == WM_PAINT) {
        ui_fill(0, 0, 800, 480, C_BG);
        ui_texto(104, 14, 600, 50, "MIDI do patch", F_28, C_PRIMARY, A_ESQ);
        return;
    }
    CB29_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) c29 = 0;
}
__attribute__((used)) void at29(u8 *c)
{
    int w = *(const int *)(c + 0x2A0);
    if (w) {
        if (c29 != c) { c29 = c; WM_InvalidateWindow(w); }
        int h = WM_GetDialogItem(w, 0x801); if (h && WM_IsVisible(h)) WM_HideWindow(h);
        for (int id = 0x802; id <= 0x80D; id++) poe_skin(WM_GetDialogItem(w, id), skin29);
    }
    AT29_FABRICA(c);
}

static int skin28(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win);
    if (id == 0x801) return 0;                                 /* fundo de fabrica: o nosso sai no WM_PAINT */
    if (id == 0x808) { ui_borda(0, 0, w, h, UI_RAIO, 2, C_ACCENT); return 0; }
    ui_fill(0, 0, w, h, C_BG);
    u32 fundo = FN(0x80E00BE0, int, int)(win) == 1 ? C_RAISED : C_SURFACE;
    if (id == 0x802) {
        char m[] = "Mensagem 1 de 3";
        m[9] = (char)('1' + (c28 ? c28[0x1FD] : 0));
        ui_texto(24, 0, 300, h - 6, "MIDI deste footswitch", F_22, C_PRIMARY, A_ESQ);
        ui_texto(330, 0, 200, h - 6, m, F_19, C_SECOND, A_ESQ);
        pilula(668, 0, 112, h - 8, "Fechar", F_19, fundo, C_PRIMARY);
    } else if (id <= 0x804) {
        int ativo = c28 && (id == 0x803 ? c28[0x1FD] > 0 : c28[0x1FD] < PAGINAS28 - 1);
        pilula(4, 10, w - 8, 90, id == 0x803 ? "<" : ">", F_28, ativo ? fundo : C_SUNK, ativo ? C_ACCENT : C_OFF);
    } else cartao_midi(win, w, id - 0x805);
    return 0;
}
__attribute__((used)) void meu_cb28(GuiMsg *m)
{
    if (m->id == WM_PAINT) { ui_fill(0, 316, 800, 164, C_BG); ui_fill(0, 316, 800, 2, C_EDGE); return; }
    CB28_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) c28 = 0;
}
__attribute__((used)) void at28(u8 *c)
{
    static u8 pag;
    int w = *(const int *)(c + 0x1F8);
    if (w) {
        if (c28 != c) { c28 = c; WM_InvalidateWindow(w); }
        for (int id = 0x801; id <= 0x808; id++) poe_skin(WM_GetDialogItem(w, id), skin28);
        if (pag != c[0x1FD]) { pag = c[0x1FD]; for (int id = 0x802; id <= 0x804; id++) WM_InvalidateWindow(WM_GetDialogItem(w, id)); }
    }
    AT28_FABRICA(c);
}
