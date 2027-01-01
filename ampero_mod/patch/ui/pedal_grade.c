/* Grade de parametros da tela 3 (Cadeia): ate 12 de uma vez, com o trio dos knobs 1-2-3 em destaque.
   Os cartoes de fabrica (0x825..0x827) continuam sendo o trio ativo (toque, arraste e knob sao deles): so mudam de lugar e
   de pintura. As outras celulas sao pintadas pela janela-mae, e o toque nelas troca a pagina (ctx+0x360), como as setas.
   Incluido por pedal_cadeia.c. Enderecos: docs/ui/TELA-STOMP.md. */
#define LeTodos    FN(0x80E0024E, void, int, void *)           /* (slot, float[25]) */
#define ParamNome  FN(0x80E22068, const char *, int, int, int)
enum { GX = 40, GL = 720, GY = 374, GN = 12 };
static struct { UiParam p[GN]; u32 h[GN], resumo; short total, base, slot; signed char cat, colunas, linhas; } G;

/* o firmware passa e devolve float em s0; o nosso codigo e compilado sem ponto flutuante */
static u32 chama_s0(u32 f, u32 s0, int a, int b, int c, const void *d, u32 *s0_volta)
{
    register u32 r0 __asm__("r0") = (u32)a, r1 __asm__("r1") = (u32)b, r2 __asm__("r2") = (u32)c, r3 __asm__("r3") = (u32)d;
    register u32 r4 __asm__("r4") = f | 1, r5 __asm__("r5") = s0;
    __asm__ volatile(".inst.w 0xEE005A10\n\tblx r4\n\t.inst.w 0xEE105A10"      /* vmov s0,r5 ; chama ; vmov r5,s0 */
                     : "+r"(r0), "+r"(r1), "+r"(r2), "+r"(r3), "+r"(r5) : "r"(r4) : "ip", "lr", "cc", "memory");
    if (s0_volta) *s0_volta = r5;
    return r0;
}
/* Consumo de DSP de um efeito. O custo de tabela e o mesmo que o pedal soma em 0x4A268; aqui vira % da capacidade dos
   dois processadores juntos (460 + 660), com uma casa: a soma dos blocos fica perto do medidor do patch. */
static int custo_de(int cat, int g, int i) { u32 v; chama_s0(0x80E269E4, 0, cat, g, i, 0, &v); return fx16(v) >> 4; }
static void porcento(char *t, int custo)
{
    int d = (custo * 1000 + 560) / 1120, n = 0;
    if (d >= 100) t[n++] = '0' + d / 100;
    t[n++] = '0' + d / 10 % 10; t[n++] = '.'; t[n++] = '0' + d % 10; t[n++] = '%'; t[n] = 0;
}
static u32 valor_de(int slot, int n) { u32 v; chama_s0(0x80E00050, 0, slot, n, 0, 0, &v); return v; }

static int par_editando(void);
static int par_toque(const GuiPid *t);
static void par_pinta(void);
static int par_fab(void);
static int na_grade(void) { return G.total > 0; }
static void celula(int i, int *x, int *y, int *w, int *h)
{
    *w = GL / G.colunas; *h = G.linhas == 1 ? 104 : 52;
    *x = GX + i % G.colunas * *w; *y = GY + i / G.colunas * *h;
}

static void grade_le(void)                                     /* antes do desenho, a cada volta; so refaz os textos se algo mudou */
{
    u8 *c = CTX3;
    u32 cat = 0, id = 0, lig = 0, p25[25], v[GN], r = 2166136261u;
    int slot = *(short *)(c + 0x358), total = 0, base = c[0x360] / 4 * GN;
    if (c[0x3FC] == 0 && slot >= 0 && slot < 12 && SlotInfo(slot, &cat, &id, &lig) == 0 && (signed char)cat >= 0 && (signed char)cat < 18)
        total = TotalParam((signed char)cat, (int)id);
    if (total < 0 || total > 25) total = 0;
    cat = (u32)(int)(signed char)cat;
    G.total = total; G.base = base; G.cat = (signed char)cat; G.slot = slot;
    G.colunas = total <= 3 ? 3 : 6; G.linhas = total <= 6 ? 1 : 2;
    if (!total) { G.resumo = 0; return; }
    memset(p25, 0, sizeof p25); memset(v, 0, sizeof v);
    LeTodos(slot, p25);
    for (int i = 0; i < GN && base + i < total; i++) v[i] = valor_de(slot, base + i);
    short k[4] = {(short)total, (short)base, (short)slot, (short)cat};
    r = mistura(r, (u8 *)k, 8); r = mistura(r, (u8 *)&id, 4); r = mistura(r, (u8 *)p25, 100); r = mistura(r, (u8 *)v, sizeof v);
    if (r == G.resumo) return;
    G.resumo = r;
    for (int i = 0; i < GN; i++) {
        UiParam *p = &G.p[i];
        int n = base + i;
        u32 mx, mn;
        memset(p, 0, sizeof *p);
        if (n < total) {
            p->usado = 1;
            copia(p->rotulo, ParamNome((int)cat, (int)id, n), sizeof p->rotulo);
            copia(p->valor, (const char *)chama_s0(0x80E2E4A4, v[i], (int)cat, (int)id, n, p25, 0), sizeof p->valor);
            chama_s0(0x80E2DD54, 0, (int)cat, (int)id, n, p25, &mx);
            chama_s0(0x80E2DED0, 0, (int)cat, (int)id, n, p25, &mn);
            int a = fx16(mn), b = fx16(mx), x = fx16(v[i]);
            while (b - a > 0x100000) { a >>= 1; b >>= 1; x >>= 1; }     /* sem estourar o * 1000 */
            p->fracao_mil = b > a ? (x - a) * 1000 / (b - a) : 0;
        }
        u32 h = mistura(2166136261u, (u8 *)p, sizeof *p);
        if (h != G.h[i]) {                                     /* repinta so a celula que mudou */
            int x, y, w, a;
            G.h[i] = h; celula(i, &x, &y, &w, &a);
            GuiRect q = {(short)x, (short)y, (short)(x + w - 1), (short)(y + a - 1)};
            WM_InvalidateRect(*(int *)(c + 0x2A0), &q);
            if (i / 3 == c[0x360] % 4) { int f = WM_GetDialogItem(*(int *)(c + 0x2A0), 0x825 + i % 3); if (f) WM_InvalidateWindow(f); }
        }
    }
}

static void poe_lugar(int id, int x, int y, int w, int h)
{
    int f = WM_GetDialogItem(*(int *)(CTX3 + 0x2A0), id);
    if (f && (WM_GetWindowOrgX(f) != x || WM_GetWindowOrgY(f) != y || WM_GetWindowSizeX(f) != w || WM_GetWindowSizeY(f) != h))
        WM_SetWindowPos(f, x, y, w, h);
}
static void grade_lugares(void)                                /* o trio ativo fica sobre as celulas da pagina */
{
    int pag = CTX3[0x360] % 4, x, y, w, h;
    if (!na_grade()) { G.colunas = 3; G.linhas = 1; pag = 0; }                    /* editor de IN/OUT/Mixer: 3 cartoes */
    if (par_editando()) { G.colunas = 6; pag = 1; }            /* Split: 3 controles nossos e os 3 da fabrica */
    poe_lugar(0x823, 2, GY, 36, 104); poe_lugar(0x824, 762, GY, 36, 104);
    for (int j = 0; j < 3; j++) {
        celula((na_grade() && G.total <= 3 ? 0 : pag * 3) + j, &x, &y, &w, &h);
        poe_lugar(0x825 + j, x, y, w, h);
    }
    /* arraste: a fabrica tira a faixa (x inicial, x final) de uma tabela fixa com as posicoes antigas; aqui vai a real.
       Estado do toque: +0x40C widget tocado, +0x411 0 = horizontal, +0x412/+0x414 faixa (lida em 0x356D8) */
    volatile u8 *q = (volatile u8 *)0x20026FCCu;
    u32 id = *(volatile u32 *)(q + 0x40C);
    if (id >= 0x825 && id <= 0x827 && q[0x411] == 0) {
        int f = filho((int)id);
        if (f) {
            x = WM_GetWindowOrgX(f); w = WM_GetWindowSizeX(f);
            *(volatile u16 *)(q + 0x412) = (u16)(x + 6); *(volatile u16 *)(q + 0x414) = (u16)(x + w - 6);
        }
    }
}

static void mini_knob(int cx, int cy, int r, int mil, u32 cor)
{
    if (mil < 0) mil = 0;
    if (mil > 1000) mil = 1000;
    int a = 225 - 270 * mil / 1000, c = seno(a + 90), s = seno(a);
    GUI_SetPenSize(3);
    GUI_SetColor(bgr(C_EDGE)); GUI_AA_DrawArc(cx, cy, r, r, -45, 225);
    if (a < 224) { GUI_SetColor(bgr(cor)); GUI_AA_DrawArc(cx, cy, r, r, a, 225); }
    GUI_SetColor(bgr(C_PRIMARY)); GUI_AA_DrawLine(cx + 2 * c / 1024, cy - 2 * s / 1024, cx + (r - 5) * c / 1024, cy - (r - 5) * s / 1024);
    GUI_SetPenSize(1);
}

/* uma celula; knob = 1..3 no trio ativo, 0 nas outras */
static void pinta_celula(const UiParam *p, int x, int y, int w, int h, int knob, u32 cor)
{
    char t[2] = {(char)('0' + knob), 0};
    if (!p->usado) return;
    u32 fundo = knob ? 0x303030 : 0x181818, cv = knob ? C_PRIMARY : C_SECOND;
    int letra = (p->valor[0] | 32) >= 'a' && (p->valor[0] | 32) <= 'z', alto = h > 60, larga = w > 200;
    x += 2; y += 1; w -= 4; h -= 2;
    ui_round(x, y, w, h, UI_RAIO, fundo);
    int rx = x + 8, ry = alto ? y + 10 : y + 5;
    if (knob) {
        ui_fill(x + UI_RAIO, y, w - 2 * UI_RAIO, 3, cor);
        ui_round(rx, ry, 16, 16, 4, cor); ui_texto(rx, ry, 16, 16, t, F_14, C_ONFILL, A_CENTRO);
        rx += 22;
    }
    ui_texto(rx, ry, x + w - 4 - rx, 17, p->rotulo, larga ? F_17 : F_14, knob ? C_PRIMARY : 0x989898, A_ESQ);
    int r = larga ? 26 : alto ? 20 : 13, kx = x + w - r - 8, ky = y + h - r - (alto ? 8 : 4);
    int lv = letra && !larga ? w - 16 : (alto && !larga ? w - 16 : kx - r - x - 12), f = larga ? F_28 : F_22;
    int vy = larga ? y + 42 : alto ? y + 30 : y + 22, vh = larga ? 44 : 26;
    if (ui_largura(p->valor, f) > lv) f = F_17;
    if (f == F_17 && ui_largura(p->valor, f) > lv) f = F_14;
    ui_texto(x + 8, vy, lv, vh, p->valor, f, cv, A_ESQ);
    if (!letra || alto) mini_knob(kx, ky, r, p->fracao_mil, knob ? cor : C_OFF);
}
static u32 grade_cor(void) { return na_grade() ? cor_cat(G.cat) : C_ACCENT; }

static void grade_pinta_mae(void)                              /* as celulas fora do trio */
{
    par_pinta();
    if (!na_grade() || !visivel(0x825)) return;
    for (int i = 0; i < GN; i++) {
        int x, y, w, h;
        if (i / 3 == CTX3[0x360] % 4 || !G.p[i].usado) continue;
        celula(i, &x, &y, &w, &h);
        pinta_celula(&G.p[i], x, y, w, h, 0, C_OFF);
    }
}
static void grade_pinta_cartao(int win, int id, int w, int h)
{
    UiParam p;
    int j = id - 0x825;
    if (na_grade()) p = G.p[CTX3[0x360] % 4 * 3 + j]; else le_param_de(win, &p);
    pinta_celula(&p, 0, 0, w, h, par_editando() && !par_fab() ? 0 : j + 1, grade_cor());
}

static void grade_toque(const GuiPid *t)                       /* toque numa celula fora do trio: ela passa para os knobs */
{
    static short tx = -1, ty;
    if (par_toque(t)) return;
    if (t->pressed) { if (tx < 0) { tx = (short)t->x; ty = (short)t->y; } return; }
    int px = tx, py = ty;
    tx = -1;
    if (px < 0 || !na_grade() || !visivel(0x825)) return;
    for (int i = 0; i < GN; i++) {
        int x, y, w, h;
        if (!G.p[i].usado || i / 3 == CTX3[0x360] % 4) continue;
        celula(i, &x, &y, &w, &h);
        if (px < x || px >= x + w || py < y || py >= y + h) continue;
        CTX3[0x360] = (u8)(G.base / 3 + i / 3);
        *(int *)(CTX3 + 0x2E0) = 0x825 + i % 3;                /* e fica escolhida, como num toque direto no cartao */
        return;
    }
}
