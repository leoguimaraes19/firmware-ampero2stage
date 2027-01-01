/* Split At / Parallel na tela 3: s blocos em serie, p na cadeia A em paralelo com p na B, juncao, e o resto em serie numa saida so.
   No preset: Split = s (6 vira 11, porque 6 e a serie) e Mixer = 16 + p (ver patch/paralelo.c).
   Com o Split escolhido, as celulas 1-3 da grade sao nossas (Split At, Parallel, Saidas) e as 4-6 sao os cartoes de fabrica.
   Incluido por pedal_linhas.c. */
#define MixerAtual FN(0x80E005E6, int, void)
#define PoeSplit   FN(0x80E005AA, void, int)
#define PoeMixer   FN(0x80E005B4, void, int)
#define Knob3      FN(0x80E1E660, void, int, int, u32, int, u8 *)
typedef struct { short passo, passo2, xs, xj, y, yn, ya, yb, y2; u8 t, baixo; } Geo;
static struct { u8 s, p, dupla, serie, fab, aberto, visto, em6, dedo; } Par;

static int par_fab(void) { return Par.fab; }
static int junta(void) { return (signed char)MixerAtual() > 6; }
static void par_le(int sp, int m)                              /* do preset (ou do arraste) para s e p */
{
    int s = sp == 11 ? 6 : sp < 0 ? 0 : sp > 10 ? 10 : sp, p = m - 16, n = (12 - s) / 2;
    Par.serie = m <= 6 && sp == 6; Par.dupla = m == -1 && sp >= 0 && sp != 6;
    if (Par.serie) { if (!Par.visto) { Par.s = 4; Par.visto = 1; } Par.p = 0; return; }
    if (Par.dupla) { Par.s = (u8)(sp ? s : 6); Par.p = (u8)((12 - Par.s) / 2); return; }
    Par.s = (u8)s; Par.p = (u8)(p > n ? n : p < 1 ? 1 : p); Par.visto = 1;
}
static int cod_s(int s) { return s == 6 ? 11 : s; }

static void geometria(int s, int p, Geo *g)
{
    int n = 12 - p, t = p >= 4 ? n : s + p <= 6 ? 6 : s < 6 ? s : 6, c, k;
    g->t = (u8)t; g->baixo = t <= s && t < n;
    if (t == n) { g->y = g->yn = 195; g->ya = 128; g->yb = 262; g->y2 = 195; }
    else if (g->baixo) { g->y = 128; g->yn = g->y2 = 244; g->ya = 212; g->yb = 277; }
    else { g->y = g->yn = 146; g->ya = 114; g->yb = 178; g->y2 = 263; }
    c = g->baixo ? s - t : s; k = g->baixo ? n - t : t;        /* faixa das duas cadeias: comuns antes e total de colunas */
    int a = (658 - 48 - 36) / k, b = t == n ? 0 : 658 / (g->baixo ? t : n - t);
    if (a > 101) a = 101;
    if (b > 101) b = 101;
    g->passo = (short)a; g->passo2 = (short)b;
    g->xs = (short)(X_BL + c * a); g->xj = (short)(g->xs + 48 + p * a);
}

static int p_cabe(int p, int s) { return p > (12 - s) / 2 ? (12 - s) / 2 : p; }
static int perto(Geo *g, int x, int xn) { int y = *(int *)(CTX3 + 0x408) - g->yn - desce3(); x -= xn; return x * x + 4 * y * y; }
static void par_arrasta(u8 *c)                                 /* o no vai para a posicao possivel mais perto do dedo */
{
    int no_split = *(int *)(c + 0x430) == 0x812, x = *(int *)(c + 0x404), melhor = 0x7FFFFFFF, v = no_split ? Par.s : Par.p;
    par_le((signed char)SplitAtual(), (signed char)MixerAtual());
    int s = Par.s, p = Par.p;
    for (int i = no_split ? 0 : 1; i <= (no_split ? 10 : (12 - s) / 2); i++) {
        Geo g;
        int q = p > (12 - i) / 2 ? (12 - i) / 2 : p, d;
        if (no_split) { geometria(i, q, &g); d = perto(&g, x, g.xs + 22); } else { geometria(s, i, &g); d = perto(&g, x, g.xj + 15); }
        if (d < melhor) { melhor = d; v = i; }
    }
    *(short *)(c + 0x414) = (short)(signed char)SplitAtual(); *(short *)(c + 0x416) = -2;   /* -2: regrava sempre o Mixer, que 0xA170 apaga ao mudar o Split */
    *(short *)(c + 0x410) = no_split ? (short)cod_s(v) : *(short *)(c + 0x414);
    *(short *)(c + 0x412) = no_split ? (short)(16 + p_cabe(p, v)) : (short)(16 + v);
}
static void par_gira(u8 *c)                                    /* no movido pelo botao de girar (modo 6): 0x400 vira so um contador */
{
    short *r = (short *)(c + 0x400), *a = (short *)(c + 0x410), *b = (short *)(c + 0x412);
    static short va, vb;
    if (!Par.em6) { Par.em6 = 1; va = (short)(signed char)SplitAtual(); vb = (short)(signed char)MixerAtual(); }
    else if (*r != 3) {
        int d = *r > 3 ? 1 : -1;
        par_le(va, vb);
        if (*(int *)(c + 0x430) == 0x812) { int s = Par.s + d; if (s >= 0 && s <= 10) va = (short)cod_s(s); }
        else { int p = Par.p + d; if (p >= 1 && p <= (12 - Par.s) / 2) vb = (short)(16 + p); }
    }
    par_le(va, vb); vb = (short)(16 + Par.p);
    *(short *)(c + 0x414) = (short)(signed char)SplitAtual(); *(short *)(c + 0x416) = -2;
    *r = 3; *a = va; *b = vb;
}

static void par_arruma(const int *id, int desce)
{
    Geo g;
    int s = Par.s, p = Par.p, x, i;
    geometria(s, p, &g);
    int um = g.t == 12 - p, h = um ? TH : TB_, x2 = X_BL;
    A.k = (u8)s; A.na = A.nb = (u8)p; A.passo = g.passo; A.xs = g.xs; A.xb = g.xj;
    A.y1 = (short)(g.y + desce); A.yc = (short)(g.yn + desce); A.ya = (short)(g.ya + desce); A.yb = (short)(g.yb + desce); A.y2 = (short)(g.y2 + desce);
    A.baixo = g.baixo; A.um = (u8)um;
    x = X_BL;
    for (i = 0; i < s; i++) {
        if (g.baixo && i < g.t) poe_lugar(id[i], X_BL + i * g.passo2, A.y1 - TH / 2, g.passo2 - 8, TH);
        else { poe_lugar(id[i], x, A.yc - TH / 2, g.passo - 8, TH); x += g.passo; }
    }
    for (i = 0; i < p; i++) {
        poe_lugar(id[s + i], g.xs + 48 + i * g.passo, A.ya - h / 2, g.passo - 8, h);
        poe_lugar(id[s + p + i], g.xs + 48 + i * g.passo, A.yb - h / 2, g.passo - 8, h);
    }
    x = g.xj + 36;
    for (i = s + 2 * p; i < 12; i++) {
        if (g.baixo || um || i - p < g.t) { poe_lugar(id[i], x, A.yc - TH / 2, g.passo - 8, TH); x += g.passo; }
        else { poe_lugar(id[i], x2, A.y2 - 82 / 2, g.passo2 - 8, 82); x2 += g.passo2; }
    }
    poe_lugar(0x80E, 4, A.y1 - 30, 42, 60); poe_lugar(0x810, X_OUT, A.y2 - 30, 74, 60);
    poe_lugar(0x812, g.xs, A.yc - 28, 44, 56); poe_lugar(0x813, g.xj, A.yc - 28, 30, 56);
}

/* ---------- os tres controles ---------- */
static int par_editando(void) { u8 *c = CTX3; return c[0x3FC] == 2 && *(int *)(c + 0x3F4) == 0x812 && A.modo != AR_FABRICA && !c[0x302]; }
static void par_muda(int n, int d)
{
    u8 *c = CTX3;
    par_le((signed char)SplitAtual(), (signed char)MixerAtual());
    int s = Par.s, p = Par.p, dupla = Par.dupla, serie = Par.serie;
    if (n == 0) { s += d; if (s < dupla || s > 10) return; if (serie) { Par.s = (u8)s; return; } }
    else if (n == 1) { p += d; if (dupla || p < 0 || p > (12 - s) / 2) return; serie = p == 0; }
    else { if (dupla == (d > 0)) return; dupla = d > 0; serie = 0; if (dupla && !s) s = 1; if (!dupla) p = (12 - s) / 2; }
    if (p > (12 - s) / 2) p = (12 - s) / 2;
    int a = serie ? 6 : dupla ? (s == 6 ? 0 : s) : cod_s(s), b = serie || dupla ? -1 : 16 + p;
    Par.s = (u8)s; Par.visto = 1;
    if ((signed char)SplitAtual() != a) PoeSplit(a);
    if ((signed char)MixerAtual() != b) PoeMixer(b);
    *(short *)(c + 0x35C) = serie ? 3 : 0; c[0x360] = 0;
}
static void par_param(int n, UiParam *q)
{
    static const char *const R[3] = {"Split At", "Parallel", "Saidas"};
    memset(q, 0, sizeof *q);
    q->usado = 1; copia(q->rotulo, R[n], sizeof q->rotulo);
    int m = (12 - Par.s) / 2;
    if (n == 2) { copia(q->valor, Par.dupla ? "A e B" : "Uma", sizeof q->valor); q->fracao_mil = Par.dupla ? 1000 : 0; return; }
    inteiro(q->valor, n ? Par.p : Par.s);
    if (n && Par.dupla && Par.s % 2) { q->valor[1] = '+'; inteiro(q->valor, Par.p + 1); q->valor[1] = '+'; inteiro(q->valor + 2, Par.p); }
    q->fracao_mil = n ? Par.p * 1000 / (m ? m : 1) : Par.s * 100;
}
static void par_pinta(void)
{
    if (!par_editando() || !visivel(0x825)) return;
    for (int i = 0; i < 3; i++) {
        UiParam q;
        int x, y, w, h;
        par_param(i, &q); celula(i, &x, &y, &w, &h);
        pinta_celula(&q, x, y, w, h, Par.fab ? 0 : i + 1, C_ACCENT);
    }
}
static int par_toque(const GuiPid *t)                          /* toque: passa para os knobs; de novo, metade esquerda/direita = -/+; arraste = valor */
{
    static short n = -1, x0;
    static u8 mexeu;
    int x, y, w, h;
    if (!par_editando()) { n = -1; Par.dedo = 0; return 0; }
    if (t->pressed && n < 0) {
        for (int i = 0; i < 3; i++) {
            celula(i, &x, &y, &w, &h);
            if (t->x >= x && t->x < x + w && t->y >= y && t->y < y + h) { n = (short)i; x0 = (short)t->x; mexeu = Par.fab; Par.fab = 0; Par.dedo = 1; }
        }
        return n >= 0;
    }
    if (n < 0) return 0;
    if (t->pressed) {
        int d = t->x - x0;
        if (d >= 24 || d <= -24) { par_muda(n, d > 0 ? 1 : -1); x0 = (short)t->x; mexeu = 1; }
        return 1;
    }
    celula(n, &x, &y, &w, &h);
    if (!mexeu) par_muda(n, x0 >= x + w / 2 ? 1 : -1);
    n = -1; Par.dedo = 0;
    return 1;
}
__attribute__((used)) void meu_knob3(int k, int dir, u32 vel, int flag, u8 *c)
{
    if (c == CTX3 && par_editando() && !Par.fab) { if (k >= 0 && k < 3) par_muda(k, dir == 1 ? 1 : -1); return; }
    Knob3(k, dir, vel, flag, c);
}
static void par_volta(void)                                    /* a cada volta da tela */
{
    u32 id = *(volatile u32 *)(0x20026FCCu + 0x40C);
    int e = par_editando();
    if (e && !Par.aberto) Par.fab = 0;
    Par.aberto = (u8)e;
    if (e && !Par.dedo && CTX3[0x40C] && id >= 0x825 && id <= 0x827) Par.fab = 1;
    if (CTX3[0x3FC] != 6) Par.em6 = 0;
}
