/* Salvar / renomear, com teclado (tela 16), V1.7.0. Incluido no fim de pedal.c. NAO TESTADO NO APARELHO.
   A fabrica continua tratando toque, texto e gravacao; aqui so muda a pintura. Modos (ctx+0x2BE): 0 salvar patch, 1 renomear,
   2 modelo de cadeia, 3 lista de 30 nomes, 4 favorito (fav_aba.c). Ver docs/ui/TELA-SALVAR.md. */
#define CB16_FABRICA ((void (*)(GuiMsg *))0x80E4ED11u)
#define AT16_FABRICA ((void (*)(u8 *))0x80E1A895u)
#define TECLAS16     ((const char *const *const *)(0x80FB1F98u + 0x338))     /* 4 paginas de 28 textos */
#define CampoTam16   FN(0x00020760, int, int)
#define CampoFundo   FN(0x80E01626, void, int, int, u32)
#define CampoCor     FN(0x80E00406, void, int, int, u32)

static const u8 *c16;
static u32 r16, r16k;
static int tam16;

static int skin16(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win), f = c16 ? c16[0x2BD] : 0;
    int ap = FN(0x80E00BE0, int, int)(win) == 1;
    u32 fundo = ap ? C_RAISED : C_SURFACE;
    if (id == 0x840) { ui_fill(0, 0, w, h, C_BG); return 0; }                     /* aviso de "ja existe": fundo e cartao */
    if (id == 0x841) { ui_fill(0, 0, w, h, C_BG); ui_round(0, 0, w, h, 22, C_SURFACE); ui_borda(0, 0, w, h, 22, 2, C_ACCENT); return 0; }
    if (id == 0x845 || id == 0x846) {
        ui_fill(0, 0, w, h, C_SURFACE);
        pilula(0, 8, w, h - 16, id == 0x845 ? "Nao" : "Sim", F_22, id == 0x845 ? C_RAISED : C_ACCENT, id == 0x845 ? C_PRIMARY : C_BG);
        return 0;
    }
    ui_fill(0, 0, w, h, C_BG);
    if (id == 0x801 || id == 0x802) {
        int s = id == 0x802;
        pilula(2, 10, w - 4, 54, s ? "Salvar" : "<", s ? F_22 : F_28, s ? C_ACCENT : fundo, s ? C_BG : C_ACCENT);
        if (f == s) ui_borda(2, 10, w - 4, 54, 25, s ? 3 : 2, s ? C_PRIMARY : C_ACCENT);
    } else if (id == 0x803 || id == 0x804 || id == 0x805 || id == 0x824) {
        pilula(0, 0, w, h, id == 0x803 ? "<<" : id == 0x804 ? ">>" : id == 0x805 ? "<" : ">", F_28, fundo, C_ACCENT);
    } else if (id >= 0x839 && id <= 0x83E) {
        int i = id - 0x839, s = c16 && c16[0x2C0] == i;
        char b[8] = "Cena 1";
        b[5] = (char)('0' + i);
        pilula(0, 0, w, h, i ? b : "Nome do patch", F_19, s ? C_ACCBG : fundo, s ? C_ACCENT : C_SECOND);
        if (s) ui_borda(0, 0, w, h, h / 2 - 2, 2, C_ACCENT);
    } else {                                                                      /* teclas */
        int pag = c16 && c16[0x2A8] < 4 ? c16[0x2A8] : 0, i = id - 0x806;
        ui_round(0, 0, w, h, 12, ap ? C_ACCENT : i >= 26 ? C_SUNK : C_SURFACE);
        u32 cor = ap ? C_BG : i >= 26 ? C_ACCENT : C_PRIMARY;
        if (id == 0x822) ui_borda(w / 2 - 18, h / 2 - 2, 36, 12, 3, 3, cor);
        else if (id == 0x823) {
            GuiPoint t[3] = {{-12, 0}, {4, -12}, {4, 12}};
            GUI_SetColor(bgr(cor)); GUI_FillPolygon(t, 3, w / 2 - 4, h / 2); ui_fill(w / 2, h / 2 - 3, 18, 6, cor);
        } else ui_texto(0, 0, w, h - 2, TECLAS16[pag][i], i >= 26 ? F_22 : F_28, cor, A_CENTRO);
        if (id == 0x822) ui_fill(w / 2 - 20, h / 2 - 4, 40, 6, ap ? C_ACCENT : C_SUNK);
    }
    return 0;
}

static void pinta16(void)
{
    static const char *const TIT[5] = {"Salvar patch", "Renomear patch", "Salvar modelo", "Salvar Sound Clone", "Renomear favorito"};
    int m = c16 && c16[0x2BE] < 5 ? c16[0x2BE] : 0;
    char b[8];
    ui_fill(0, 0, 800, 480, C_BG);
    ui_texto(104, 10, 380, 54, TIT[m], F_28, C_PRIMARY, A_ESQ);
    if (c16 && m < 4) {
        int x = m == 1 ? 12 : 168, w = 800 - 2 * x, n = *(const int *)(c16 + 0x2AC);
        ui_round(x, 78, w, 54, 16, C_SURFACE);
        if (m < 2) {
            const char *num = PresetTexto(n), *nome = PresetNome(n);
            GUI_SetFont(FONT_ASCII_32B);
            int a = GUI_GetStringDistX(num);
            GUI_SetFont(FONT_ASCII_25);
            int l = GUI_GetStringDistX(nome), p = x + (w - a - 14 - l) / 2;
            if (p < x + 8) p = x + 8;
            ui_texto(p, 78, a + 4, 52, num, F_28, C_ACCENT, A_ESQ);
            ui_texto(p + a + 14, 78, x + w - p - a - 18, 52, nome, F_22, C_SECOND, A_ESQ);
        } else {
            inteiro(b, m == 2 ? *(const short *)(c16 + 0x2B4) - 4 : c16[0x2B8] + 1);
            ui_texto(x, 78, w, 52, b, F_28, C_ACCENT, A_CENTRO);
        }
    }
    inteiro(b, tam16);
    ui_texto(540, 10, 100, 54, b, F_19, C_QUIET, A_DIR);                          /* letras usadas */
}

__attribute__((used)) void meu_cb16(GuiMsg *m)
{
    if (m->id == WM_PAINT) { pinta16(); return; }
    CB16_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) {
        static const short POS[][5] = {{0x802,650,0,138,72},{0x803,12,78,72,54},{0x805,90,78,72,54},{0x824,638,78,72,54},{0x804,716,78,72,54},
            {0x839,12,138,196,48},{0x83A,214,138,110,48},{0x83B,330,138,110,48},{0x83C,446,138,110,48},{0x83D,562,138,110,48},{0x83E,678,138,110,48},
            {0x833,12,194,776,58}};
        c16 = 0; r16 = r16k = 0; tam16 = 0;
        for (unsigned i = 0; i < sizeof POS / sizeof *POS; i++) {
            int h = WM_GetDialogItem(m->win, POS[i][0]);
            if (h) WM_SetWindowPos(h, POS[i][1], POS[i][2], POS[i][3], POS[i][4]);
        }
        for (int id = 0x806; id <= 0x823; id++) {
            int h = WM_GetDialogItem(m->win, id);
            if (h) WM_SetWindowPos(h, WM_GetWindowOrgX(h), WM_GetWindowOrgY(h) < 330 ? 262 : WM_GetWindowOrgY(h) < 396 ? 334 : 406, 72, 66);
        }
        int h = WM_GetDialogItem(m->win, 0x833);
        if (h) { CampoFundo(h, 0, bgr(C_SURFACE)); CampoCor(h, 0, bgr(C_PRIMARY)); }
        h = WM_GetDialogItem(m->win, 0x843); if (h) FN(0x80E00492, void, int, const char *)(h, "Atencao");
        h = WM_GetDialogItem(m->win, 0x844); if (h) FN(0x80E00492, void, int, const char *)(h, "Ja existe um Sound Clone aqui.\nSubstituir pelo novo?");
    }
}

__attribute__((used)) void at16(u8 *c)
{
    int w = *(const int *)(c + 0x2A0);
    if (w) {
        c16 = c;
        some(w, 0x831, 0x832); some(w, 0x834, 0x838);
        for (int id = 0x801; id <= 0x846; id++)
            if (id <= 0x824 || (id >= 0x839 && id <= 0x83E) || id == 0x840 || id == 0x841 || id >= 0x845) poe_skin(WM_GetDialogItem(w, id), skin16);
        int campo = WM_GetDialogItem(w, 0x833), t = campo ? CampoTam16(campo) - 1 : 0;                /* conta o fim do texto */
        u8 v[4] = {c[0x2BD], c[0x2C0], c[0x2BE], (u8)t};
        u32 h = mistura(mistura(mistura(2166136261u, v, 4), c + 0x2AC, 4), c + 0x2B4, 5);
        if (t < 0) t = 0;
        tam16 = t;
        if (h != r16) {
            static const GuiRect R = {0, 0, 799, 256};
            r16 = h; WM_InvalidaRet(w, &R); redesenha(w, 0x801, 0x805); redesenha(w, 0x824, 0x824); redesenha(w, 0x833, 0x833); redesenha(w, 0x839, 0x83E);
        }
        if (c[0x2A8] != r16k) { r16k = c[0x2A8]; redesenha(w, 0x806, 0x823); }
    }
    AT16_FABRICA(c);
}
