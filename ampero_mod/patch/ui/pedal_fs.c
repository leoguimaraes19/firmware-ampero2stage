/* Footswitches, V1.7.0. Incluido no fim de pedal.c. NAO TESTADO NO APARELHO.
   1) tela 2 no modo Stomp: os cartoes de fabrica (toque curto = acao, longo = ajustes) recebem a nossa pintura;
   2) tela 5 (FS SETTINGS): funcao de cada footswitch. Ver docs/ui/TELA-FS.md. */

#define FuncaoFs    FN(0x80E0074E, int, int)
/* textos do firmware (ingles) -> portugues; o que nao estiver aqui (cena renomeada, "B2\nDLY") fica como veio */
static const char *traduz_fs(const char *t, char *b, int max)
{
    static const char *const T[][2] = {{"Bank-", "Banco -"}, {"Bank+", "Banco +"}, {"Tap\nTempo", "Tap\nTempo"},
        {"Tuner", "Afinador"}, {"OFF", "Nenhuma"}};
    for (unsigned i = 0; i < sizeof T / sizeof T[0]; i++) {
        int k = 0;
        while (t[k] && t[k] == T[i][0][k]) k++;
        if (t[k] == T[i][0][k]) return T[i][1];
    }
    const char *c = "Scene ";
    int k = 0;
    while (k < 6 && t[k] == c[k]) k++;
    if (k < 6) return t;
    copia(b, "Cena ", max); copia(b + 5, t + 6, max - 5);
    return b;
}

/* ---------- tela 2, modo Stomp ---------- */
/* ladrilhos no arranjo fisico do pedal: 6 e 7 em cima, 1 a 5 embaixo; o painel do patch ocupa as 3 colunas da esquerda */
enum { FY1 = 78, FY2 = 218, FH = 136, FP = 160 };
static const short FS_POS[][5] = {{0x801,10,402,256,78},{0x802,272,402,256,78},{0x803,534,402,256,78},
    {0x814,2,357,250,42},{0x815,256,357,190,42},{0x80C,528,357,132,42},{0x80D,664,357,132,42},
    {0x81C,2,FY2,156,FH},{0x81D,2+FP,FY2,156,FH},{0x81E,2+2*FP,FY2,156,FH},{0x81F,2+3*FP,FY2,156,FH},{0x820,2+4*FP,FY2,156,FH},
    {0x821,2+3*FP,FY1,156,FH},{0x822,2+4*FP,FY1,156,FH}};
static u32 resumo_fs;
static int foco_fs;

/* "B2\nDLY" (posicao e categoria) -> slot; -1 se nao for esse formato ou se a categoria nao bater */
static int slot_do_texto(const char *t, UiSlot *e)
{
    if ((t[0] != 'A' && t[0] != 'B') || t[1] < '1' || t[1] > '6' || t[2] != '\n') return -1;
    int s = SlotDaPos((t[0] - 'A') * 6 + t[1] - '1'), c = le_slot(s, e), k = 0;
    if (c < 0) return -1;
    const char *r = c < K_N ? ui_cat_nome[c] : RotuloCat(c);
    while (r[k] && r[k] == t[3 + k]) k++;
    return r[k] || t[3 + k] ? -1 : s;
}

/* cartao de fabrica: +0 cor do texto (apagada = desligado), +0x10 cor do LED, +0x18 texto (ate 2 linhas).
   Liga/desliga bloco: cheio da cor do efeito quando ligado, tom escuro dela quando desligado. Cena: amarelo, como na barra.
   Acoes sem estado (banco, tap, afinador...): escuro, so o numero e o ponto na cor do LED. */
static void pinta_ladrilho(int win, int i, int w, int h, int foco)
{
    u32 ub[44];
    UiSlot e;
    char b[32], n[2] = {(char)('1' + i), 0};
    memset(ub, 0, sizeof ub);
    GetUserData(win, ub, 0x9C);
    const u8 *u = (const u8 *)ub;
    const char *cru = (const char *)u + 0x18, *t = traduz_fs(cru, b, sizeof b);
    int f = (signed char)FuncaoFs(i), on = u[0] >= 0x80, cat = -1, estado = 0;
    u32 led = (u32)u[0x10] << 16 | (u32)u[0x11] << 8 | u[0x12], cor = led, fundo = C_SURFACE, ct = C_PRIMARY, cn = led;
    e.usado = 0;
    if (f >= 27 && f <= 31) { estado = 1; cor = C_SCENE; }
    else if (f == 0xC || (f >= 0x20 && f <= 0x25)) {
        estado = 1;
        if (slot_do_texto(cru, &e) >= 0) { cat = e.cat; cor = cor_cat(cat); t = e.nome; }
    }
    if (f == -1) { fundo = C_SUNK; ct = cn = C_OFF; }
    else if (estado && on) { fundo = cor; ct = cn = (cor >> 16) * 3 + (cor >> 8 & 0xFF) * 6 + (cor & 0xFF) < 1000 ? C_PRIMARY : C_ONFILL; }
    else if (estado) { fundo = cat >= 0 ? fundo_cat(cat) : 0x181818; ct = 0xC8C8C8; cn = cat >= 0 ? cor : C_SECOND; }
    if (FN(0x80E00BE0, int, int)(win)) { fundo = C_RAISED; ct = cn = C_PRIMARY; }
    ui_round(0, 0, w, h, UI_RAIO, fundo);
    ui_texto(12, 4, 50, 52, n, F_46, cn, A_ESQ);
    if (cat >= 0) ui_icone(cat, w - 58, 6, 50, 48, ct);
    else if (!estado && f != -1) ui_round(w - 28, 16, 14, 14, 4, led);
    char l[40];                                                /* "Tap\nTempo" vira uma frase; a quebra e por largura */
    int k = 0;
    for (; t[k] && k < 39; k++) l[k] = t[k] == '\n' ? ' ' : t[k];
    l[k] = 0;
    if (estado && cat < 0 && (f < 27 || f > 31)) {                         /* varios blocos: "A3 DRV A4 AMP ..." -> "DRV + AMP + ..." */
        int r = 0, o = 0;
        while (l[r]) {
            if ((l[r] == 'A' || l[r] == 'B') && l[r + 1] >= '1' && l[r + 1] <= '6' && l[r + 2] == ' ' && (!r || l[r - 1] == ' ')) {
                r += 3;
                if (o) { l[o++] = '+'; l[o++] = ' '; }         /* cabe: no lugar de "A3 " */
            } else if (l[r] == '.' && o && l[o - 1] == ' ') { l[o++] = '+'; break; }
            else l[o++] = l[r++];
        }
        l[o] = 0;
    }
    ui_paragrafo(12, ui_largura(l, F_22) > w - 20 ? 72 : 98, w - 20, 28, 2, l, ct);
    if (foco) ui_borda(0, 0, w, h, UI_RAIO, 3, estado && on ? C_PRIMARY : C_ACCENT);
}

static int skin_fs(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win), foco = *(int *)(CTX + 0x31C) == id;
    u32 fundo = FN(0x80E00BE0, int, int)(win) ? C_RAISED : C_SURFACE;
    ui_fill(0, 0, w, h, C_BG);
    if (id >= 0x801 && id <= 0x803) {                          /* knob: mais baixo que o das outras telas */
        UiParam p;
        le_param_de(win, &p);
        ui_round(0, 0, w, h - 2, UI_RAIO, p.usado ? fundo : C_SUNK);
        if (p.usado) {
            ui_texto(12, 7, w - 84, 20, p.rotulo, F_17, C_SECOND, A_ESQ);
            ui_texto(12, 29, w - 84, 42, p.valor, F_28, C_PRIMARY, A_ESQ);
            mini_knob(w - 38, 40, 25, p.fracao_mil, p.cor ? p.cor : C_ACCENT);
        }
        if (foco) ui_borda(0, 0, w, h - 2, UI_RAIO, 2, C_ACCENT);
        return 0;
    }
    if (id < 0x81C) {
        int exp = id == 0x80C ? 1 : id == 0x80D ? 2 : 0, on = exp && CTX[0x2C2] == exp;
        pilula(2, 3, w - 4, h - 6, id == 0x814 ? "Ver cadeia de efeitos" : id == 0x815 ? "Controles" : exp == 1 ? "EXP 1" : "EXP 2",
               F_19, on ? C_ACCBG : fundo, on ? C_ACCENT : exp ? C_SECOND : C_PRIMARY);
        if (foco) ui_borda(2, 3, w - 4, h - 6, 20, 2, C_ACCENT);
        return 0;
    }
    pinta_ladrilho(win, id - 0x81C, w, h, foco);
    return 0;
}

static int fica_fs(int id)                                     /* widgets de fabrica que continuam a mostra no modo Stomp */
{
    return (id >= 0x801 && id <= 0x803) || id == 0x80C || id == 0x80D || id == 0x814 || id == 0x815 || (id >= 0x81C && id <= 0x822);
}

static void pinta_fs(void)
{
    ui_fill(0, 0, 800, 480, C_BG);
    ui_topbar(&D);
    ui_round(2, FY1, 476, FH, UI_RAIO, C_SURFACE);
    ui_texto(4, FY1, 60, FH, "<", F_46, C_SECOND, A_CENTRO);
    ui_texto(416, FY1, 60, FH, ">", F_46, C_SECOND, A_CENTRO);
    ui_texto(66, FY1 + 12, 348, 62, D.preset, F_46, C_ACCENT, A_CENTRO);
    ui_texto(66, FY1 + 78, 348, 42, D.nome, F_28, C_PRIMARY, A_CENTRO);
    if (*(int *)(CTX + 0x31C) == 0x816) ui_borda(2, FY1, 476, FH, UI_RAIO, 2, C_ACCENT);
}

static void atualiza_fs(int w)
{
    u8 *c = CTX;
    for (unsigned i = 0; i < sizeof FS_POS / sizeof *FS_POS; i++) {
        const short *p = FS_POS[i];
        int h = WM_GetDialogItem(w, p[0]);
        if (h && (WM_GetWindowOrgX(h) != p[1] || WM_GetWindowOrgY(h) != p[2] || WM_GetWindowSizeX(h) != p[3] || WM_GetWindowSizeY(h) != p[4]))
            WM_SetWindowPos(h, p[1], p[2], p[3], p[4]);
    }
    for (int id = 0x801; id <= 0x822; id++) if (fica_fs(id)) {
        int h = WM_GetDialogItem(w, id);
        poe_skin(h, skin_fs);
        if (h && !WM_IsVisible(h)) WM_ShowWindow(h);           /* vindo do modo Patch, a fabrica nao os mostra de novo */
    }
    u8 cena = Cena();
    short v[4] = {Bpm(), VolumePatch(), cena, *(volatile short *)(P + 0xC)};
    int f = *(int *)(c + 0x31C);
    u32 h = mistura(mistura(2166136261u, (u8 *)v, 8), P + 0xA90, 2);
    h = mistura(mistura(h, (const u8 *)0x20007070u, 16), c + 0x2C2, 1);
    if (h == resumo_fs && valido && f == foco_fs) return;
    if (h != resumo_fs || !valido || f == 0x816 || foco_fs == 0x816) { preenche(); WM_InvalidateWindow(w); }
    if (f != foco_fs) {                                        /* so quem perdeu e quem ganhou o foco */
        if (fica_fs(f)) WM_InvalidateWindow(WM_GetDialogItem(w, f));
        if (fica_fs(foco_fs)) WM_InvalidateWindow(WM_GetDialogItem(w, foco_fs));
    }
    if (h != resumo_fs) { WM_InvalidateWindow(WM_GetDialogItem(w, 0x80C)); WM_InvalidateWindow(WM_GetDialogItem(w, 0x80D));
        for (int id = 0x81C; id <= 0x822; id++) WM_InvalidateWindow(WM_GetDialogItem(w, id)); }      /* o nome do efeito pode ter mudado */
    resumo_fs = h; foco_fs = f;
}

/* ---------- tela 5: funcao de cada footswitch ---------- */
#define CTX5        (*(u8 *volatile *)0x812682C8u)
#define CB5_FABRICA ((void (*)(GuiMsg *))0x80E50AC5u)
#define NomeCena    AT(0x4D084, void, int, char *)

static int filho5(int id) { return WM_GetDialogItem(*(int *)(CTX5 + 0x2A0), id); }
static u32 resumo5;

static int skin5(const int *k)
{
    static const signed char COD[14] = {27, 28, 29, 30, 31, 16, 15, 39, 38, 13, 41, 18, 17, -1};   /* tabela 0x812682E0 */
    static const char *const NOME[14] = {0, 0, 0, 0, 0, "Banco -", "Banco +", "Patch -", "Patch +", "Tap Tempo", "EXP 1/2", "Afinador", "Looper", "Nenhuma"};
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    u8 *c = CTX5;
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win), fs = c[0x2A8], func = (signed char)FuncaoFs(fs);
    int blocos = func == 0xC || (func >= 0x20 && func <= 0x25);        /* este footswitch liga/desliga blocos */
    if (id == 0x840) { ui_borda(0, 0, w, h, 12, 2, C_PRIMARY); return 0; }                 /* cursor */
    if (id == 0x841 || id == 0x818) return 0;
    if (id == 0x820) {
        ui_fill(0, 0, w, h, C_BG);
        ui_round(0, 0, w, h, 16, C_SURFACE);
        if (blocos) ui_borda(0, 0, w, h, 16, 2, C_ACCENT);
        ui_texto(16, h / 2 - 30, 136, 28, "Ligar e", F_19, blocos ? C_ACCENT : C_SECOND, A_ESQ);
        ui_texto(16, h / 2 - 2, 136, 28, "desligar", F_19, blocos ? C_ACCENT : C_SECOND, A_ESQ);
        return 0;
    }
    if (id >= 0x821 && id <= 0x82C) {
        int i = id - 0x821, cat = (signed char)c[0x2B1 + i], on = c[0x2BD + 12 * fs + i] == 1;
        ui_fill(0, 0, w, h, C_SURFACE);
        if (cat < 0) { ui_round(0, 0, w, h, 12, C_SUNK); ui_texto(0, 0, w, h, "+", F_22, C_OFF, A_CENTRO); return 0; }
        ui_round(0, 0, w, h, 12, on ? fundo_cat(cat) : C_RAISED);
        if (on) ui_borda(0, 0, w, h, 12, 2, blocos ? cor_cat(cat) : C_QUIET);
        ui_texto(2, 0, w - 4, h, cat < K_N ? ui_cat_nome[cat] : RotuloCat(cat), F_19, on && blocos ? cor_cat(cat) : C_SECOND, A_CENTRO);
        return 0;
    }
    ui_fill(0, 0, w, h, C_BG);
    if (id == 0x810) { pilula(2, 10, 68, 54, "<", F_28, C_SURFACE, C_ACCENT); return 0; }
    if (id <= 0x817) {
        char t[5] = {'F', 'S', ' ', (char)('1' + id - 0x811), 0};
        int s = id - 0x811 == fs;
        pilula(3, 0, w - 6, h, t, F_19, s ? C_ACCENT : C_SURFACE, s ? C_ONFILL : C_PRIMARY);
        return 0;
    }
    if (id >= 0x831 && id <= 0x83E) {
        int i = id - 0x831, s = func == COD[i];
        char b[16], cru[12];
        const char *t = NOME[i];
        if (!t) { memset(cru, 0, sizeof cru); NomeCena(i, cru); t = traduz_fs(cru, b, sizeof b); }
        ui_round(0, 0, w, h, 14, s ? C_ACCBG : C_SURFACE);
        if (s) ui_borda(0, 0, w, h, 14, 2, C_ACCENT);
        ui_texto(6, 0, w - 12, h, t, F_19, s ? C_ACCENT : C_PRIMARY, A_CENTRO);
        return 0;
    }
    if (id == 0x842) pilula(295, 4, 220, 38, "MIDI deste footswitch", F_19, C_SURFACE, C_PRIMARY);
    return 0;
}

__attribute__((used)) void meu_cb5(GuiMsg *m)
{
    if (m->id == WM_PAINT && CTX5) {
        ui_fill(0, 0, 800, 480, C_BG);
        ui_texto(104, 10, 660, 54, "Ajustes dos footswitches", F_28, C_PRIMARY, A_ESQ);
        return;
    }
    CB5_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) resumo5 = 0;
}

__attribute__((used)) int meu_exec5(void)
{
    u8 *c = CTX5;
    int w = c ? *(int *)(c + 0x2A0) : 0;
    if (w) {
        for (int id = 0x801; id <= 0x818; id += 0x17) { int t = filho5(id); if (t && WM_IsVisible(t)) WM_HideWindow(t); }
        for (int id = 0x810; id <= 0x842; id++) poe_skin(filho5(id), skin5);
        u8 f = (u8)FuncaoFs(c[0x2A8]);
        u32 h = mistura(mistura(mistura(2166136261u, c + 0x2A8, 1), &f, 1), c + 0x2B1, 12 + 84);
        if (h != resumo5) {
            resumo5 = h;
            for (int id = 0x810; id <= 0x83E; id++) { int t = filho5(id); if (t && WM_IsVisible(t)) WM_InvalidateWindow(t); }
        }
    }
    return GUI_Exec();
}
