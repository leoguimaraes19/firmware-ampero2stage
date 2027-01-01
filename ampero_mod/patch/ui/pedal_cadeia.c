/* Tela 3 (Stomp/Cadeia) nova, V1.7.0. Incluido no fim de pedal.c. NAO TESTADO NO APARELHO.
   Os widgets de fabrica continuam no lugar (toque, arrastar, foco e as caves da v6 dependem deles); so a pintura muda:
   cada widget recebe a nossa skin e a janela-mae so pinta o fundo. Ver docs/ui/TELA-STOMP.md. */
#define CTX3        (*(u8 *volatile *)0x81268010u)
#define CB3_FABRICA ((void (*)(GuiMsg *))0x80E484C5u)
#define SetSkin     FN(0x80E00136, void, int, int (*)(const int *))
#define SkinPadrao  FN(0x80E01298, int, const int *)
#define WM_Trava    FN(0x0001420C, u8 *, int)                  /* GUI_LOCK_H / GUI_UNLOCK_H */
#define WM_Solta    FN(0x000142C4, void, u8 **)
#define RotuloCat   FN(0x80E2D774, const char *, int)
#define TotalParam  FN(0x80E22138, int, int, int)

static const short MINHAS[][2] = {{0x806,0x80D},{0x80E,0x829},{0x82A,0x82B},{0x82C,0x82C},{0x82F,0x82F},{0x850,0x850}};
/* barra de cima no mesmo lugar da tela Patch: id, x, largura */
static const short TOPO[][3] = {{0x807,TB_MENU,42},{0x806,TB_MODO,86},{0x808,8,TB_MODO - 12},{0x809,TB_BPM,72},{0x80A,TB_VOL,66},
                                {0x80C,TB_CENA,42},{0x80B,TB_BAT,42},{0x80D,TB_SALVAR,42}};
enum { COR_COMUM = 0x8A8A8A };
static u32 resumo3;
static u8 abrir;

static int filho(int id) { return WM_GetDialogItem(*(int *)(CTX3 + 0x2A0), id); }
static int xis(int id) { int h = filho(id); return h ? WM_GetWindowOrgX(h) : 0; }
static int visivel(int id) { int h = filho(id); return h && WM_IsVisible(h); }

static int le_slot(int slot, UiSlot *s)                        /* devolve a categoria (0..17) ou -1 */
{
    u32 cat = 0, id = 0, lig = 0;
    s->usado = 0;
    if (slot < 0 || slot > 11 || SlotInfo(slot, &cat, &id, &lig) != 0) return -1;
    int c = (signed char)(cat & 0xFF);
    if (c < 0 || c > 17) return -1;
    s->usado = 1; s->cat = c; s->ligado = (lig & 0xFF) != 0;
    nome_do_efeito(s->nome, c, id);
    return c;
}
static u32 cor_cat(int c) { return c < K_N ? ui_cat_cor[c] : 0xC4A4FE; }
static u32 fundo_cat(int c) { return c < K_N ? ui_cat_fundo[c] : 0x231A31; }

static void le_linha(short *p)                                 /* dados da 0x82C: x ini, x fim, x split, x mixer, split/mixer */
{
    int h = filho(0x82C);
    memset(p, 0, 20);
    if (h) GetUserData(h, p, 20);
}
#define DUPLA(p) (((u16)(p)[3] & 0xF000) == 0x8000)            /* marca posta pela v6: descida da Cadeia A */
#define SERIE(p) ((signed char)((p)[4] & 0xFF) == 6)

static void pinta_linhas(int w, int h)
{
    short p[10];
    le_linha(p);
    int y1 = 2, y2 = h - 3, ym = h / 2, xs = p[2], ox = xis(0x82C);
    int prim = 0x814 + (signed char)CTX3[0x2EA + 6], ult = 0x814 + (signed char)CTX3[0x2EA + 11];
    int a = 0, b = w - 1;                                      /* duas linhas, com ou sem Split/Mixer de fabrica */
    ui_linha(0, y1, w - 1, y1, 3, COR_COMUM);
    if (!visivel(0x80F) && xs >= 0 && xs < 0xFFF) {
        a = xis(prim) - ox - 14; if (a < 2) a = 2;
        ui_linha(xs, y1, xs, ym, 3, COR_COMUM); ui_linha(a < xs ? a : xs, ym, a < xs ? xs : a, ym, 3, COR_COMUM);
        ui_linha(a, ym, a, y2, 3, COR_COMUM);
    }
    if (!visivel(0x811) && p[3] >= 0 && p[3] < 0xFFF) {
        int xm = p[3];
        b = xis(ult) - ox + 68 + 14; if (b > w - 3) b = w - 3;
        ui_linha(xm, y1, xm, ym, 3, COR_COMUM); ui_linha(xm < b ? xm : b, ym, xm < b ? b : xm, ym, 3, COR_COMUM);
        ui_linha(b, ym, b, y2, 3, COR_COMUM);
    }
    ui_linha(a, y2, b, y2, 3, COR_COMUM);
}

static void desenha_cartao(const UiParam *p, int y, int w, u32 cor)
{
    ui_round(2, y, w - 4, 90, UI_RAIO, p->usado ? C_SURFACE : C_SUNK);
    if (!p->usado) return;
    ui_texto(14, y + 6, w - 28, 24, p->rotulo, F_19, C_SECOND, A_ESQ);
    ui_texto(14, y + 38, w - 88, 44, p->valor, F_28, C_PRIMARY, A_ESQ);
    ui_knob(w - 42, y + 54, 27, p->fracao_mil, cor);
}
#include "pedal_grade.c"

static void pilula(int x, int y, int w, int h, const char *s, int f, u32 fundo, u32 cor)
{
    ui_round(x, y, w, h, h / 2, fundo);
    ui_texto(x + 6, y, w - 12, h, s, f, cor, A_CENTRO);
}
static void inteiro(char *d, int v) { FN(0x80E5BCD0, void, int, char *, int)(v, d, 10); }
#include "pedal_linhas.c"

static int skin3(const int *k)
{
    int win = k[0], cmd = k[1];
    if (cmd == 5 || cmd == 6) return 0;
    if (cmd != 0x12) return SkinPadrao(k);
    int id = WM_GetId(win), w = WM_GetWindowSizeX(win), h = WM_GetWindowSizeY(win);
    u32 ub[44];
    const char *t = (const char *)ub;
    char b[16];
    u32 fundo = FN(0x80E00BE0, int, int)(win) ? C_RAISED : C_SURFACE;     /* apertado */

    if (id == 0x82F) { int f = *(int *)(CTX3 + 0x2E0), g = *(int *)(CTX3 + 0x3F4); if ((g >= 0x814 && g <= 0x81F) || (f >= 0x80E && f <= 0x81F) || f == 0x82A) return 0; }    /* o proprio item se mostra marcado */
    if (id == 0x82F) { ui_borda(1, 1, w - 2, h - 2, 14, 2, C_ACCENT); return 0; }        /* cursor: por cima, sem fundo */
    if (id == 0x82B) { ui_losango(w / 2, h / 2, 13, C_ACCENT); return 0; }                 /* no sendo arrastado */
    memset(ub, 0, sizeof ub);
    if (id == 0x82A || id >= 0x820) GetUserData(win, ub, 0x9C);
    ui_fill(0, 0, w, h, C_BG);
    if ((id >= 0x814 && id <= 0x81F) || id == 0x82A) { pinta_bloco(id, w, h); return 0; }
    switch (id) {
    case 0x82C: pinta_linhas(w, h); break;
    case 0x80E: case 0x80F: case 0x810: case 0x811:
        if (A.modo == AR_FABRICA) ui_linha(id < 0x810 ? w / 2 : 0, h / 2, id < 0x810 ? w - 1 : w / 2, h / 2, 3, COR_COMUM);
        pinta_ponta(id, w, h);
        break;
    case 0x812: case 0x813: {
        int cx = w / 2, cy = h / 2;
        if (A.modo != AR_FABRICA) { pinta_split(id, w, h); break; }
        ui_linha(0, cy, w - 1, cy, 3, COR_COMUM);
        ui_linha(cx, cy, cx, h - 1, 3, COR_COMUM);
        ui_losango(cx, cy, 13, *(int *)(CTX3 + 0x3F4) == id ? C_ACCENT : C_PRIMARY);
        break; }
    case 0x820: {
        UiSlot s;
        int c = le_slot(*(short *)(CTX3 + 0x358), &s);
        pilula(0, 4, w, 46, c < 0 ? "Vazio" : s.ligado ? "Ligado" : "Desligado", F_19, c >= 0 && s.ligado ? C_ACCENT : fundo,
               c >= 0 && s.ligado ? C_ONFILL : C_PRIMARY);
        break; }
    case 0x821: {
        UiSlot s;
        u32 cat = 0, pos = 0, lig = 0, cor = Cena() ? C_OFF : C_PRIMARY;   /* fora da cena 1 a fabrica trava a cadeia */
        int sl = *(short *)(CTX3 + 0x358), c = le_slot(sl, &s);
        pilula(0, 4, w, 46, c < 0 ? "Escolher efeito" : "", F_19, fundo, cor);
        if (c >= 0) {                                          /* nome e, embaixo, quanto o efeito gasta */
            char b[12] = "DSP ";
            int g = 0, i = 0;
            SlotInfo(sl, &cat, &pos, &lig); Separa(c, (int)(pos & 0xFFFF), &g, &i);
            porcento(b + 4, custo_de(c, (short)g, (short)i));
            ui_texto(4, 5, w - 8, 26, t + 0x28, F_19, cor, A_CENTRO);
            ui_texto(4, 29, w - 8, 18, b, F_14, C_SECOND, A_CENTRO);
        }
        break; }
    case 0x822: pilula(0, 4, w, 46, CTX3[0x3FE] == 1 ? "Fechar" : "Editar", F_19, fundo, C_PRIMARY); break;
    case 0x823: case 0x824: {
        u32 cat = 0, ef = 0, lig = 0;
        int pag = CTX3[0x360], ativo = pag > 0, sl = *(short *)(CTX3 + 0x358);
        if (id == 0x824)
            ativo = CTX3[0x3FC] == 0 && sl >= 0 && sl < 12 && SlotInfo(sl, &cat, &ef, &lig) == 0 && (signed char)cat >= 0
                    && TotalParam((signed char)cat, (int)ef) > pag * 3 + 3;
        pilula(1, 1, w - 4, h - 2, id == 0x823 ? "<" : ">", F_28, C_SUNK, ativo ? C_ACCENT : C_OFF);
        break; }
    case 0x829: ui_round(8, 8, w - 16, h - 16, UI_RAIO, 0x5A1414); ui_texto(8, 8, w - 16, h - 16, "Apagar", F_22, C_PRIMARY, A_CENTRO); break;
    case 0x828: pilula(0, (h - 46) / 2, w, 46, "+ Adicionar efeito", F_19, fundo, C_ACCENT); break;
    case 0x825: case 0x826: case 0x827: grade_pinta_cartao(win, id, w, h); break;
    case 0x806: pilula(0, 12, w, 48, "STOMP", F_17, fundo, C_PRIMARY); break;
    case 0x807: pilula(0, 12, w, 48, "FS", F_17, fundo, C_PRIMARY); break;
    case 0x808:
        ui_titulo_dsp(PresetTexto(PRESET), PresetNome(PRESET), 4, w - 4, UsoDsp());
        break;
    case 0x809:                                                /* BPM + volume: uma pilula em dois widgets */
        ui_round(0, 12, w + 40, 48, UI_RAIO, fundo); inteiro(b, Bpm());
        ui_texto(0, 14, w, 28, b, F_22, C_PRIMARY, A_CENTRO); ui_texto(0, 40, w, 16, "BPM", F_14, C_SECOND, A_CENTRO);
        break;
    case 0x80A:
        ui_round(-40, 12, w + 40, 48, UI_RAIO, fundo); inteiro(b, VolumePatch());
        ui_texto(0, 14, w, 28, b, F_22, C_PRIMARY, A_CENTRO); ui_texto(0, 40, w, 16, "VOL", F_14, C_SECOND, A_CENTRO);
        break;
    case 0x80B: pilula(0, 12, w, 48, "MOD", F_14, fundo, Cena() ? C_OFF : C_PRIMARY); break;
    case 0x80C: inteiro(b, Cena() + 1); pilula(0, 12, w, 48, b, F_28, C_SCENE, C_ONFILL); break;
    case 0x80D: ui_round(0, 12, w, 48, UI_RAIO, fundo); ui_disquete(w / 2, 36, C_PRIMARY); break;
    case 0x850: ui_texto(0, 0, 60, h - 1, t + 0x28, F_14, C_SECOND, A_DIR); break;
    }
    return 0;
}

static void poe_skin(int h, int (*f)(const int *))              /* so quando a fabrica repos a dela */
{
    if (!h) return;
    u8 *o = WM_Trava(h);
    int ja = *(u32 *)(o + 0x58) == ((u32)f | 1);
    WM_Solta(&o);
    if (!ja) SetSkin(h, f);
}
static void poe_skins(void)
{
    for (unsigned i = 0; i < sizeof MINHAS / sizeof *MINHAS; i++)
        for (int id = MINHAS[i][0]; id <= MINHAS[i][1]; id++) poe_skin(filho(id), skin3);
}

static int skin_moldura(const int *k);
static int item_lista(const int *k);
#define ListaDesenho3 FN(0x80E01644, void, int, int (*)(const int *))

__attribute__((used)) void meu_cb3(GuiMsg *m)
{
    if (m->id == WM_PAINT && CTX3) {
        ui_fill(0, 0, 800, 480, C_BG);
        if (!filho(0x82C)) return;
        pinta_fios();
        grade_pinta_mae();
        return;
    }
    if (m->id == 576 && CTX3 && m->data) grade_toque((const GuiPid *)m->data);
    CB3_FABRICA(m);
    if (m->id == WM_INIT_DIALOG) {                             /* move a barra antes de a fabrica posicionar o cursor */
        for (unsigned i = 0; i < sizeof TOPO / sizeof *TOPO; i++) {
            int h = WM_GetDialogItem(m->win, TOPO[i][0]);
            if (h) WM_SetWindowPos(h, TOPO[i][1], 0, TOPO[i][2], 72);
        }
        int l = WM_GetDialogItem(m->win, 0x833);
        if (l) ListaDesenho3(l, item_lista);
        resumo3 = 0; abrir = 1;
    }
}

__attribute__((used)) int meu_exec3(void)
{
    u8 *c = CTX3;
    int w = c ? *(int *)(c + 0x2A0) : 0;
    if (w) {
        for (int id = 0x801; id <= 0x805; id++) if (visivel(id)) WM_HideWindow(filho(id));
        poe_skins();
        poe_skin(filho(0x82E), skin_volume); poe_skin(filho(0x840), skin_moldura);
        if (abrir) {                                           /* abre ja com os parametros a mostra, como no prototipo */
            abrir = 0;
            if (c[0x3FE] == 0 && c[0x3FC] == 0) { c[0x3FE] = 1; return 0; }   /* o que o botao EDIT faz; a volta seguinte ja desenha aberto */
        }
        toque_de_novo(); arruma(); le_pan();
        grade_le(); grade_lugares();
        u32 h = 2166136261u;                                   /* muda algo que as nossas skins mostram? repinta */
        u8 cena = Cena();
        short v[5] = {(short)PRESET, Bpm(), VolumePatch(), cena, (short)UsoDsp()}, p[10];
        const char *nome = PresetNome(PRESET);
        le_linha(p);
        h = mistura(h, (u8 *)v, 10); h = mistura(h, (u8 *)p, 10);
        for (int i = 0; nome && nome[i] && i < 24; i++) h = mistura(h, (const u8 *)nome + i, 1);
        h = mistura(h, c + 0x3F4, 4); h = mistura(h, c + 0x358, 2); h = mistura(h, c + 0x360, 1);
        h = mistura(h, c + 0x3FC, 4); h = mistura(h, c + 0x2EA, 12);
        h = mistura(h, c + 0x2E0, 4); h = mistura(h, c + 0x428, 8); h = mistura(h, (u8 *)pan_txt, 4); h = mistura(h, (u8 *)&A, sizeof A); h = mistura(h, (u8 *)&Par, sizeof Par);
        for (int i = 0; i < 12; i++) {
            u32 q[3] = {0, 0, 0};
            q[0] = SlotInfo(i, &q[0], &q[1], &q[2]) ? 0xFF : q[0] & 0xFF; q[2] &= 0xFF;
            h = mistura(h, (u8 *)q, 12);
        }
        if (h != resumo3) {
            resumo3 = h;
            WM_InvalidateWindow(w);
            for (unsigned i = 0; i < sizeof MINHAS / sizeof *MINHAS; i++)
                for (int id = MINHAS[i][0]; id <= MINHAS[i][1]; id++) if (visivel(id)) WM_InvalidateWindow(filho(id));
        }
    }
    return GUI_Exec();
}
