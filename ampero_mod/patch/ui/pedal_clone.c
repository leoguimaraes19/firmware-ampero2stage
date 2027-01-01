/* Sound Clone (tela 30) e a janela de avisos dela, V1.7.0. Incluido no fim de pedal.c.
   NAO TESTADO NO APARELHO. A fabrica continua capturando, refinando e salvando; aqui so muda a pintura. Ver docs/ui/TELA-CLONE.md.
   Os textos de fabrica (0x801, 0x802, 0x80F, 0x811..0x813, 0x819) sairam das listas "mostrar" em patch_ui_patch.py. */
#define CB30_FABRICA  ((void (*)(GuiMsg *))0x80E4FF7Du)
#define CB30P_FABRICA ((void (*)(GuiMsg *))0x80E4977Du)
#define AT30_FABRICA  ((void (*)(u8 *))0x80E1CAB9u)
#define CTXCLONE (*(const u8 *const *)0x81268730u)                /* posto pela criacao, antes do 1o desenho */
#define ICONE_APARELHO "\xC3\x8E"
#define ICONE_ESFERA   "\xC3\x8F"
#define ICONE_CLONE    "\xC3\xAF"

static u8 visto30[6];

static void icone30(const char *s, int x, int y, int w, int h, u32 cor)
{
    GUI_SetFont((const void *)0x8103A3A4u); GUI_SetColor(bgr(cor)); GUI_SetTextMode(GUI_TM_TRANS);
    GUI_DispStringAt(s, x + (w - GUI_GetStringDistX(s)) / 2, y + (h - GUI_GetFontSizeY()) / 2);
}
static int ocupado30(const u8 *c) { return c[0x2D2] != 0 && c[0x2D2] != 4; }     /* refinando */
static int porcento30(const u8 *c)
{
    u32 t = *(const u32 *)(c + 0x314), p = c[0x2CC] == 1 ? t / 1100 : t / 300;
    return p > 100 ? 100 : (int)p;
}

static int skin30(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    const u8 *c = CTXCLONE;
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win);
    u32 fundo = FN(0x80E00BE0, int, int)(win) == 1 ? C_RAISED : C_SURFACE;
    if (id == 0x806) { ui_borda(0, 0, w, h, UI_RAIO, 2, C_ACCENT); return 0; }
    if ((id >= 0x809 && id <= 0x80B) || id == 0x81A || id == 0x81B) {
        traduz_valor = 1; cartao_ajuste(win, w, 0, 0, 0); traduz_valor = 0;
        return 0;
    }
    ui_fill(0, 0, w, h, C_BG);
    if (id == 0x803) pilula(0, 14, 68, 50, "<", F_28, fundo, c[0x30C] || c[0x320] == 2 ? C_OFF : C_ACCENT);
    else if (id == 0x804) pilula(2, 10, w - 6, 50, "Clonar", F_22, fundo == C_RAISED ? C_RAISED : C_ACCENT, fundo == C_RAISED ? C_PRIMARY : C_ONFILL);
    else if (id == 0x807 || id == 0x808) pilula(4, 8, w - 8, 78, id == 0x807 ? "<" : ">", F_28, C_SUNK, (id == 0x807) == (c[0x2B2] != 0) ? C_ACCENT : C_OFF);
    else if (id >= 0x80C && id <= 0x80E) {
        char n[2] = {(char)('1' + id - 0x80C), 0};
        int s = c[0x2B4] == id - 0x80C;
        ui_round(0, 8, w, h - 12, UI_RAIO, s ? C_ACCENT : fundo);
        ui_texto(0, 8, w, h - 12, n, F_22, s ? C_ONFILL : C_PRIMARY, A_CENTRO);
    } else if (id == 0x810) {
        int n = *(const short *)(c + 0x2B6) * 22 / 100;
        for (int i = 0; i < 22; i++) ui_fill(i * w / 22, 2, w / 22 - 2, h - 4, i >= n ? C_LINE : i < 12 ? C_ACCENT : i < 18 ? C_SCENE : C_CLIP);
    } else if (id == 0x814) {
        char t[8];
        int p = porcento30(c), pronto = c[0x2CC] == 2 && c[0x2D2] == 0;
        ui_round(0, 14, w, 20, UI_RAIO, C_SURFACE);
        if (p) ui_round(0, 14, w * p / 100 < 16 ? 16 : w * p / 100, 20, UI_RAIO, C_ACCENT);
        inteiro(t, p); int i = 0; while (t[i]) i++; t[i] = '%'; t[i + 1] = 0;
        ui_texto(0, 38, w, 44, t, c[0x2CC] == 1 ? F_34 : F_22, pronto ? C_QUIET : C_PRIMARY, A_CENTRO);
    } else if (id == 0x815) {
        static const GuiPoint SETA[3] = {{0, -12}, {22, 0}, {0, 12}};
        u32 cor = ocupado30(c) ? C_ACCENT : C_EDGE;
        ui_fill(12, h / 2 - 2, w - 44, 4, cor); GUI_SetColor(bgr(cor)); GUI_FillPolygon(SETA, 3, w - 34, h / 2);
    } else if (id == 0x816) { ui_round(0, 12, w - 8, 52, UI_RAIO, fundo); ui_disquete(w / 2 - 4, 38, ocupado30(c) ? C_OFF : C_PRIMARY); }
    else if (id == 0x817 || id == 0x818) {
        int s = c[0x2D0] == id - 0x817;
        u32 cor = ocupado30(c) ? C_OFF : s ? C_ACCENT : C_PRIMARY;
        ui_round(0, 0, w, h, UI_RAIO, s ? C_ACCBG : fundo);
        if (s) ui_borda(0, 0, w, h, UI_RAIO, 2, cor);
        icone30(id == 0x817 ? ICONE_APARELHO : ICONE_CLONE, 0, 24, w, 110, cor);
        ui_texto(4, h - 72, w - 8, 34, id == 0x817 ? "Som original" : "Sound Clone", F_22, cor, A_CENTRO);
        ui_texto(4, h - 40, w - 8, 28, s ? "Ouvindo" : "Toque para ouvir", F_17, C_SECOND, A_CENTRO);
    }
    return 0;
}
static void veste30(int w)
{
    for (int id = 0x803; id <= 0x81B; id++)                    /* 0x805 = desenho das ligacoes, fica o de fabrica */
        if (id != 0x805 && id != 0x80F && id != 0x819 && (id < 0x811 || id > 0x813)) poe_skin(WM_GetDialogItem(w, id), skin30);
}
__attribute__((used)) void meu_cb30(GuiMsg *m)
{
    const u8 *c = CTXCLONE;
    if (m->id == WM_PAINT) {
        static const char *const PASSO[3] = {"Ligue o SEND na entrada do aparelho. No INPUT R, ligue a saida dele ou o microfone.",
            "Ligue a guitarra no INPUT L para testar o nivel e refinar o clone.",
            "Ligue o fone em PHONES. Para monitores, use as saidas BALANCED ou UNBALANCED."};
        static const char *const FASE[4] = {"Compare os dois sons. Se quiser, ligue Refinar.", "Toque acordes na guitarra.", "Refinando, aguarde.", "Clone refinado."};
        ui_fill(0, 0, 800, 480, C_BG);
        ui_texto(104, 14, 240, 50, "Sound Clone", F_28, C_PRIMARY, A_ESQ);
        if (c[0x2CC] == 0) {
            ui_texto(400, 14, 262, 50, "Preparar", F_19, C_SECOND, A_DIR);
            ui_paragrafo(566, 86, 222, 27, 7, PASSO[c[0x2B4] > 2 ? 0 : c[0x2B4]], C_PRIMARY);
            ui_texto(20, 304, 128, 36, "Nivel", F_19, C_SECOND, A_DIR);
        } else if (c[0x2CC] == 1) {
            int f = (int)(*(const u32 *)(c + 0x304) / 4 % 7);
            ui_texto(500, 14, 288, 50, "Clonando...", F_19, C_ACCENT, A_DIR);
            icone30(ICONE_APARELHO, 150, 110, 140, 130, C_PRIMARY);
            icone30(ICONE_CLONE, 510, 110, 140, 130, C_ACCENT);
            for (int i = 0; i < 7; i++) { GUI_SetColor(bgr(i == f ? C_ACCENT : C_EDGE)); GUI_AA_FillCircle(322 + 26 * i, 175, i == f ? 8 : 5); }
            ui_texto(40, 400, 720, 40, "Aguarde. Nao mexa nos cabos nem no volume.", F_19, C_SECOND, A_CENTRO);
        } else {
            int s = c[0x2CE] > 3 ? 0 : c[0x2CE];
            ui_texto(400, 14, 300, 50, "Comparar", F_19, C_SECOND, A_DIR);
            ui_texto(285, 128, 230, 38, "Refinar", F_19, ocupado30(c) ? C_ACCENT : C_SECOND, A_CENTRO);
            ui_texto(20, 322, 760, 40, FASE[s], F_19, s ? C_ACCENT : C_SECOND, A_CENTRO);
        }
        return;
    }
    if (m->id == WM_TIMER && c) {                              /* a fabrica repinta a tela toda; aqui so a animacao */
        static const GuiRect R = {306, 160, 494, 190};
        ++*(u32 *)(c + 0x304);
        WM_RestartTimer(*(const int *)(c + 0x2A4), 0x32);
        WM_InvalidateRect(*(const int *)(c + 0x2A0), &R);
        return;
    }
    CB30_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) veste30(m->win);
}
static void repinta30(const u8 *c, int w)
{
        u8 v[6] = {c[0x2CC], c[0x2B4], c[0x2CE], c[0x2D2], c[0x320], c[0x30C]};
        int muda = 0;
        for (int i = 0; i < 6; i++) if (visto30[i] != v[i]) { visto30[i] = v[i]; muda = 1; }
        if (muda) WM_InvalidateWindow(w);
}
__attribute__((used)) void at30(u8 *c)
{
    int w = *(const int *)(c + 0x2A0);
    if (w) { veste30(w); repinta30(c, w); }                    /* antes: a fabrica desenha no fim da dela */
    AT30_FABRICA(c);
    if (w && w == *(const int *)(c + 0x2A0)) repinta30(c, w);  /* a etapa pode mudar la dentro */
}

/* ---------- avisos ---------- */
static u8 aviso30[3];                                          /* tipo, etapa, sinal: fixos enquanto a janela existe */
static int skin30p(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win), ap = FN(0x80E00BE0, int, int)(win) == 1, e = aviso30[0];
    if (id == 0x821 || id == 0x81E) {
        ui_round(0, 0, w, h, UI_RAIO, C_SURFACE); ui_borda(0, 0, w, h, UI_RAIO, 2, C_EDGE);
        if (id == 0x81E) {
            GUI_SetColor(bgr(C_WARN)); GUI_AA_FillCircle(w / 2, 66, 34);
            ui_texto(w / 2 - 30, 36, 60, 60, "!", F_46, C_ONFILL, A_CENTRO);
            ui_texto(16, 118, w - 32, 44, aviso30[2] ? "Sinal baixo ou interrompido" : "Sinal alto demais", F_28, C_PRIMARY, A_CENTRO);
            ui_texto(16, 166, w - 32, 36, aviso30[2] ? "Confira os cabos e aumente o nivel." : "O som esta distorcendo. Abaixe o nivel.", F_19, C_SECOND, A_CENTRO);
        } else {
            ui_texto(16, 8, w - 32, 40, e == 3 ? "Sinal estranho" : aviso30[1] == 1 ? "Parar a clonagem?" : "Sair sem salvar?", F_28, C_PRIMARY, A_CENTRO);
            ui_texto(16, 48, w - 32, 30, e == 3 ? "Veja se ha um Noise Gate ligado." : aviso30[1] == 1 ? "O que ja foi feito sera perdido." : "Este clone ainda nao foi salvo.", F_19, C_SECOND, A_CENTRO);
        }
        return 0;
    }
    ui_fill(0, 0, w, h, C_SURFACE);
    int sim = id != 0x823;
    pilula(0, 0, w, h, id == 0x81F ? "OK" : id == 0x823 ? "Cancelar" : e == 3 ? "Continuar" : "Sair", F_17,
           ap ? C_EDGE : !sim ? C_RAISED : id == 0x822 && e != 3 ? C_CLIP : C_ACCENT, ap || !sim || (id == 0x822 && e != 3) ? C_PRIMARY : C_ONFILL);
    return 0;
}
__attribute__((used)) void meu_cb30p(GuiMsg *m)
{
    const u8 *c = CTXCLONE;
    if (m->id == WM_INIT_DIALOG) { aviso30[0] = c[0x2D8]; aviso30[1] = c[0x2CC]; aviso30[2] = c[0x2D6]; }
    CB30P_FABRICA(m);
    if (m->id == WM_INIT_DIALOG)
        for (int id = 0x81E; id <= 0x823; id++) if (id != 0x820) poe_skin(WM_GetDialogItem(m->win, id), skin30p);
}
