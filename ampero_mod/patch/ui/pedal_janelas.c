/* Janelas por cima (tela 11: BPM, cena, salvar, modelo; menu de toque longo e volume), V1.7.0. Incluido no fim de pedal.c.
   NAO TESTADO NO APARELHO. A fabrica continua tratando toque, foco e gravacao; aqui so muda a pintura e a posicao.
   ctx+0x215: 0 BPM, 1 cena, 2 salvar, 3 modelo; +0x218: widget em foco; +0x220: grupo do modelo. Ver docs/ui/TELA-JANELAS.md. */
#define CB11_FABRICA ((void (*)(GuiMsg *))0x80E46E65u)
#define AT11_FABRICA ((void (*)(u8 *))0x80E07179u)
#define ItemTexto    FN(0x80E01586, void, int, int, char *, int)
#define ListaDesenho FN(0x80E01644, void, int, int (*)(const int *))
#define ListaDados   FN(0x80E00424, int, int, void *, int)             /* nao e a dos botoes (GetUserData) */
#define ItemPadrao   FN(0x80E0157C, int, const int *)
#define TemCopia     FN(0x80E001B8, int, void)
#define ICONES_LISTA ((const char *const *)0x81192430u)               /* 5 roteamentos, 5 acoes */
#define FONTE_LISTA  ((const void *)0x811493B0u)

/* item das listas: dados do widget = {tipo, em foco, grupo em foco, ?, sem icone, posicao vazia} */
static int item_lista(const int *k)
{
    int win = k[0], cmd = k[1], i = k[2];
    if (cmd == 0x1A) return 214;
    if (cmd == 0x1B) return 62;
    if (cmd != 1) return ItemPadrao(k);
    int x = k[4], y = k[5];
    u8 d[8];
    char t[40];
    memset(d, 0, sizeof d); memset(t, 0, sizeof t);
    ListaDados(win, d, 6);
    static const char *const PT[4][5] = {{"De fabrica", "Meus modelos"}, {0}, {"Salvar patch", "Salvar modelo"},
                                         {"Mover", "Trocar", "Copiar", "Colar", "Apagar"}};
    const char *pt = d[0] < 4 && i >= 0 && i < 5 ? PT[d[0]][i] : 0;
    if (!pt) { ItemTexto(win, i, t, sizeof t - 1); pt = t; }
    int foco = d[1] == i, ativo = 1;
    if (d[0] == 3) ativo = d[5] == 1 ? i == 3 && TemCopia() == 1 : i != 3 || TemCopia() != 0;
    u32 cor = !ativo ? C_OFF : foco ? C_ACCENT : d[0] == 3 && i == 4 ? C_CLIP : C_PRIMARY;
    ui_fill(x, y, 214, 62, C_SURFACE);
    if (foco) ui_round(x + 5, y + 5, 204, 52, UI_RAIO, C_ACCBG);
    int ic = d[0] == 3 ? 5 + i : d[0] == 1 && !d[4] ? i : -1, tx = x + 18;
    if (ic >= 0 && ic < 10) {
        GUI_SetFont(FONTE_LISTA); GUI_SetColor(bgr(cor)); GUI_SetTextMode(2);
        GUI_DispStringAt(ICONES_LISTA[ic], x + 14, y);
        tx = x + 72;
    }
    ui_texto(tx, y, x + 206 - tx, 60, pt, F_22, cor, A_ESQ);
    return 0;
}

static const u8 *c11;
static int skin11(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win);
    u32 fundo = FN(0x80E00BE0, int, int)(win) == 1 ? C_EDGE : C_RAISED;
    char b[8];
    if (id == 0x812 || id == 0x820 || id == 0x824) return 0;
    if (id == 0x811) { ui_borda(0, 0, w, h, UI_RAIO + 2, 2, C_ACCENT); return 0; }        /* foco do knob Menu */
    if (id == 0x801 || id == 0x814 || id == 0x822 || id == 0x826 || id == 0x827) {
        ui_round(0, 0, w, h, UI_RAIO, C_SURFACE); ui_borda(0, 0, w, h, UI_RAIO, 2, C_EDGE);
        if (id == 0x801) ui_texto(16, 14, 130, 44, "BPM (40-300)", F_17, C_SECOND, A_ESQ);
        return 0;
    }
    if (id == 0x802) { ui_round(0, 0, w, h, UI_RAIO, C_SUNK); ui_borda(0, 0, w, h, UI_RAIO, 2, C_ACCENT); return 0; }
    if (id == 0x813) { inteiro(b, Cena() + 1); pilula(0, 12, w, 48, b, F_28, C_SCENE, C_ONFILL); return 0; }
    if (id == 0x821) { ui_round(0, 12, w, 48, UI_RAIO, C_ACCENT); ui_disquete(w / 2, 36, C_ONFILL); return 0; }
    if (id == 0x825) { pilula(0, 12, w, 48, "MOD", F_14, C_ACCENT, C_ONFILL); return 0; }
    if (id >= 0x815 && id <= 0x819) {
        int i = id - 0x815, s = Cena() == i;
        inteiro(b, i + 1); pilula(0, 0, w, h, b, F_28, s ? C_SCENE : fundo, s ? C_ONFILL : C_PRIMARY);
        return 0;
    }
    if (id == 0x80E || id == 0x80F) {
        int ok = id == 0x80F;
        pilula(0, 0, w, h, ok ? "OK" : "Cancelar", F_22, ok ? C_ACCENT : fundo, ok ? C_ONFILL : C_PRIMARY);
        return 0;
    }
    ui_round(0, 0, w, h, UI_RAIO, fundo);
    if (id == 0x80D) {                                                             /* apagar */
        GuiPoint t[3] = {{-12, 0}, {4, -12}, {4, 12}};
        GUI_SetColor(bgr(C_PRIMARY)); GUI_FillPolygon(t, 3, w / 2 - 4, h / 2); ui_fill(w / 2, h / 2 - 3, 18, 6, C_PRIMARY);
    } else { inteiro(b, id == 0x80C ? 0 : id - 0x802); ui_texto(0, 0, w, h - 2, b, F_28, C_PRIMARY, A_CENTRO); }
    return 0;
}

__attribute__((used)) void meu_cb11(GuiMsg *m)
{
    if (m->id == WM_INIT_DIALOG) {                       /* antes da fabrica: ela posiciona o foco e o recorte por estas medidas */
        static const short POS[][5] = {{0x801,400,78,300,392},{0x802,554,92,130,48},{0x810,562,99,114,34},
            {0x80E,414,404,132,54},{0x80F,554,404,132,54},
            {0x813,TB_CENA,0,42,60},{0x814,378,74,404,88},{0x821,TB_SALVAR,0,42,60},{0x822,560,74,222,134},{0x823,564,78,214,126},
            {0x825,TB_BAT,0,42,60},{0x826,560,74,222,134},{0x828,564,78,214,126},{0x827,334,74,222,320},{0x829,338,78,214,312}};
        for (unsigned i = 0; i < sizeof POS / sizeof *POS; i++) {
            int h = WM_GetDialogItem(m->win, POS[i][0]);
            if (h) WM_SetWindowPos(h, POS[i][1], POS[i][2], POS[i][3], POS[i][4]);
        }
        for (int i = 0; i < 11; i++) {                   /* 1..9, 0, apagar */
            int n = i == 9 ? 10 : i == 10 ? 11 : i, h = WM_GetDialogItem(m->win, 0x803 + i);
            if (h) WM_SetWindowPos(h, 414 + n % 3 * 92, 150 + n / 3 * 62, 88, 56);
        }
        for (int i = 0; i < 5; i++) {
            int h = WM_GetDialogItem(m->win, 0x815 + i);
            if (h) WM_SetWindowPos(h, 388 + i * 78, 86, 72, 64);
        }
    }
    CB11_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) {
        int h = WM_GetDialogItem(m->win, 0x810);
        if (h) { CampoFundo(h, 0, bgr(C_SUNK)); CampoCor(h, 0, bgr(C_PRIMARY)); }
        for (int i = 0; i < 3; i++) { h = WM_GetDialogItem(m->win, i ? 0x827 + i : 0x823); if (h) ListaDesenho(h, item_lista); }
    }
}

__attribute__((used)) void at11(u8 *c)
{
    int w = *(const int *)(c + 0x210);
    if (w) {
        c11 = c;
        for (int id = 0x801; id <= 0x827; id++) if (id != 0x810 && id != 0x823 && (id < 0x81A || id > 0x81F)) poe_skin(WM_GetDialogItem(w, id), skin11);
    }
    AT11_FABRICA(c);
}

/* janela de volume do patch (telas 2 e 3) e moldura do menu de toque longo */
static int skin_volume(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win), v = VolumePatch();
    char b[8];
    ui_round(0, 0, w, h, UI_RAIO, C_SURFACE); ui_borda(0, 0, w, h, UI_RAIO, 2, C_EDGE);
    ui_texto(14, 0, 70, h - 2, "Volume", F_17, C_SECOND, A_ESQ);
    if (v < 0) v = 0;
    if (v > 100) v = 100;
    int l = w - 160;
    ui_round(88, h / 2 - 6, l, 12, 6, C_RAISED);
    if (v) ui_round(88, h / 2 - 6, l * v / 100 < 12 ? 12 : l * v / 100, 12, 6, C_ACCENT);
    inteiro(b, VolumePatch()); ui_texto(w - 66, 0, 54, h - 2, b, F_28, C_PRIMARY, A_DIR);
    return 0;
}
static int skin_moldura(const int *k)
{
    if (k[1] == 5 || k[1] == 6) return 0;
    if (k[1] != 0x12) return SkinPadrao(k);
    int w = WM_GetWindowSizeX(k[0]), h = WM_GetWindowSizeY(k[0]);
    ui_round(0, 0, w, h, UI_RAIO, C_SURFACE); ui_borda(0, 0, w, h, UI_RAIO, 2, C_EDGE);
    return 0;
}
