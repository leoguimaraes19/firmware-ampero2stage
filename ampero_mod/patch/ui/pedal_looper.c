/* Looper (tela 22) e botoes do looper (tela 27), V1.7.0. Incluido no fim de pedal.c. NAO TESTADO NO APARELHO.
   A fabrica continua tratando toque, footswitches, knobs, LEDs e o loop; aqui so muda a pintura.
   Ver docs/ui/TELA-LOOPER.md. */
#define CB22_FABRICA ((void (*)(GuiMsg *))0x80E4B9B5u)
#define CB27_FABRICA ((void (*)(GuiMsg *))0x80E51905u)
#define LpEstado   FN(0x80E00ABE, int, short *)                 /* 0 vazio, 1 grava, 2 toca, 3 sobrepoe, 4 parado, 5 apagado */
#define LpTotal    FN(0x80E00BCC, void, short *)                /* decimos de segundo; maximo 600 */
#define LpPosicao  FN(0x80E00BD6, void, short *)
#define FuncaoLp   FN(0x80E001D6, int, int)                     /* funcao do botao 0..4: 0x2A..0x31 */

static struct { short est, pos, total, patch; u8 meia, rev, bat, foco, edita, pag; } L22;
static const u8 *c22, *c27;

static const char *nome_lp(int cod)
{
    static const char *const N[8] = {"Gravar/Tocar", "Parar/Limpar", "1/2 veloc.", "Reverso", "Efeitos", "Desf./Refazer", "Bateria", "Sair"};
    return cod >= 0x2A && cod <= 0x31 ? N[cod - 0x2A] : "";
}

static void segundos(char *b, int dec)                          /* 123 -> "12.3s" */
{
    int n = 0;
    inteiro(b, dec / 10);
    while (b[n]) n++;
    b[n++] = '.'; b[n++] = (char)('0' + dec % 10); b[n++] = 's'; b[n] = 0;
}

static u32 cor_lp(void) { return L22.est == 1 ? C_CLIP : L22.est == 2 ? C_TUNED : L22.est == 3 ? C_WARN : L22.est == 4 ? C_SECOND : C_OFF; }

/* icone do botao do looper, centrado em cx,cy */
static void icone_lp(int cod, int cx, int cy, u32 cor)
{
    GuiPoint dir[3] = {{-8, -10}, {10, 0}, {-8, 10}}, esq[3] = {{8, -9}, {-8, 0}, {8, 9}};
    switch (cod) {
    case 0x2A:
        GUI_SetColor(bgr(cor)); GUI_AA_FillCircle(cx - 16, cy, 10);
        GUI_FillPolygon(dir, 3, cx + 16, cy);
        break;
    case 0x2B: ui_fill(cx - 10, cy - 10, 20, 20, cor); break;
    case 0x2C: ui_texto(cx - 40, cy - 18, 80, 36, "1/2", F_28, cor, A_CENTRO); break;
    case 0x2D: GUI_SetColor(bgr(cor)); GUI_FillPolygon(esq, 3, cx - 8, cy); GUI_FillPolygon(esq, 3, cx + 8, cy); break;
    case 0x2E: ui_texto(cx - 40, cy - 18, 80, 36, "FX", F_28, cor, A_CENTRO); break;
    case 0x2F:
        ui_fill(cx - 22, cy - 2, 44, 4, cor);
        GUI_SetColor(bgr(cor)); GUI_FillPolygon(esq, 3, cx - 20, cy); GUI_FillPolygon(dir, 3, cx + 18, cy);
        break;
    case 0x30:
        ui_borda(cx - 16, cy - 8, 32, 20, 6, 3, cor);
        ui_linha(cx - 18, cy - 16, cx - 4, cy - 7, 3, cor); ui_linha(cx + 18, cy - 16, cx + 4, cy - 7, 3, cor);
        break;
    case 0x31:
        ui_borda(cx - 18, cy - 12, 20, 24, 4, 3, cor); ui_fill(cx - 6, cy - 2, 18, 4, cor);
        GUI_SetColor(bgr(cor)); GUI_FillPolygon(dir, 3, cx + 14, cy);
        break;
    }
}

static int skin22(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win), f = L22.foco;
    int foco = id == 0x810 ? f == 0 : id == 0x814 ? f == 2 : id >= 0x815 && id <= 0x819 ? f == id - 0x812 : id >= 0x81A && f == id - 0x812;
    u32 fundo = FN(0x80E00BE0, int, int)(win) ? C_RAISED : C_SURFACE;
    ui_fill(0, 0, w, h, C_BG);
    if (id == 0x810 || id == 0x814) {
        pilula(2, 10, w - 4, 54, id == 0x810 ? "<" : "Editar botoes", id == 0x810 ? F_28 : F_19, fundo, id == 0x810 ? C_ACCENT : C_PRIMARY);
        if (foco) ui_borda(2, 10, w - 4, 54, 25, 2, C_ACCENT);
    } else if (id >= 0x811 && id <= 0x813) {                   /* faixa do patch: < nome > (arrastar no meio troca, como na fabrica) */
        if (id == 0x813) {
            int n = L22.patch;
            const char *num = PresetTexto(n);
            GUI_SetFont(FONT_ASCII_32B);
            int a = GUI_GetStringDistX(num);
            GUI_SetFont(FONT_ASCII_25);
            int b = GUI_GetStringDistX(PresetNome(n)), x = (w - a - 14 - b) / 2;
            if (x < 4) x = 4;
            ui_fill(0, 0, w, h, C_SURFACE);
            ui_texto(x, 0, a + 4, h - 8, num, F_28, C_ACCENT, A_ESQ);
            ui_texto(x + a + 14, 0, w - x - a - 16, h - 8, PresetNome(n), F_22, C_PRIMARY, A_ESQ);
            ui_fill(10, h - 6, w - 20, 3, C_RAISED);
            ui_fill(10 + (w - 40) * (n < 0 ? 0 : n > 299 ? 299 : n) / 299, h - 7, 20, 5, C_ACCENT);
        } else {
            ui_round(id == 0x811 ? 0 : -30, 0, w + 30, h, 16, fundo);
            ui_texto(0, 0, w, h - 2, id == 0x811 ? "<" : ">", F_28, C_ACCENT, A_CENTRO);
        }
        if (f == 1) {
            ui_fill(0, 0, w, 2, C_ACCENT); ui_fill(0, h - 2, w, 2, C_ACCENT);
        }
    } else if (id >= 0x815 && id <= 0x819) {
        int i = id - 0x815, cod = FuncaoLp(i), on = 0;
        char n[2] = {(char)('1' + i), 0};
        u32 cor = C_PRIMARY;
        if (cod == 0x2A) { on = L22.est >= 1 && L22.est <= 3; if (on) cor = cor_lp(); }
        else if (cod == 0x2B) on = L22.est == 4; else if (cod == 0x2C) on = L22.meia; else if (cod == 0x2D) on = L22.rev; else if (cod == 0x30) on = L22.bat;
        if (on && cod != 0x2A) cor = C_ACCENT;
        ui_round(0, 0, w, h, 16, on && cod != 0x2A ? C_ACCBG : fundo);
        if (on || foco) ui_borda(0, 0, w, h, 16, 2, on ? cor : C_ACCENT);
        ui_texto(12, 4, 20, 26, n, F_19, C_SECOND, A_ESQ);
        icone_lp(cod, w / 2, h / 2 - 8, cor);
        ui_texto(4, h - 36, w - 8, 28, nome_lp(cod), F_19, cor, A_CENTRO);
    } else if (id == 0x81A || id == 0x81E) {
        int ativo = (id == 0x81A) == (L22.pag != 0);
        pilula(4, 8, w - 8, 78, id == 0x81A ? "<" : ">", F_28, C_SUNK, ativo ? C_ACCENT : C_OFF);
        if (foco) ui_borda(4, 8, w - 8, 78, 22, 2, C_ACCENT);
    } else {
        UiParam p;
        le_param_de(win, &p);
        copia(p.rotulo, id == 0x81B ? (L22.pag ? "Posicao" : "Nivel de gravacao") : L22.pag ? "Cadeia" : "Nivel do loop", sizeof p.rotulo);
        p.usado = 1;
        desenha_cartao(&p, 2, w, C_ACCENT);
        if (foco) ui_borda(2, 2, w - 4, 90, 18, L22.edita ? 4 : 2, C_ACCENT);
    }
    return 0;
}

static void pinta22(void)
{
    static const char *const EST[6] = {"Vazio", "Gravando", "Tocando", "Gravando por cima", "Parado", "Vazio"};
    int vazio = L22.est == 0 || L22.est >= 5, t = L22.est == 1 ? L22.total : L22.pos;
    int larg = vazio ? 0 : L22.est == 1 ? 744 * L22.total / 600 : L22.total > 0 ? 744 * L22.pos / L22.total : 0;
    char b[16];
    u32 cor = cor_lp();
    ui_fill(0, 0, 800, 480, C_BG);
    ui_texto(104, 10, 300, 54, "Looper", F_28, C_PRIMARY, A_ESQ);
    ui_round(12, 78, 776, 92, 18, C_SURFACE);
    segundos(b, vazio ? 0 : t);
    ui_texto(28, 80, 190, 66, b, F_46, vazio ? C_OFF : cor, A_ESQ);
    ui_texto(226, 82, 300, 34, EST[L22.est < 0 || L22.est > 5 ? 0 : L22.est], F_28, vazio ? C_SECOND : cor, A_ESQ);
    if (vazio || L22.est == 1) copia(b, "maximo 60 s", sizeof b);
    else { copia(b, "de ", sizeof b); segundos(b + 3, L22.total); }
    ui_texto(226, 114, 200, 26, b, F_19, C_QUIET, A_ESQ);
    ui_texto(520, 84, 110, 28, "Bateria", F_19, L22.bat ? C_ACCENT : C_OFF, A_CENTRO);
    ui_texto(630, 84, 90, 28, "Reverso", F_19, L22.rev ? C_ACCENT : C_OFF, A_CENTRO);
    ui_texto(720, 84, 60, 28, "1/2", F_19, L22.meia ? C_ACCENT : C_OFF, A_CENTRO);
    ui_fill(28, 150, 744, 8, C_RAISED);
    if (larg > 744) larg = 744;
    ui_fill(28, 150, larg, 8, cor);
}

__attribute__((used)) void meu_cb22(GuiMsg *m)
{
    if (m->id == WM_PAINT) { pinta22(); return; }
    CB22_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) {
        static const short POS[][5] = {{0x810,12,0,76,72},{0x814,590,0,198,72},{0x811,12,180,60,58},{0x813,72,180,656,58},{0x812,728,180,60,58},
            {0x815,12,250,148,110},{0x816,169,250,148,110},{0x817,326,250,148,110},{0x818,483,250,148,110},{0x819,640,250,148,110},
            {0x81A,6,370,58,107},{0x81B,68,370,330,107},{0x81D,402,370,330,107},{0x81E,736,370,58,107}};
        memset(&L22, 0, sizeof L22); L22.foco = 0xFF;
        for (unsigned i = 0; i < sizeof POS / sizeof *POS; i++) {
            int h = WM_GetDialogItem(m->win, POS[i][0]);
            if (h) WM_SetWindowPos(h, POS[i][1], POS[i][2], POS[i][3], POS[i][4]);
        }
    }
}

static void redesenha(int w, int a, int b) { for (; a <= b; a++) { int h = WM_GetDialogItem(w, a); if (h && WM_IsVisible(h)) WM_InvalidateWindow(h); } }
static void some(int w, int a, int b) { for (; a <= b; a++) { int h = WM_GetDialogItem(w, a); if (h && WM_IsVisible(h)) WM_HideWindow(h); } }

__attribute__((used)) int exec22(const u8 *c)
{
    int w = *(const int *)(c + 0x2A0);
    if (w) {
        c22 = c;
        some(w, 0x801, 0x808); some(w, 0x81C, 0x81C); some(w, 0x821, 0x821);
        for (int id = 0x810; id <= 0x81E; id++) if (id != 0x81C) poe_skin(WM_GetDialogItem(w, id), skin22);
        short est = 0, pos = 0, total = 0, patch = *(const short *)(c + 0x2C0);
        LpEstado(&est); LpPosicao(&pos); LpTotal(&total);
        u8 meia = c[0x2D0] == 1, rev = c[0x2D4] == 1, bat = c[0x2E1] == 1;
        int muda = est != L22.est || meia != L22.meia || rev != L22.rev || bat != L22.bat;
        if (muda || pos != L22.pos || total != L22.total) {
            static const GuiRect R = {12, 78, 787, 169};
            L22.est = est; L22.pos = pos; L22.total = total; L22.meia = meia; L22.rev = rev; L22.bat = bat;
            WM_InvalidaRet(w, &R);
            if (muda) redesenha(w, 0x815, 0x819);
        }
        if (patch != L22.patch) { L22.patch = patch; redesenha(w, 0x813, 0x813); }
        if (c[0x2B6] != L22.foco || c[0x2BA] != L22.edita || c[0x2ED] != L22.pag) {
            L22.foco = c[0x2B6]; L22.edita = c[0x2BA]; L22.pag = c[0x2ED];
            redesenha(w, 0x810, 0x81E);
        }
    }
    return GUI_Exec();
}
__attribute__((used, naked)) int meu_exec22(void) { __asm__("mov r0, r4\n b exec22"); }

/* ---------- tela 27: funcao de cada botao do looper ---------- */
static u32 resumo27;
static int skin27(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win), f = c27 ? c27[0x2AA] : 0, fs = c27 ? c27[0x2AC] - 1 : 0;
    int foco = f == (id <= 0x815 ? id - 0x810 : id - 0x811);
    u32 fundo = FN(0x80E00BE0, int, int)(win) ? C_RAISED : C_SURFACE;
    ui_fill(0, 0, w, h, C_BG);
    if (id == 0x810) {
        pilula(2, 10, w - 4, 54, "<", F_28, fundo, C_ACCENT);
        if (foco) ui_borda(2, 10, w - 4, 54, 25, 2, C_ACCENT);
    } else if (id <= 0x815) {
        int i = id - 0x811, s = i == fs;
        char n[2] = {(char)('1' + i), 0};
        ui_round(0, 0, w, h, 16, s ? C_ACCBG : fundo);
        if (s || foco) ui_borda(0, 0, w, h, 16, s && foco ? 4 : 2, C_ACCENT);
        ui_texto(0, 12, w, 40, n, F_28, s ? C_ACCENT : C_SECOND, A_CENTRO);
        ui_texto(4, 56, w - 8, 28, nome_lp(FuncaoLp(i)), F_19, s ? C_ACCENT : C_PRIMARY, A_CENTRO);
    } else {
        int cod = 0x2A + id - 0x817, s = fs >= 0 && fs < 5 && FuncaoLp(fs) == cod;
        ui_round(0, 0, w, h, 14, s ? C_ACCBG : fundo);
        if (s || foco) ui_borda(0, 0, w, h, 14, s && foco ? 4 : 2, C_ACCENT);
        icone_lp(cod, w / 2, 25, s ? C_ACCENT : C_SECOND);
        ui_texto(4, 42, w - 8, 28, nome_lp(cod), F_19, s ? C_ACCENT : C_PRIMARY, A_CENTRO);
    }
    return 0;
}

__attribute__((used)) void meu_cb27(GuiMsg *m)
{
    if (m->id == WM_PAINT) {
        ui_fill(0, 0, 800, 480, C_BG);
        ui_texto(104, 10, 660, 54, "Botoes do looper", F_28, C_PRIMARY, A_ESQ);
        ui_texto(16, 204, 768, 30, "Escolha a funcao do botao marcado:", F_19, C_SECOND, A_ESQ);
        return;
    }
    CB27_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) {
        resumo27 = 0;
        for (int i = 0; i < 8; i++) {
            int h = WM_GetDialogItem(m->win, 0x817 + i);
            if (h) WM_SetWindowPos(h, 12 + i % 4 * 196, 246 + i / 4 * 84, 188, 74);
        }
    }
}

__attribute__((used)) int exec27(const u8 *c)
{
    int w = *(const int *)(c + 0x2A0);
    if (w) {
        c27 = c;
        some(w, 0x801, 0x801); some(w, 0x816, 0x816); some(w, 0x830, 0x831);
        for (int id = 0x810; id <= 0x81E; id++) if (id != 0x816) poe_skin(WM_GetDialogItem(w, id), skin27);
        u8 v[7] = {c[0x2AA], c[0x2AC]};
        for (int i = 0; i < 5; i++) v[2 + i] = (u8)FuncaoLp(i);
        u32 h = mistura(2166136261u, v, 7);
        if (h != resumo27) { resumo27 = h; redesenha(w, 0x810, 0x81E); }
    }
    return GUI_Exec();
}
__attribute__((used, naked)) int meu_exec27(void) { __asm__("mov r0, r4\n b exec27"); }
