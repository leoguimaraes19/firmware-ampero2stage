/* Global (tela 14), EQ global (19) e Sistema (17), V1.7.0. Incluido no fim de pedal.c. NAO TESTADO NO APARELHO.
   A fabrica continua tratando toque, knobs, valores e gravacao; aqui so muda a pintura.
   As tres "atualiza" sao trocadas na tabela de telas (arq 0xA9644) por at14/at19/at17, que pintam e chamam a de fabrica.
   Ver docs/ui/TELA-GLOBAL.md. */
#define CB14_FABRICA ((void (*)(GuiMsg *))0x80E4A9DDu)
#define CB19_FABRICA ((void (*)(GuiMsg *))0x80E4AFC5u)
#define CB17_FABRICA ((void (*)(GuiMsg *))0x80E4A375u)
#define AT14_FABRICA ((void (*)(u8 *))0x80E11B31u)
#define AT19_FABRICA ((void (*)(u8 *))0x80E10F51u)
#define AT17_FABRICA ((void (*)(u8 *))0x80E0F069u)
#define ICONES14   ((const void *const *)0x812679ACu)           /* 10 GUI_BITMAP da fabrica, na ordem dos botoes */
#define InternetOff FN(0x80E008CA, int, void)                  /* 1 = item Internet apagado */
#define VersaoFw    FN(0x80E00816, const char *, void)
#define CURVA_EQ   ((const short *)(0x809E0700u + 0x43C0))      /* 271 pares x,y; y para cima, 120 = 0 dB, 5 px por dB */
#define CURVA_BANDA(b) ((const short *)(0x809E0700u + 0x43C * (b)))

static const u8 *c14, *c19, *c17;
static u32 r14, r14c, r19, r19g, r17;

static int igual(const char *a, const char *b) { while (*a && *a == *b) a++, b++; return *a == *b; }

/* rotulos de fabrica (ingles) -> portugues sem acento; o que nao estiver aqui aparece como na fabrica */
static const char *rotulo_pt(const char *s)
{
    static const char *const T[][2] = {
        {"INPUT MODE(L)", "Entrada esquerda"}, {"INPUT MODE(R)", "Entrada direita"}, {"48V(R)", "48V na direita"},
        {"UNBAL. OUTPUT", "Saida desbalanceada"}, {"BAL. OUTPUT", "Saida balanceada"}, {"BYPASS MODE", "Modo de bypass"},
        {"UNBAL. SOURCE", "Fonte desbalanceada"}, {"BAL. SOURCE", "Fonte balanceada"}, {"FX SND SOURCE", "Fonte do FX Send"},
        {"POWER-ON", "Ao ligar"}, {"NO CAB MODE(L)", "Sem caixa, esquerda"}, {"NO CAB MODE(R)", "Sem caixa, direita"},
        {"REC LEVEL(1/2)", "Gravacao 1/2"}, {"REC LEVEL(3/4)", "Gravacao 3/4"}, {"REC LEVEL(5/6)", "Gravacao 5/6"},
        {"REC LEVEL(7/8)", "Gravacao 7/8"}, {"MONITOR LEVEL", "Nivel do monitor"},
        {"PATCH FS FUNC", "Footswitch no Patch"}, {"BANK SEL MODE", "Troca de banco"}, {"AUTO CAB MATCH", "Caixa automatica"},
        {"EXP/CTRL 1 FUNC", "Funcao EXP/CTRL 1"}, {"EXP/CTRL 2 FUNC", "Funcao EXP/CTRL 2"}, {"GLOBAL TEMPO", "Tempo global"},
        {"MIDI IN SOURCE", "Entrada MIDI"}, {"INPUT CH(TRS)", "Canal TRS"}, {"INPUT CH(BT)", "Canal Bluetooth"}, {"INPUT CH(USB)", "Canal USB"},
        {"CLOCK SOURCE", "Fonte do clock"}, {"CLOCK OUT(TRS)", "Enviar clock TRS"}, {"CLOCK OUT(USB)", "Enviar clock USB"},
        {"PATCH MODE", "Tela Patch"}, {"STOMP MODE", "Tela Stomp"}, {"LANGUAGE", "Idioma"}, {"COLOR", "Cor"},
        {"DISPLAY TIME", "Tempo de tela"}, {"LED STRIP", "Faixa de LED"}, {"BRIGHTNESS", "Brilho"},
        {"Unbal. Output", "Desbalanceada"}, {"Bal. Output", "Balanceada"}, {"All Outputs", "Todas"}, {"EXT FS3", "Footswitch EXT 3"},
        {"AUDIO", "Audio"}, {"CONTROL", "Controle"},
        {"TARGET TYPE", "Tipo do aparelho"}, {"CAB INCLUDED", "Com caixa"}, {"TARGET LEVEL", "Nivel do aparelho"},
        {"MONITOR", "Ouvir"}, {"FINETUNE", "Refinar"}};
    for (unsigned i = 0; i < sizeof T / sizeof *T; i++) if (igual(s, T[i][0])) return T[i][1];
    return s;
}

static u8 traduz_valor;                                         /* ligado so pela tela Sound Clone */
static const char *valor_pt(const char *s)
{
    static const char *const T[][2] = {{"Yes", "Sim"}, {"No", "Nao"}, {"Clean", "Limpo"}, {"Distortion", "Distorcao"}, {"Target", "Original"}, {"Ampero", "Clone"},
        {"1M Ohms", "1M"}, {"4.7M Ohms", "4.7M"}, {"10k Ohms", "10k"}};
    for (unsigned i = 0; i < sizeof T / sizeof *T; i++) if (igual(s, T[i][0])) return T[i][1];
    return s;
}

/* cartao de ajuste; com dois valores OFF/ON vira chave */
static void cartao_ajuste(int win, int w, const char *rot, int foco, int edita)
{
    UiParam p;
    u32 buf[40];
    le_param_de(win, &p);
    memset(buf, 0, sizeof buf);
    GetUserData(win, buf, 0x9C);
    ui_fill(0, 0, w, WM_GetWindowSizeY(win), C_BG);
    const char *q = p.rotulo;
    while (*q == ' ') q++;
    if (!*q || buf[0x38 / 4] == buf[0x3C / 4]) return;                                           /* cartao sem funcao nesta pagina */
    copia(p.rotulo, rot ? rot : rotulo_pt(p.rotulo), sizeof p.rotulo);
    int on = igual(p.valor, GUI_GetString(0x21D));
    if ((on || igual(p.valor, GUI_GetString(0x21C))) && ((const u8 *)buf)[0x8A] == 1) {
        ui_round(2, 2, w - 4, 90, 18, C_SURFACE);
        ui_texto(18, 8, w - 36, 24, p.rotulo, F_19, C_SECOND, A_ESQ);
        ui_texto(18, 40, w - 100, 40, on ? "Ligado" : "Desligado", F_22, on ? C_ACCENT : C_PRIMARY, A_ESQ);
        ui_round(w - 74, 46, 56, 28, 13, on ? C_ACCENT : C_RAISED);
        GUI_SetColor(bgr(on ? C_BG : C_SECOND)); GUI_AA_FillCircle(on ? w - 32 : w - 60, 60, 10);
    } else {
        char v[12];
        int n = 0;
        if (traduz_valor) copia(p.valor, valor_pt(p.valor), sizeof p.valor);
        while (p.valor[n]) n++;
        p.cor = 0;
        copia(v, p.valor, sizeof v);
        if (n > 9) p.valor[0] = 0;                              /* valor comprido: fonte menor, sem cortar */
        desenha_cartao(&p, 2, w, C_ACCENT);
        if (n > 9) ui_texto(18, 34, w - 30, 40, v, F_22, C_PRIMARY, A_ESQ);
    }
    if (foco) ui_borda(2, 2, w - 4, 90, 18, edita ? 4 : 2, C_ACCENT);
}

/* ---------- tela 14 ---------- */
static const char *const MENU14[10] = {"Entrada/saida", "Audio USB", "Controles", "MIDI", "EQ global", "Sound Clone", "Tela", "Bluetooth", "Internet", "Sistema"};
static int paginas14(void) { return c14 && c14[0x2E9] ? c14[0x2E9] : 1; }   /* contado pela fabrica */

static int skin14(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win), f = c14 ? c14[0x2A6] : 0, sel = c14 ? c14[0x2A4] : 0, pag = c14 ? c14[0x2AA] : 0;
    u32 fundo = FN(0x80E00BE0, int, int)(win) ? C_RAISED : C_SURFACE;
    if (sel > 9) sel = 0;
    if (id >= 0x80E && id <= 0x810) { cartao_ajuste(win, w, 0, f == id - 0x802, c14 && c14[0x2A8]); return 0; }
    ui_fill(0, 0, w, h, C_BG);
    if (id == 0x801) {
        pilula(2, 10, w - 4, 54, "<", F_28, fundo, C_ACCENT);
        if (f == 0) ui_borda(2, 10, w - 4, 54, 25, 2, C_ACCENT);
    } else if (id >= 0x802 && id <= 0x80B) {
        int i = id - 0x802, s = i == sel, fora = i == 8 && InternetOff() == 1;
        const unsigned short *b = ICONES14[i];
        ui_round(0, 0, w, h, 16, s ? C_ACCBG : fora ? C_SUNK : fundo);
        if (s || f == i + 1) ui_borda(0, 0, w, h, 16, s && f == i + 1 ? 4 : 2, C_ACCENT);
        GUI_DrawBitmap(b, w / 2 - b[0] / 2, 46 - b[1] / 2);
        ui_texto(2, h - 40, w - 4, 30, MENU14[i], F_19, fora ? C_OFF : s ? C_ACCENT : C_PRIMARY, A_CENTRO);
    } else if (id == 0x80C || id == 0x80D) {
        int vai = id == 0x80C ? pag > 0 : pag + 1 < paginas14();
        pilula(4, 8, w - 8, 78, id == 0x80C ? "<" : ">", F_28, C_SUNK, vai ? C_ACCENT : C_OFF);
        if (f == (id == 0x80C ? 11 : 15)) ui_borda(4, 8, w - 8, 78, 22, 2, C_ACCENT);
    } else {                                                   /* calibrar pedal / parear Bluetooth */
        pilula(2, 6, w - 4, h - 12, id == 0x815 ? "Buscar" : "Calibrar", F_22, C_ACCBG, C_ACCENT);
    }
    return 0;
}

__attribute__((used)) void meu_cb14(GuiMsg *m)
{
    if (m->id == WM_PAINT) {
        int s = c14 && c14[0x2A4] < 10 ? c14[0x2A4] : 0;
        char b[8] = "1 de 1";
        ui_fill(0, 0, 800, 480, C_BG);
        ui_texto(104, 10, 200, 54, "Global", F_28, C_PRIMARY, A_ESQ);
        ui_texto(300, 10, 390, 54, MENU14[s], F_22, C_ACCENT, A_DIR);
        b[0] = (char)('1' + (c14 ? c14[0x2AA] : 0)); b[5] = (char)('0' + paginas14());
        ui_texto(700, 10, 88, 54, b, F_19, C_SECOND, A_DIR);
        return;
    }
    CB14_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) {
        c14 = 0; r14 = r14c = 0;
        for (int i = 0; i < 10; i++) {
            int h = WM_GetDialogItem(m->win, 0x802 + i);
            if (h) WM_SetWindowPos(h, 12 + i % 5 * 157, 82 + i / 5 * 142, 148, 132);
        }
    }
}

__attribute__((used)) void at14(u8 *c)
{
    int w = *(const int *)(c + 0x2A0);
    if (w) {
        c14 = c;
        some(w, 0x811, 0x814);
        for (int id = 0x801; id <= 0x817; id++) if (id < 0x811 || id > 0x814) poe_skin(WM_GetDialogItem(w, id), skin14);
        u8 v[5] = {c[0x2A4], c[0x2AA], c[0x2E9], c[0x2A6], c[0x2A8]};
        u32 h = mistura(2166136261u, v, 5), t = mistura(2166136261u, v, 3);
        if (h != r14) { r14 = h; redesenha(w, 0x801, 0x810); }
        if (t != r14c) { static const GuiRect R = {300, 0, 799, 79}; r14c = t; WM_InvalidaRet(w, &R); }
    }
    AT14_FABRICA(c);
}

/* ---------- tela 19: EQ global ---------- */
static const u32 COR19[8] = {0xFF958D, 0xF4A25C, 0xE6D36A, 0x80CD82, 0x36D2BA, 0x73BDFF, 0xC4A4FE, 0xFE93A4};
static const char *const BANDA19[8] = {"Corte grave", "Shelf grave", "Banda 1", "Banda 2", "Banda 3", "Banda 4", "Shelf agudo", "Corte agudo"};
static int banda19(void) { return c19 ? c19[0x2AA] & 7 : 0; }
static int ligado19(int o) { return c19 && *(const u32 *)(c19 + o) != 0; }

static int skin19(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win), f = c19 ? c19[0x2A8] : 0, ed = c19 && c19[0x2A6], b = banda19();
    u32 fundo = FN(0x80E00BE0, int, int)(win) ? C_RAISED : C_SURFACE;
    int foco = id == 0x801 ? f == 0 : id == 0x804 ? f == 1 : id == 0x805 ? f == 2 : id == 0x806 ? f == 3 : id == 0x807 ? f == 4 : id == 0x80A ? f == 6 : 0;
    if (id >= 0x80B && id <= 0x80D) {
        static const char *const R[3] = {"Frequencia", "Q", "Ganho"};
        if (id == 0x80D && (b == 0 || b == 7)) { ui_fill(0, 0, w, h, C_BG); return 0; }
        cartao_ajuste(win, w, R[id - 0x80B], f == id - 0x804, ed);
        return 0;
    }
    ui_fill(0, 0, w, h, C_BG);
    if (id == 0x801 || id == 0x806) pilula(2, 10, w - 4, 54, id == 0x801 ? "<" : "Zerar", id == 0x801 ? F_28 : F_19, fundo, id == 0x801 ? C_ACCENT : C_PRIMARY);
    else if (id == 0x804) {
        UiParam p;
        le_param_de(win, &p);
        int t = p.fracao_mil < 0 ? 0 : p.fracao_mil > 1000 ? 1000 : p.fracao_mil;
        ui_texto(4, 0, 150, 34, "Volume", F_19, C_SECOND, A_ESQ);
        ui_texto(w - 80, 0, 72, 34, p.valor, F_22, C_PRIMARY, A_DIR);
        ui_round(6, 40, w - 12, 8, 3, C_RAISED);
        if ((w - 12) * t / 1000 > 8) ui_round(6, 40, (w - 12) * t / 1000, 8, 3, C_ACCENT);
    } else if (id == 0x805) {
        int on = ligado19(0x330);
        pilula(0, 0, w, h, on ? "Ligado" : "Desl.", F_19, on ? C_ACCENT : fundo, on ? C_BG : C_SECOND);
    } else if (id == 0x807) {
        pilula(0, 0, w, h, rotulo_pt(GUI_GetString(0x1A5 + (c19 ? c19[0x334] : 0))), F_19, fundo, C_PRIMARY);
    } else if (id == 0x80A) {
        int on = ligado19(0x310 + 4 * b);
        pilula(0, 0, w, h, on ? "Banda ligada" : "Banda desligada", F_19, on ? C_ACCBG : fundo, on ? C_ACCENT : C_SECOND);
    } else {                                                   /* 0x808 / 0x809: banda anterior / proxima */
        int vai = id == 0x808 ? b > 0 : b < 7;
        pilula(0, 0, w, h, id == 0x808 ? "<" : ">", F_28, C_SUNK, vai || b == 0 || b == 7 ? C_ACCENT : C_OFF);
    }
    if (foco) {
        int cheio = id == 0x801 || id == 0x806;
        ui_borda(cheio ? 2 : 0, cheio ? 10 : 0, cheio ? w - 4 : w, cheio ? 54 : h, id == 0x804 ? 12 : (cheio ? 54 : h) / 2 - 2, ed ? 4 : 2, C_ACCENT);
    }
    return 0;
}

static void curva19(const short *p, int esp, u32 cor)
{
    int x0 = 0, y0 = 0;
    for (int i = 0; i < 271; i++) {
        int x = 12 + p[2 * i], y = 340 - p[2 * i + 1];
        if (y < 92) y = 92; else if (y > 324) y = 324;
        if (x > 602) break;
        if (i && x > x0) ui_linha(x0, y0, x, y, esp, cor);
        x0 = x; y0 = y;
    }
}

static void pinta19(void)
{
    static const short FX[] = {32, 108, 165, 222, 298, 355, 412, 488, 545, 602};
    static const char *const FT[] = {"20", "50", "100", "200", "500", "1k", "2k", "5k", "10k", ""};
    static const char *const DB[] = {"+20", "+10", "0", "-10", "-20"};
    int b = banda19(), on = ligado19(0x310 + 4 * b);
    ui_fill(0, 0, 800, 480, C_BG);
    ui_texto(104, 10, 220, 54, "EQ global", F_28, C_PRIMARY, A_ESQ);
    ui_round(4, 82, 606, 276, 16, C_SUNK);
    for (int i = 0; i < 10; i++) {
        ui_fill(FX[i], 96, 1, 228, C_SURFACE);
        ui_texto(FX[i] - 26, 330, 52, 24, FT[i], F_14, C_QUIET, A_CENTRO);
    }
    for (int i = 0; i < 5; i++) {
        ui_fill(32, 120 + 50 * i, 570, 1, i == 2 ? C_RAISED : C_SURFACE);
        ui_texto(36, 120 + 50 * i - 22, 40, 20, DB[i], F_14, C_QUIET, A_ESQ);
    }
    if (on) curva19(CURVA_BANDA(b), 2, COR19[b]);
    curva19(CURVA_EQ, 3, ligado19(0x330) ? C_ACCENT : C_SECOND);
    ui_round(616, 154, 172, 140, 16, C_SURFACE);
    ui_texto(618, 164, 168, 36, BANDA19[b], F_22, on ? COR19[b] : C_SECOND, A_CENTRO);
    for (int i = 0; i < 8; i++) {
        GUI_SetColor(bgr(ligado19(0x310 + 4 * i) ? COR19[i] : i == b ? C_SECOND : C_OFF));
        GUI_AA_FillCircle(639 + i * 18, 214, i == b ? 7 : 4);
    }
    if (c19 && c19[0x2A8] == 5) ui_borda(616, 154, 172, 140, 16, c19[0x2A6] ? 4 : 2, C_ACCENT);
}

__attribute__((used)) void meu_cb19(GuiMsg *m)
{
    if (m->id == WM_PAINT) { pinta19(); return; }
    CB19_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) {
        static const short POS[][5] = {{0x805,612,10,90,54},{0x806,706,0,86,72},{0x807,616,90,172,54},{0x808,622,232,76,54},{0x809,706,232,76,54},{0x80A,616,304,172,54},
            {0x80B,12,370,252,107},{0x80C,274,370,252,107},{0x80D,536,370,252,107}};
        c19 = 0; r19 = r19g = 0;
        for (unsigned i = 0; i < sizeof POS / sizeof *POS; i++) {
            int h = WM_GetDialogItem(m->win, POS[i][0]);
            if (h) WM_SetWindowPos(h, POS[i][1], POS[i][2], POS[i][3], POS[i][4]);
        }
    }
}

__attribute__((used)) void at19(u8 *c)
{
    int w = *(const int *)(c + 0x2A0);
    if (w) {
        c19 = c;
        some(w, 0x802, 0x803); some(w, 0x80E, 0x810);
        for (int id = 0x801; id <= 0x80D; id++) if (id != 0x802 && id != 0x803) poe_skin(WM_GetDialogItem(w, id), skin19);
        u32 h = mistura(mistura(2166136261u, c + 0x2A6, 5), c + 0x310, 0x25);
        u32 g = mistura(mistura(h, (const u8 *)CURVA_EQ, 271 * 4), (const u8 *)CURVA_BANDA(banda19()), 271 * 4);
        if (h != r19) { r19 = h; redesenha(w, 0x801, 0x80D); }
        if (g != r19g) { static const GuiRect R = {0, 80, 799, 362}; r19g = g; WM_InvalidaRet(w, &R); }
    }
    AT19_FABRICA(c);
}

/* ---------- tela 17: Sistema ---------- */
static const char *const ITEM17[4] = {"Zerar ajustes globais", "Zerar patches", "Apagar tudo", "Sobre"};

static int skin17(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win), f = c17 ? c17[0x2A9] : 0, sel = c17 ? c17[0x2AB] : 3;
    u32 fundo = FN(0x80E00BE0, int, int)(win) ? C_RAISED : C_SURFACE;
    ui_fill(0, 0, w, h, id == 0x806 ? C_SURFACE : C_BG);
    if (id == 0x805) {
        pilula(2, 10, w - 4, 54, "<", F_28, fundo, C_ACCENT);
        if (f == 0) ui_borda(2, 10, w - 4, 54, 25, 2, C_ACCENT);
    } else if (id == 0x806) {
        pilula(0, 0, w, h, "Continuar", F_22, C_CLIP, C_BG);
        if (f == 5) ui_borda(0, 0, w, h, h / 2 - 2, 3, C_PRIMARY);
    } else {
        int i = id == 0x809 ? 3 : id - 0x802, s = i == sel;
        ui_round(0, 0, w, h, 16, s ? C_ACCBG : fundo);
        if (s || f == i + 1) ui_borda(0, 0, w, h, 16, s && f == i + 1 ? 4 : 2, C_ACCENT);
        ui_texto(18, 0, w - 24, h, ITEM17[i], F_22, s ? C_ACCENT : C_PRIMARY, A_ESQ);
    }
    return 0;
}

__attribute__((used)) void meu_cb17(GuiMsg *m)
{
    if (m->id == WM_PAINT) {
        static const char *const TX[3][3] = {
            {"Os ajustes do menu Global voltam", "ao padrao de fabrica.", "Os seus patches continuam."},
            {"Os patches de A01-1 a A25-5 voltam", "a ser os de fabrica.", "O que voce salvou neles se perde."},
            {"Todos os dados voltam ao padrao", "de fabrica, incluindo os patches.", "O que voce salvou se perde."}};
        int s = c17 && c17[0x2AB] < 4 ? c17[0x2AB] : 3;
        ui_fill(0, 0, 800, 480, C_BG);
        ui_texto(104, 10, 400, 54, "Sistema", F_28, C_PRIMARY, A_ESQ);
        ui_round(300, 82, 488, 384, 18, C_SURFACE);
        ui_texto(324, 98, 440, 44, s == 3 ? "Ampero II Stage" : ITEM17[s], F_28, s == 3 ? C_PRIMARY : C_CLIP, A_ESQ);
        if (s == 3) {
            ui_texto(324, 150, 100, 32, "Versao", F_22, C_SECOND, A_ESQ);
            ui_texto(424, 150, 340, 32, VersaoFw(), F_22, C_PRIMARY, A_ESQ);
            ui_texto(324, 186, 440, 32, "Visual modificado (nao oficial)", F_19, C_ACCENT, A_ESQ);
            ui_texto(324, 424, 440, 28, "Firmware original: Hotone Audio Co., Ltd.", F_19, C_SECOND, A_ESQ);
        } else for (int i = 0; i < 3; i++) ui_texto(324, 156 + 36 * i, 450, 32, TX[s][i], F_22, i == 2 ? C_ACCENT : C_PRIMARY, A_ESQ);
        return;
    }
    CB17_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) {
        static const short POS[][5] = {{0x802,12,82,276,70},{0x803,12,162,276,70},{0x804,12,242,276,70},{0x809,12,396,276,70},{0x806,600,394,170,56},{0x80A,800,480,180,180}};
        c17 = 0; r17 = 0;
        for (unsigned i = 0; i < sizeof POS / sizeof *POS; i++) {
            int h = WM_GetDialogItem(m->win, POS[i][0]);
            if (h) WM_SetWindowPos(h, POS[i][1], POS[i][2], POS[i][3], POS[i][4]);
        }
    }
}

__attribute__((used)) void at17(u8 *c)
{
    int w = *(const int *)(c + 0x2A0);
    if (w) {
        c17 = c;
        some(w, 0x801, 0x801); some(w, 0x807, 0x808);
        for (int id = 0x802; id <= 0x809; id++) if (id != 0x807 && id != 0x808) poe_skin(WM_GetDialogItem(w, id), skin17);
        u8 v[2] = {c[0x2A9], c[0x2AB]};
        u32 h = mistura(2166136261u, v, 2);
        if (h != r17) { static const GuiRect R = {300, 80, 799, 479}; r17 = h; redesenha(w, 0x802, 0x809); redesenha(w, 0x805, 0x805); WM_InvalidaRet(w, &R); }
    }
    AT17_FABRICA(c);
}
