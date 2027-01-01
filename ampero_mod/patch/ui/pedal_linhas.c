/* Arranjo da cadeia na tela 3: IN, blocos comuns no meio, Split e DUAS linhas (A em cima, B embaixo), cada uma com a sua saida.
   Split depois do 7o ao 10o bloco: 1-6 em cima; embaixo os outros comuns, o Split e as duas cadeias (ladrilhos baixos).
   Serie de 12: duas linhas de 6. Os outros modos de fabrica (sem Split, ou com Mixer) ficam nas posicoes de fabrica.
   So os widgets mudam de lugar: toque, foco e troca de blocos leem o retangulo atual deles. O arraste do Split (modo 7) tem
   conta propria, em meu_layout3(). Incluido por pedal_cadeia.c. */
#define IDS_ORDEM  ((const int *)0x812680D8u)                  /* 0x814 + slot, por posicao */
#define LigaSlot   FN(0x80E00596, void, int, int)
#define SplitAtual FN(0x80E005BE, int, void)
#define SaidaTipo  FN(0x80E00096, u8, int)
#define SaidaTipoB FN(0x80E223CC, u8, void)
#define SaidaTotal FN(0x80E2E208, int, int, int)
enum { AR_FABRICA, AR_DUPLA, AR_SERIE, AR_JUNTA, TH = 88, COR_LA = 0x22C8F0, COR_LB = 0xC060FF, X_OUT = 722, X_BL = 54, TB_ = 60 };
static struct { u8 modo, k, na, nb, baixo, um; short y1, ya, yb, yc, y2, xs, xb, passo; } A;
static short pan_txt[2];                                       /* -50..50; 99 = a saida nao tem pan; 98 = sem saida */

static int modo_mover(void) { u8 m = CTX3[0x3FC]; return m >= 3 && m <= 5; }
static const int *ordem_ids(void) { return modo_mover() ? (const int *)(CTX3 + 0x434) : IDS_ORDEM; }

static void le_pan(void)
{
    for (int o = 0; o < 2; o++) {
        int t = o ? SaidaTipoB() : SaidaTipo(0);
        u32 v, mn;
        pan_txt[o] = 99;
        int n = SaidaTotal(o, t);
        if (n == 0 && o) pan_txt[o] = 98;                      /* OUTPUT TO = None: a linha B nao sai em lugar nenhum */
        if (n < 2) continue;
        chama_s0(0x80E2E004, 0, o, t, 1, 0, &mn);
        if (fx16(mn) != -800) continue;                        /* o 2o parametro so e PAN se o minimo for -50 */
        chama_s0(0x80E006C2, 0, o, 1, 0, 0, &v);
        pan_txt[o] = (short)(fx16(v) / 16);
    }
}

static int desce3(void) { return CTX3[0x3FE] == 1 && CTX3[0x3FC] != 2 ? 0 : 28; }
static int arrasta_split(void) { return CTX3[0x3FC] == 7 && *(int *)(CTX3 + 0x430) == 0x812; }

#include "pedal_paralelo.c"

static void arruma(void)                                       /* antes do desenho, a cada volta */
{
    u8 *c = CTX3;
    short p[10];
    const int *id = ordem_ids();
    int linha = filho(0x82C), desce = desce3();
    le_linha(p);
    if (junta()) {
        int m = c[0x3FC] == 6 || c[0x3FC] == 7;
        A.modo = AR_JUNTA; par_le(m ? *(short *)(c + 0x410) : (signed char)SplitAtual(), m ? *(short *)(c + 0x412) : (signed char)MixerAtual());
    } else {
        A.modo = DUPLA(p) ? AR_DUPLA : SERIE(p) ? AR_SERIE : AR_FABRICA;
        if (A.modo) par_le(arrasta_split() ? *(short *)(c + 0x410) : (signed char)SplitAtual(), -1);
    }
    par_volta();
    if (linha && (A.modo == AR_FABRICA) != (WM_IsVisible(linha) != 0)) { if (A.modo) WM_HideWindow(linha); else WM_ShowWindow(linha); }
    if (A.modo == AR_FABRICA) return;
    A.ya = (short)(128 + desce); A.yb = (short)(262 + desce); A.yc = (short)(195 + desce);
    if (A.modo == AR_JUNTA) par_arruma(id, desce);
    else if (A.modo == AR_DUPLA) {
        int k = arrasta_split() ? *(short *)(c + 0x410) : (signed char)SplitAtual(); if (k <= 0 || k > 10) k = 6;
        A.k = (u8)k; A.na = (u8)((13 - k) / 2); A.nb = (u8)((12 - k) / 2);
        int n = k + A.na;
        if (k > 6) {
            A.y1 = (short)(128 + desce); A.yc = (short)(244 + desce); A.ya = (short)(212 + desce); A.yb = (short)(277 + desce);
            A.xs = (short)(X_BL + (k - 6) * 101 + 2); A.xb = (short)(A.xs + 54);
            A.passo = (short)((X_OUT - 10 - A.xb) / A.na);
            poe_lugar(0x80E, 4, A.y1 - 30, 42, 60);
            poe_lugar(0x812, A.xs, A.yc - 28, 44, 56);
            for (int i = 0; i < 12; i++) {
                if (i < k) poe_lugar(id[i], X_BL + i % 6 * 101, (i < 6 ? A.y1 : A.yc) - TH / 2, 93, TH);
                else poe_lugar(id[i], A.xb + (i < n ? i - k : i - n) * A.passo, (i < n ? A.ya : A.yb) - TB_ / 2, A.passo - 8, TB_);
            }
        } else {
        A.passo = (short)(604 / n);
        A.xs = (short)(X_BL + k * A.passo + 2); A.xb = (short)(A.xs + 54);
        poe_lugar(0x80E, 4, A.yc - 30, 42, 60);
        poe_lugar(0x812, A.xs, A.yc - 28, 44, 56);
        for (int i = 0; i < 12; i++) {
            int x = i < k ? X_BL + i * A.passo : A.xb + (i < n ? i - k : i - n) * A.passo;
            poe_lugar(id[i], x, (i < k ? A.yc : i < n ? A.ya : A.yb) - TH / 2, A.passo - 8, TH);
        }
        }
        poe_lugar(0x810, X_OUT, A.ya - 30, 74, 60); poe_lugar(0x811, X_OUT, A.yb - 30, 74, 60);
    } else {
        A.k = 12; A.passo = 101; A.xs = 666;
        poe_lugar(0x80E, 4, A.ya - 30, 42, 60);
        poe_lugar(0x812, A.xs, A.ya - 28, 44, 56);
        for (int i = 0; i < 12; i++) poe_lugar(id[i], X_BL + i % 6 * 101, (i < 6 ? A.ya : A.yb) - TH / 2, 93, TH);
        poe_lugar(0x811, X_OUT, A.yb - 30, 74, 60);
    }
    if (c[0x3FC] == 3 || c[0x3FC] == 5) {                      /* "fantasma" do Mover/Trocar: a fabrica usa as posicoes dela */
        int n = c[0x3FC] == 3 ? c[0x465] : c[0x466], q = c[0x3FC] == 3 ? *(int *)(c + 0x428) : n < 12 ? id[n] : 0, f = q ? filho(q) : 0;
        if (n < 12 && f) poe_lugar(0x82A, WM_GetWindowOrgX(f), WM_GetWindowOrgY(f) - (c[0x3FC] == 3 ? 0 : 24), WM_GetWindowSizeX(f), WM_GetWindowSizeY(f));
    }
}

/* No lugar das 6 chamadas ao layout de fabrica (0x80E01A20). A fabrica so conhece o Split de 0 a 6: de 7 a 10 ela desenha como 5
   e arruma() corrige. No arraste do Split sem Mixer, a posicao vem do dedo e fica em ctx+0x410, que a fabrica grava ao soltar.
   Metade de cima: 1..5, 6+3+3 (0), serie (6). Metade de baixo: 7..10 e, no canto direito, serie. */
__attribute__((used)) int meu_layout3(int win, u8 *c, int split, int mixer, const int *ids, int fantasma)
{
    static const short CIMA[6] = {207, 276, 340, 395, 447, 585}, BAIXO[4] = {207, 308, 409, 600};
    if (c == CTX3 && junta()) {
        if (c[0x3FC] == 7) par_arrasta(c);
        if (c[0x3FC] == 6) par_gira(c);
        split = 4; mixer = 5;                                  /* a fabrica mostra IN, Split, Mixer e uma saida */
    }
    if (c == CTX3 && mixer == -1 && arrasta_split()) {
        int x = *(int *)(c + 0x404), s = 0;
        if (*(int *)(c + 0x408) >= 220 + desce3()) { while (s < 4 && x >= BAIXO[s]) s++; s = s == 4 ? 6 : 7 + s; }
        else { while (s < 6 && x >= CIMA[s]) s++; s = s == 5 ? 0 : s == 6 ? 6 : s + 1; }
        *(short *)(c + 0x410) = (short)s; split = s;
    }
    if (split > 6 && split <= 10) split = 5;
    return FN(0x80E01A20, int, int, u8 *, int, int, const int *, int)(win, c, split, mixer, ids, fantasma);
}

/* segundo toque curto num bloco ja escolhido: liga ou desliga. ctx+0x40C = dedo na tela, +0x404/+0x408 = x, y */
static void toque_de_novo(void)
{
    static int antes, dedo, alvo;
    u8 *c = CTX3;
    int id = *(int *)(c + 0x3F4), baixo = c[0x40C] != 0, livre = c[0x3FC] == 0 && c[0x468] == 0, f = 0;
    if (id >= 0x814 && id <= 0x81F) f = filho(id);
    int x = *(int *)(c + 0x404), y = *(int *)(c + 0x408), dentro_dele = 0;
    if (f) {
        x -= WM_GetWindowOrgX(f); y -= WM_GetWindowOrgY(f);
        dentro_dele = x >= 0 && y >= 0 && x < WM_GetWindowSizeX(f) && y < WM_GetWindowSizeY(f);
    }
    if (baixo && !dedo) alvo = livre && dentro_dele && id == antes ? id : 0;
    if (alvo && (!livre || id != alvo || !dentro_dele)) alvo = 0;      /* virou toque longo, arraste ou saiu do bloco */
    if (!baixo && dedo && alvo) {
        UiSlot s;
        if (le_slot(alvo - 0x814, &s) >= 0) LigaSlot(alvo - 0x814, !s.ligado);
    }
    if (!baixo) antes = livre ? id : 0;
    dedo = baixo;
}

/* ---------- pintura ---------- */
static void arco(int cx, int cy, int r, int a, int b, u32 cor)
{
    GUI_SetPenSize(3); GUI_SetColor(bgr(cor)); GUI_AA_DrawArc(cx, cy, r, r, a, b); GUI_SetPenSize(1);
}
static void fio_ramo(int x, int y0, int y1, int x1, u32 cor)   /* sai do Split na vertical, vira e segue para a direita */
{
    int r = 12;
    if (y1 < y0) { ui_linha(x, y1 + r, x, y0, 3, cor); arco(x + r, y1 + r, r, 90, 180, cor); }
    else { ui_linha(x, y0, x, y1 - r, 3, cor); arco(x + r, y1 - r, r, 180, 270, cor); }
    ui_linha(x + r, y1, x1, y1, 3, cor);
}
static void fio_junta(int x0, int y1, int x, int y0, u32 cor)  /* o contrario: vem da esquerda, vira e entra na juncao */
{
    int r = 12;
    ui_linha(x0, y1, x - r, y1, 3, cor);
    if (y1 < y0) { arco(x - r, y1 + r, r, 0, 90, cor); ui_linha(x, y1 + r, x, y0, 3, cor); }
    else { arco(x - r, y1 - r, r, -90, 0, cor); ui_linha(x, y0, x, y1 - r, 3, cor); }
}
static void fio_desce(int x0, int y1, int m, int y2, int x2)           /* IN, linha de cima, volta pela esquerda, linha de baixo */
{
    int x = 688, r = 12;
    ui_linha(x0, y1, x - r, y1, 3, COR_COMUM); arco(x - r, y1 + r, r, 0, 90, COR_COMUM); ui_linha(x, y1 + r, x, m - r, 3, COR_COMUM);
    arco(x - r, m - r, r, -90, 0, COR_COMUM); ui_linha(24 + r, m, x - r, m, 3, COR_COMUM);
    arco(24 + r, m + r, r, 90, 180, COR_COMUM); ui_linha(24, m + r, 24, y2 - r, 3, COR_COMUM);
    arco(24 + r, y2 - r, r, 180, 270, COR_COMUM); ui_linha(24 + r, y2, x2, y2, 3, COR_COMUM);
}
static void pinta_fios(void)                                   /* janela-mae: os blocos cobrem o que passa por tras deles */
{
    if (A.modo == AR_JUNTA) {
        int x = A.xs + 22, j = A.xb + 15;
        if (A.baixo) fio_desce(40, A.y1, A.y1 + 49, A.yc, x); else ui_linha(40, A.yc, x, A.yc, 3, COR_COMUM);
        fio_ramo(x, A.yc, A.ya, j - 12, COR_LA); fio_ramo(x, A.yc, A.yb, j - 12, COR_LB);
        fio_junta(j - 12, A.ya, j, A.yc, COR_LA); fio_junta(j - 12, A.yb, j, A.yc, COR_LB);
        if (A.baixo || A.um) ui_linha(j, A.yc, X_OUT, A.yc, 3, COR_COMUM); else fio_desce(j, A.yc, A.yc + 69, A.y2, X_OUT);
    } else if (A.modo == AR_DUPLA) {
        int x = A.xs + 22;
        if (A.k > 6) fio_desce(40, A.y1, A.y1 + 49, A.yc, x);
        else ui_linha(40, A.yc, x, A.yc, 3, COR_COMUM);         /* ate o centro: fora da cena 1 a fabrica esconde o Split */
        fio_ramo(x, A.yc, A.ya, X_OUT, COR_LA); fio_ramo(x, A.yc, A.yb, X_OUT, COR_LB);
    } else if (A.modo == AR_SERIE) {
        fio_desce(40, A.ya, A.yc, A.yb, X_OUT);
    }
}

static void nome_2linhas(const char *s, int x, int y, int w, u32 cor)      /* 28 px de altura, centralizado */
{
    char l[24];
    int corte = 0;
    if (ui_largura(s, F_14) <= w) { ui_texto(x, y + 6, w, 16, s, F_14, cor, A_CENTRO); return; }
    for (int i = 0; s[i] && i < 23; i++) {
        l[i] = s[i]; l[i + 1] = 0;
        if (s[i + 1] == ' ' && ui_largura(l, F_14) <= w) corte = i + 1;
    }
    if (!corte) { ui_texto(x, y + 6, w, 16, s, F_14, cor, A_CENTRO); return; }
    copia(l, s, corte + 1);
    ui_texto(x, y, w, 15, l, F_14, cor, A_CENTRO);
    ui_texto(x, y + 14, w, 15, s + corte + 1, F_14, cor, A_CENTRO);
}
static void pinta_ladrilho3(int slot, int w, int h, int sel, int movendo)
{
    UiSlot s;
    int c = le_slot(slot, &s);
    if (c < 0) {
        ui_round(0, 0, w, h, UI_RAIO, C_SUNK);
        ui_borda(0, 0, w, h, UI_RAIO, sel ? 3 : 2, sel ? C_PRIMARY : 0x303030);
        ui_texto(0, 0, w, h - 4, "+", F_28, sel ? C_PRIMARY : C_OFF, A_CENTRO);
        return;
    }
    u32 cor = s.ligado ? cor_cat(c) : C_OFF;
    ui_round(0, 0, w, h, UI_RAIO, s.ligado ? fundo_cat(c) : 0x181818);
    ui_borda(0, 0, w, h, UI_RAIO, sel || movendo ? 3 : 2, movendo ? C_ACCENT : sel ? C_PRIMARY : cor);
    if (h < 80 && w < 110) {                                   /* baixo e estreito: icone pequeno e sigla em cima, nome embaixo */
        int i = w < 74 ? 0 : 28;
        if (i) ui_icone(c, 4, 4, i, 24, cor);
        ui_texto(4 + i, 6, w - 6 - i, 20, c < K_N ? ui_cat_nome[c] : RotuloCat(c), F_17, s.ligado ? C_PRIMARY : C_QUIET, A_CENTRO);
        nome_2linhas(s.nome, 3, 29, w - 6, s.ligado ? 0xD0D0D0 : C_QUIET);
        return;
    }
    if (h < 80) {                                              /* baixo: icone a esquerda, textos a direita */
        ui_icone(c, 8, 6, 44, h - 12, cor);
        ui_texto(54, 6, w - 58, 20, c < K_N ? ui_cat_nome[c] : RotuloCat(c), F_17, s.ligado ? C_PRIMARY : C_QUIET, A_CENTRO);
        nome_2linhas(s.nome, 54, 27, w - 58, s.ligado ? 0xD0D0D0 : C_QUIET);
        return;
    }
    ui_icone(c, 2, 3, w - 4, h - 53, cor);
    ui_texto(2, h - 50, w - 4, 20, c < K_N ? ui_cat_nome[c] : RotuloCat(c), F_17, s.ligado ? C_PRIMARY : C_QUIET, A_CENTRO);
    nome_2linhas(s.nome, 3, h - 32, w - 6, s.ligado ? 0xD0D0D0 : C_QUIET);
}
static int marcado(int id) { return *(int *)(CTX3 + 0x3F4) == id || *(int *)(CTX3 + 0x2E0) == id; }

static void pinta_bloco(int id, int w, int h)
{
    int de = *(int *)(CTX3 + 0x428);
    if (id == 0x82A) { if (de >= 0x814 && de <= 0x81F) pinta_ladrilho3(de - 0x814, w, h, 0, 1); return; }
    if (A.modo == AR_FABRICA) ui_linha(0, h / 2, w - 1, h / 2, 3, COR_COMUM);
    if (CTX3[0x3FC] == 3 && id == de) { pinta_ladrilho3(id - 0x814, w, h, 0, 1); return; }
    if (modo_mover() && id == de) {                            /* o lugar de onde ele saiu */
        ui_round(0, 0, w, h, UI_RAIO, C_SUNK); ui_borda(0, 0, w, h, UI_RAIO, 2, C_ACCENT); return;
    }
    int alvo = modo_mover() && *(int *)(CTX3 + 0x42C) == id;
    pinta_ladrilho3(id - 0x814, w, h, marcado(id) && !modo_mover(), alvo);
}

static void pinta_ponta(int id, int w, int h)                  /* IN e OUT */
{
    int o = id - 0x810, dupla = A.modo == AR_DUPLA, sel = marcado(id);
    u32 cor = id < 0x810 || !dupla ? 0xB8B8B8 : o ? COR_LB : COR_LA;
    char t[8], *q = t;
    ui_round(0, 0, w, h, UI_RAIO, 0x181818);
    ui_borda(0, 0, w, h, UI_RAIO, sel ? 3 : 2, sel ? C_ACCENT : cor);
    if (id < 0x810) { ui_texto(0, 0, w, h, "IN", F_19, C_PRIMARY, A_CENTRO); return; }
    int v = dupla ? pan_txt[o] : 99;
    ui_texto(0, v == 99 ? 0 : 8, w, v == 99 ? h : 24, !dupla ? "OUT" : o ? "OUT B" : "OUT A", F_19, C_PRIMARY, A_CENTRO);
    if (v == 99) return;
    if (v == 98) copia(t, "Nenhuma", sizeof t);
    else if (v) { *q++ = v < 0 ? 'L' : 'R'; inteiro(q, v < 0 ? -v : v); } else copia(t, "Centro", sizeof t);
    ui_texto(0, 32, w, 20, t, v == 98 ? F_14 : F_17, v == 98 ? C_WARN : cor, A_CENTRO);
}
static void pinta_split(int id, int w, int h)
{
    int sel = marcado(id);
    u32 cor = sel ? C_ACCENT : 0xB8B8B8;
    ui_round(0, 0, w, h, UI_RAIO, 0x181818);
    ui_borda(0, 0, w, h, UI_RAIO, sel ? 3 : 2, cor);
    if (A.modo == AR_SERIE) { ui_linha(10, 20, 22, 20, 3, C_PRIMARY); ui_linha(22, 20, 22, 32, 3, C_PRIMARY); ui_fill(19, 29, 7, 7, C_PRIMARY); }
    else if (id == 0x813) {
        GUI_SetColor(bgr(C_PRIMARY)); GUI_SetPenSize(3);
        GUI_AA_DrawLine(5, 11, 15, 21); GUI_AA_DrawLine(5, 31, 15, 21); GUI_AA_DrawLine(15, 21, 25, 21); GUI_SetPenSize(1);
    } else {
        GUI_SetColor(bgr(C_PRIMARY)); GUI_SetPenSize(3);
        GUI_AA_DrawLine(10, 21, 20, 21); GUI_AA_DrawLine(20, 21, 31, 11); GUI_AA_DrawLine(20, 21, 31, 31);
        GUI_AA_FillCircle(32, 10, 3); GUI_AA_FillCircle(32, 32, 3); GUI_SetPenSize(1);
    }
    ui_texto(0, 36, w, 16, id == 0x813 ? "MIX" : "SPLIT", F_14, C_PRIMARY, A_CENTRO);
}
