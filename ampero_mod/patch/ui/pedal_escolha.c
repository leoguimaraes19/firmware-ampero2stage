/* Tela 13 (MODULE/FX SELECT) nova, V1.7.0. Incluido no fim de pedal.c. NAO TESTADO NO APARELHO.
   Esquerda: icone + sigla da categoria; direita larga, para os nomes dos efeitos. No alto, o uso do DSP.
   As tres listas continuam sendo as LISTBOX de fabrica (toque, rolagem e knob); so o desenho de cada linha muda. */
#define CTX13       (*(u8 *volatile *)0x812684E8u)
#define CB13_FABRICA ((void (*)(GuiMsg *))0x80E4784Du)
#define Exec13      FN(0x80E0032A, void, void)                 /* o que o fim da atualiza de fabrica chama */
#define LB_GetData  FN(0x80E01310, int, int, void *, int)
#define LB_Texto    FN(0x80E0111C, void, int, int, int, char *, int)
#define LB_Estado   FN(0x80E01306, u32, int, int)              /* 16 bits baixos: 1 = indisponivel; altos: simbolo mono/estereo */
#define LB_Padrao   FN(0x80E01504, int, const int *)

#define LeRegistro  FN(0x105A0, int, int, int, void *, int)        /* (tipo, n, destino, tamanho) */
#define LB_Linhas   FN(0x290E6, int, int)
static u32 resumo13, paginas13;
static int uso13;
/* Item "Favorites" (patch/fav_aba.c, opcional): a lista de categorias passa a ter 20 linhas e +0x35F guarda o modo
   (0 fora, 1 abrir, 2 apagar, 3 renomear; sempre 0 sem ele) */
static short custo_fav[30];                                    /* custo do favorito de cada linha da direita */
static int fav13(void) { return CTX13[0x35F]; }
static const char *traduz13(const char *t)
{
    static const char *const T[][2] = {{"Favorites", "Favoritos"}, {"Open", "Abrir"}, {"Save current", "Salvar atual"},
        {"No effect", "Sem efeito"}, {"List full", "Lista cheia"}, {"Delete", "Apagar"}, {"Rename", "Renomear"}, {"(empty)", "(vazio)"}};
    for (unsigned i = 0; i < sizeof T / sizeof T[0]; i++) {
        int k = 0;
        while (t[k] && t[k] == T[i][0][k]) k++;
        if (t[k] == T[i][0][k]) return T[i][1];
    }
    return t;
}
/* x, largura dos tres cartoes; a lista tem 3 px de folga dos lados e 4 em cima, para nao cobrir o contorno */
static const short COL13[3][2] = {{12, 158}, {180, 206}, {396, 392}};
static void estrela13(int cx, int cy, u32 cor)
{
    static const GuiPoint P5[10] = {{0,-13},{3,-4},{13,-4},{5,2},{8,11},{0,5},{-8,11},{-5,2},{-13,-4},{-3,-4}};
    GUI_SetColor(bgr(cor)); GUI_FillPolygon(P5, 10, cx, cy);
}
static int filho13(int id) { return WM_GetDialogItem(*(int *)(CTX13 + 0x2A0), id); }
static int cat13(void) { return (signed char)CTX13[0x2AD]; }

static void le_custo_fav(void)                                 /* mesmos registros e mesma ordem de patch/fav_aba.c */
{
    int k = 0;
    for (int n = 1; n <= 30; n++) {
        u32 cab[2] = {0, 0};
        if (LeRegistro(7, n, cab, 8) != 8 || cab[0] >> 24 >= 18) continue;
        int cat = cab[0] >> 24, pos = PosDoId(cat, cab[1]), g = 0, i = 0;
        if (pos < 0) continue;
        Separa(cat, pos, &g, &i);
        custo_fav[k++] = custo_de(cat, (short)g, (short)i);
    }
    while (k < 30) custo_fav[k++] = 0;
}

static int linha13(const int *k)                               /* desenho de uma linha: k = janela, comando, indice, -, x0, y0, x1, y1 */
{
    int win = k[0], cmd = k[1], i = k[2], x = k[4], y = k[5], w = k[6] - x + 1, h = k[7] - y + 1, id;
    if (cmd == 5) { ui_fill(x, y, w, h, C_SURFACE); return 0; }
    if (cmd == 6 || cmd == 14) return 0;
    if (cmd != 0x12) return LB_Padrao(k);
    char t[40];
    u16 d[26];                                                 /* +0 foco, +2 escolhido, +4 cursor */
    id = WM_GetId(win);
    memset(d, 0, sizeof d);
    LB_GetData(win, d, id == 0x810 ? 0x34 : 0x24);
    t[0] = 0; LB_Texto(win, i, 0, t, sizeof t);
    u32 est = LB_Estado(win, i);
    int f = id == 0x810 ? LB_Linhas(win) == 20 && i == 1 : fav13();                     /* linha dos favoritos */
    int c = id != 0x810 ? cat13() : LB_Linhas(win) == 20 ? i - 2 : i - 1, sel = d[1] == i && t[0], nao = (est & 0xFFFF) == 1;
    if (f || (id == 0x810 && i == 0)) c = -1;
    u32 cor = f ? C_ACCENT : c >= 0 ? cor_cat(c) : C_SECOND, fundo = f ? C_ACCBG : c >= 0 ? fundo_cat(c) : C_RAISED;
    const char *q = f ? traduz13(t) : t;
    ui_fill(x, y, w, h, C_SURFACE);
    if (!t[0] || (t[0] == ' ' && !t[1]) || (id != 0x810 && c < 0 && !f)) return 0;   /* linha de enchimento */
    if (sel) ui_round(x + 6, y + 2, w - 12, h - 4, 12, fundo);
    if ((d[0] & 0xFF) == 1 && d[2] == i) ui_borda(x + 6, y + 2, w - 12, h - 4, 12, 2, C_ACCENT);
    if (id == 0x810) {
        u32 ci = nao ? C_OFF : cor;
        if (f) estrela13(x + 28, y + h / 2, ci);
        else if (c >= 0) ui_icone(c, x + 8, y + 2, 40, h - 4, ci);
        else ui_borda(x + 18, y + h / 2 - 10, 20, 20, 10, 2, ci);
        ui_texto(x + 53, y, w - 55, h, c < 0 && !f ? "Nenhum" : q, F_17, nao ? C_OFF : sel ? cor : C_PRIMARY, A_ESQ);
        return 0;
    }
    u32 s = est >> 16;
    int icone = s == 1 || s == 2, custo = 0;
    if (id == 0x812 && i < (f ? 30 : 255)) custo = f ? custo_fav[i] : c >= 0 ? custo_de(c, CTX13[0x2AF], i) : 0;
    if (custo > 0) {                                           /* consumo do efeito, na direita */
        char b[8];
        porcento(b, custo);
        ui_texto(x + w - 74, y, 60, h, b, F_17, nao ? C_OFF : sel ? cor : C_SECOND, A_DIR);
        w -= 62;
    }
    ui_texto(x + 18, y, w - (icone ? 74 : 32), h, q, F_22, nao ? C_OFF : sel ? cor : C_PRIMARY, A_ESQ);
    if (icone) {                                    /* mesmos simbolos da fabrica */
        GuiRect r = {(short)(x + w - 62), (short)y, (short)(x + w - 14), (short)(y + h - 1)};
        GUI_SetFont(FONT_ASCII_55); GUI_SetTextMode(GUI_TM_TRANS); GUI_SetColor(bgr(nao ? C_OFF : C_SECOND));
        GUI_DispStringInRect(s == 1 ? "\xC3\x87" : "\xC3\x88", &r, GUI_TA_RIGHT | GUI_TA_VCENTER);
    }
    return 0;
}

static int skin13(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    u8 *c = CTX13;
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win);
    if (id == 0x802) { ui_borda(1, 1, w - 2, h - 2, 16, 2, c[0x2A8] ? C_ACCENT : C_SECOND); return 0; }   /* cursor */
    ui_fill(0, 0, w, h, C_BG);
    if (id == 0x801) {
        pilula(4, 14, 68, 54, "<", F_28, FN(0x80E00BE0, int, int)(win) ? C_RAISED : C_SURFACE, C_ACCENT);
    } else if (id == 0x807 || id == 0x808) {
        int pag = (signed char)c[0x35C], tot = (signed char)c[0x35E];
        int ativo = id == 0x807 ? pag > 0 : pag + 1 < tot;
        pilula(6, 16, w - 12, 78, id == 0x807 ? "<" : ">", F_28, C_SUNK, ativo ? C_ACCENT : C_OFF);
    } else {
        UiParam p;
        le_param_de(win, &p);
        if (id - 0x804 >= *(short *)(c + 0x362)) p.usado = 0;
        desenha_cartao(&p, 8, w, cat13() >= 0 ? cor_cat(cat13()) : C_ACCENT);
    }
    return 0;
}

__attribute__((used)) void meu_cb13(GuiMsg *m)
{
    if (m->id == WM_PAINT && CTX13) {
        char t[16] = "Bloco ";
        int c = cat13();
        ui_fill(0, 0, 800, 480, C_BG);
        ui_texto(104, 16, 320, 54, fav13() ? "Favoritos" : "Escolher efeito", F_28, C_PRIMARY, A_ESQ);
        inteiro(t + 6, CTX13[0x2AC] + 1);
        pilula(672, 18, 112, 50, t, F_19, C_SURFACE, c >= 0 ? cor_cat(c) : C_SECOND);
        ui_medidor_dsp(438, 38, UsoDsp());
        for (int i = 0; i < 3; i++) ui_round(COL13[i][0], 84, COL13[i][1], 284, 14, C_SURFACE);
        return;
    }
    CB13_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) {
        for (int id = 0x810; id <= 0x812; id++) {              /* 4 px de folga para nao cobrir os cantos do cartao */
            int h = WM_GetDialogItem(m->win, id);
            if (h) WM_SetWindowPos(h, COL13[id - 0x810][0] + 3, WM_GetWindowOrgY(h) + 4, COL13[id - 0x810][1] - 6, 269);
        }
        resumo13 = paginas13 = 0;
    }
}

__attribute__((used)) void meu_exec13(void)
{
    static const u8 IDS[] = {0x01, 0x02, 0x04, 0x05, 0x06, 0x07, 0x08};
    u8 *c = CTX13;
    if (c && *(int *)(c + 0x2A0)) {
        int t = filho13(0x820);
        if (t && WM_IsVisible(t)) WM_HideWindow(t);
        for (unsigned i = 0; i < sizeof IDS; i++) poe_skin(filho13(0x800 + IDS[i]), skin13);
        int fo = c[0x2AA] - 1, cu = filho13(0x802);            /* contorno de foco: a fabrica usa as colunas dela */
        if (fo >= 0 && fo < 3 && cu && WM_GetWindowSizeY(cu) > 200 && WM_GetWindowSizeX(cu) != COL13[fo][1])
            WM_SetWindowPos(cu, COL13[fo][0], 84, COL13[fo][1], 284);
        for (int id = 0x810; id <= 0x812; id++) {
            int h = filho13(id);
            if (!h) continue;
            u8 *o = WM_Trava(h);
            int ja = *(u32 *)(o + 0x7C) == ((u32)linha13 | 1), fab = *(u32 *)(o + 0x7C) == (id == 0x810 ? 0x80E43C2Du : 0x80E45A71u);
            if (fab) *(u32 *)(o + 0x7C) = (u32)linha13 | 1;    /* so troca se for a funcao de fabrica conhecida */
            WM_Solta(&o);
            if (fab && !ja) WM_InvalidateWindow(h);
        }
        /* listas, cartoes e cursor a fabrica ja manda repintar; aqui so o que e nosso */
        u32 h = mistura(mistura(2166136261u, c + 0x2AC, 2), c + 0x35F, 1), q = mistura(2166136261u, c + 0x35C, 3);
        if (fav13()) h = mistura(mistura(h, c + 0x36E, 1), c + 0x2B3, 1);
        if (h != resumo13) {
            if (fav13()) { le_custo_fav(); WM_InvalidateWindow(filho13(0x812)); }
            static const GuiRect PILULA = {672, 18, 783, 67}, TITULO = {104, 16, 403, 69};
            WM_InvalidateRect(*(int *)(c + 0x2A0), &TITULO);
            resumo13 = h; WM_InvalidateRect(*(int *)(c + 0x2A0), &PILULA);
        }
        int uso = UsoDsp();
        if (uso != uso13) { static const GuiRect MED = {438, 24, 660, 52}; uso13 = uso; WM_InvalidateRect(*(int *)(c + 0x2A0), &MED); }
        if (q != paginas13) { paginas13 = q; WM_InvalidateWindow(filho13(0x807)); WM_InvalidateWindow(filho13(0x808)); }
    }
    Exec13();
}
