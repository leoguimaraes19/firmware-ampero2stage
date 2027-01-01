/* Afinador (tela 10), V1.7.0. Incluido no fim de pedal.c. NAO TESTADO NO APARELHO. Ver docs/ui/TELA-AFINADOR.md.
   A fabrica continua lendo a nota e tratando toque, knobs e saida; aqui so muda a pintura. O medidor de fabrica
   desenha direto na tela, por isso as 2 chamadas dele viram meu_medidor10 (nao faz nada). */
#define CB10_FABRICA ((void (*)(GuiMsg *))0x80E506F9u)
#define TunerModo    FN(0x80E00FDC, int, void)                 /* 0 Mute, 1 Thru, 2 Bypass, 3 Hi-Prec */
#define TunerLinkVol FN(0x80E01018, int, void)
#define WM_InvalidaRet FN(0x00038488, void, int, const GuiRect *)
#define FONT_NOTA    ((const void *)0x80FCDDB4)                 /* letras A..G e # grandes, da propria tela */

/* resumo do que esta na tela: nota 0 = sem sinal */
static struct { char nota; u8 sust, est; short x; } T10;       /* est: 0 sem sinal, 1 afinado, 2 perto, 3 longe */
static u8 foco10 = 0xFF, edita10;

static void texto_nota(int x, int y, int w, int h, char c, u32 cor)
{
    char t[2] = {c, 0};
    GuiRect r = {(short)x, (short)y, (short)(x + w - 1), (short)(y + h - 1)};
    GUI_SetFont(FONT_NOTA); GUI_SetTextMode(GUI_TM_TRANS); GUI_SetColor(bgr(cor));
    GUI_DispStringInRect(t, &r, GUI_TA_HCENTER | GUI_TA_VCENTER);
}

static int skin10(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win);
    int foco = (id == 0x812 && foco10 == 0) || (id == 0x814 && foco10 == 1) || (id == 0x810 && foco10 == 2) || (id == 0x811 && foco10 == 3);
    u32 fundo = FN(0x80E00BE0, int, int)(win) ? C_RAISED : C_SURFACE;
    ui_fill(0, 0, w, h, C_BG);
    if (id == 0x812) {
        pilula(2, 10, w - 4, 54, "<", F_28, fundo, C_ACCENT);
        if (foco) ui_borda(2, 10, w - 4, 54, 25, 2, C_ACCENT);
    } else if (id == 0x814) {
        int on = TunerLinkVol() != 0;
        pilula(2, 10, w - 4, 54, on ? "Link VOL: ligado" : "Link VOL: desligado", F_17, on ? C_ACCBG : fundo, on ? C_ACCENT : C_SECOND);
        if (foco) ui_borda(2, 10, w - 4, 54, 25, 2, C_ACCENT);
    } else {
        UiParam p;
        le_param_de(win, &p);
        copia(p.rotulo, id == 0x810 ? "Referencia" : "Modo de saida", sizeof p.rotulo);
        desenha_cartao(&p, 2, w, C_ACCENT);
        if (foco) ui_borda(2, 2, w - 4, 90, 18, edita10 ? 4 : 2, C_ACCENT);
    }
    return 0;
}

enum { Y10 = 266, R10 = 34, B10 = 24, L10 = 340 };             /* linha, alvo, bolinha e meio curso */
static void disco10(int x, int r, u32 cor) { GUI_SetColor(bgr(cor)); GUI_AA_FillCircle(x, Y10, r); }

static void vizinha10(int n, int x, int alinha)                /* n = semitom a partir do do */
{
    static const char NOTAS[] = "C C#D D#E F F#G G#A A#B ";
    n = (n + 12) % 12;
    char t[3] = {NOTAS[2 * n], NOTAS[2 * n + 1] == '#' ? '#' : 0, 0};
    ui_texto(x, 128, 120, 54, t, F_34, C_OFF, alinha);
}

static void pinta10(void)
{
    static const char *const TXT[4] = {"Toque uma corda", "Afinado", 0, 0};
    static const u32 COR[4] = {C_QUIET, C_TUNED, C_WARN, C_CLIP};
    static const u8 SEMI[7] = {9, 11, 0, 2, 4, 5, 7};          /* A..G */
    u32 cor = COR[T10.est], alvo = T10.est == 1 ? cor : C_SECOND;
    ui_fill(0, 0, 800, 480, C_BG);
    ui_texto(104, 10, 420, 54, "Afinador", F_28, C_PRIMARY, A_ESQ);
    if (T10.est) {
        int n = SEMI[T10.nota - 'A'] + T10.sust;
        texto_nota(320, 82, 160, 140, T10.nota, cor);
        if (T10.sust) texto_nota(482, 84, 60, 56, '#', cor);
        vizinha10(n + 11, 40, A_ESQ); vizinha10(n + 1, 640, A_DIR);
    } else
        ui_fill(376, 148, 48, 8, C_OFF);
    ui_round(400 - L10 - B10, Y10 - 2, 2 * (L10 + B10), 4, 2, T10.est == 1 ? cor : C_EDGE);
    disco10(400, R10, alvo); disco10(400, R10 - 3, C_BG);
    if (T10.est) disco10(T10.x, B10, cor);
    ui_texto(200, 312, 400, 44, T10.est < 2 ? TXT[T10.est] : T10.x < 400 ? "Baixo: aperte a corda" : "Alto: afrouxe a corda", F_28, cor, A_CENTRO);
}

__attribute__((used)) void meu_cb10(GuiMsg *m)
{
    if (m->id == WM_PAINT) { pinta10(); return; }
    CB10_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) {
        static const short POS[][5] = {{0x812,12,0,76,72},{0x814,588,0,200,72},{0x810,10,370,256,107},{0x811,534,370,256,107}};
        memset(&T10, 0, sizeof T10); foco10 = 0xFF;
        for (unsigned i = 0; i < sizeof POS / sizeof *POS; i++) {
            int h = WM_GetDialogItem(m->win, POS[i][0]);
            if (h) WM_SetWindowPos(h, POS[i][1], POS[i][2], POS[i][3], POS[i][4]);
        }
    }
}

__attribute__((used)) void meu_medidor10(void) {}

__attribute__((used)) int exec10(const u8 *c)                  /* c = contexto da tela 10 (r4 da atualiza) */
{
    static const short SOME[] = {0x801, 0x802, 0x803, 0x804, 0x813}, MEUS[] = {0x810, 0x811, 0x812, 0x814};
    int w = *(const int *)(c + 0x2A0);
    if (w) {
        for (unsigned i = 0; i < sizeof SOME / 2; i++) { int h = WM_GetDialogItem(w, SOME[i]); if (h && WM_IsVisible(h)) WM_HideWindow(h); }
        for (unsigned i = 0; i < sizeof MEUS / 2; i++) poe_skin(WM_GetDialogItem(w, MEUS[i]), skin10);
        /* +0x2A8 letra ASCII (0xFF = nada), +0x2AA sustenido, +0x2BC desvio (float); escala da fabrica: +-100 = ponta,
           e no Hi-Prec o desvio conta em dobro (0x80E3F7C0) */
        int n = *(const short *)(c + 0x2A8), dobro = TunerModo() == 3, v = fx16(*(const u32 *)(c + 0x2BC)) * (dobro ? 2 : 1);
        int m = v < 0 ? -v : v, est = 0, x = 400;
        if (n >= 'A' && n <= 'G') {
            est = m <= (dobro ? 5 : 10) * 16 ? 1 : m <= 40 * 16 ? 2 : 3;
            if (v > 1600) v = 1600;
            if (v < -1600) v = -1600;
            x = 400 + v * L10 / 1600;
        } else n = 0;
        int sust = n && c[0x2AA] == 1;
        if (n != T10.nota || sust != T10.sust || est != T10.est) {
            static const GuiRect R = {30, 76, 770, 230};
            T10.nota = (char)n; T10.sust = (u8)sust;
            WM_InvalidaRet(w, &R);
        }
        if (x != T10.x || est != T10.est) {
            static const GuiRect R = {20, 230, 780, 358};
            T10.x = (short)x; T10.est = (u8)est;
            WM_InvalidaRet(w, &R);
        }
        if (c[0x2B1] != foco10 || c[0x2B3] != edita10) {
            foco10 = c[0x2B1]; edita10 = c[0x2B3];
            for (unsigned i = 0; i < sizeof MEUS / 2; i++) WM_InvalidateWindow(WM_GetDialogItem(w, MEUS[i]));
        }
    }
    return GUI_Exec();
}
__attribute__((used, naked)) int meu_exec10(void) { __asm__("mov r0, r4\n b exec10"); }
