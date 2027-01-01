/* Ligacao das telas novas com o firmware V1.7.0 do pedal (NAO TESTADO NO APARELHO).
   - implementa ui.h com a biblioteca grafica do firmware (gui_api.h, docs/ui/API-GRAFICA.md);
   - le os dados da tela Patch (docs/ui/TELA-PATCH.md);
   - meu_cb / meu_exec: gancho da tela 2 (Patch e, no modo Stomp, os footswitches: pedal_fs.c). */
#include "ui.h"
#include "gui_api.h"

#define B 0x80DB3AD0u
#define AT(arq, ret, ...) FN((arq) + B, ret, __VA_ARGS__)        /* atalho do codigo de tela (arq = offset no arquivo) */

#define PresetTexto   AT(0x4D066, const char *, int)
#define PresetNome    AT(0x4D070, const char *, int)
#define Bpm           AT(0x4CA62, short, void)
#define VolumePatch   AT(0x4CA4E, short, void)
#define Cena          AT(0x4CA8A, u8, void)
#define ModoStomp     AT(0x4CA6C, u8, void)
#define SlotDaPos     AT(0x4CA9E, int, int)
/* 0..100: maior entre custo/460 (nucleo 1) e custo/660 (nucleo 2), pela mensagem do patch em 0x20009C48 */
#define UsoDsp        FN(0x4A268, int, void)
#define SlotInfo      AT(0x4C59E, int, int, u32 *, u32 *, u32 *)
#define GetUserData   AT(0x4C5D0, int, int, void *, int)
#define GUI_Exec      AT(0x4C8D2, int, void)
#define PosDoId       AT(0x6CADC, int, int, u32)
#define Separa        AT(0x6E040, void, int, int, int *, int *)
#define NomeEfeito    AT(0x70B2C, const char *, int, int, int)
#define AcaoWidget    AT(0x4DB38, void, int)                  /* 0x357A8(id): o que a fabrica faz no clique do widget */
#define PostaEvento   FN(0x0003AB3C, void, int, int, int, int)  /* fila de eventos do painel: (2, footswitch, 1 apertou / 3 soltou, 0) */
#define CB_FABRICA    ((void (*)(GuiMsg *))0x80E4D975u)

#define P     ((volatile u8 *)0x20006570u)
#define PRESET (*(volatile short *)(P + 0xA90))
#define CTX   (*(u8 *volatile *)0x812677F8u)

/* ---------- utilidades sem biblioteca C ---------- */
void *memset(void *d, int c, unsigned n) { u8 *p = d; while (n--) *p++ = (u8)c; return d; }
void *memcpy(void *d, const void *s, unsigned n) { u8 *p = d; const u8 *q = s; while (n--) *p++ = *q++; return d; }
static void copia(char *d, const char *s, int max) { int i = 0; for (; s && s[i] && i < max - 1; i++) d[i] = s[i]; d[i] = 0; }
static u32 bgr(u32 c) { return (c >> 16 & 0xFF) | (c & 0xFF00) | (c & 0xFF) << 16; }

/* ---------- ui.h no pedal ---------- */
void ui_fill(int x, int y, int w, int h, u32 cor)
{
    if (w <= 0 || h <= 0) return;
    GUI_SetColor(bgr(cor)); GUI_FillRect(x, y, x + w - 1, y + h - 1);
}
void ui_round(int x, int y, int w, int h, int r, u32 cor)
{
    if (w <= 0 || h <= 0) return;
    if (r > UI_RAIO) r = UI_RAIO;
    if (r > h / 2 - 2) r = h / 2 - 2;               /* com r = h/2 o emWin nao desenha (visto no emulador) */
    if (r > w / 2 - 2) r = w / 2 - 2;
    if (r < 2) { ui_fill(x, y, w, h, cor); return; }
    int k = 2 * r + 4, x1 = x + w - 1, y1 = y + h - 1;
    GUI_SetColor(bgr(cor));
    if (w < 2 * k || h < k) { GUI_AA_FillRoundedRect(x, y, x1, y1, r); return; }
    /* o preenchimento AA e muito caro (visto no emulador): so nos cantos; o miolo e retangulo simples */
    for (int b = 0; b < (h > k ? 2 : 1); b++) {
        int t = b ? y1 - k + 1 : y;
        GUI_AA_FillRoundedRect(x, t, x + k - 1, t + k - 1, r);
        GUI_AA_FillRoundedRect(x1 - k + 1, t, x1, t + k - 1, r);
    }
    GUI_FillRect(x + r, y, x1 - r, y1);
    GUI_FillRect(x, y + r, x1, y1 - r);
}
void ui_borda(int x, int y, int w, int h, int r, int esp, u32 cor)
{
    int m = esp / 2;
    if (r > UI_RAIO) r = UI_RAIO;
    GUI_SetColor(bgr(cor)); GUI_SetPenSize((u8)esp);
    GUI_AA_DrawRoundedRect(x + m, y + m, x + w - 1 - m, y + h - 1 - m, r);
    GUI_SetPenSize(1);
}
void ui_linha(int x0, int y0, int x1, int y1, int esp, u32 cor)
{
    int a = esp / 2;
    if (y0 == y1) ui_fill(x0 < x1 ? x0 : x1, y0 - a, (x1 > x0 ? x1 - x0 : x0 - x1) + 1, esp, cor);
    else if (x0 == x1) ui_fill(x0 - a, y0 < y1 ? y0 : y1, esp, (y1 > y0 ? y1 - y0 : y0 - y1) + 1, cor);
    else { GUI_SetColor(bgr(cor)); GUI_SetPenSize((u8)esp); GUI_DrawLine(x0, y0, x1, y1); GUI_SetPenSize(1); }
}
void ui_losango(int cx, int cy, int r, u32 cor)
{
    GuiPoint p[4] = {{0, (short)-r}, {(short)r, 0}, {0, (short)r}, {(short)-r, 0}};
    GUI_SetColor(bgr(cor)); GUI_FillPolygon(p, 4, cx, cy);
}
/* seno de 0..90 graus, de 5 em 5, x1024 */
static const short SENO[19] = {0,89,178,265,350,433,512,587,658,724,784,839,887,928,962,989,1008,1020,1024};
static int seno(int g)
{
    int s = 1;
    g %= 360; if (g < 0) g += 360;
    if (g >= 180) { g -= 180; s = -1; }
    if (g > 90) g = 180 - g;
    int i = g / 5, v = SENO[i];
    if (g % 5) v += (SENO[i + 1] - v) * (g % 5) / 5;
    return s * v;
}
void ui_knob(int cx, int cy, int r, int mil, u32 cor)          /* curso de 270 graus, zero embaixo a esquerda */
{
    if (mil < 0) mil = 0;
    if (mil > 1000) mil = 1000;
    int a = 225 - 270 * mil / 1000;
    GUI_SetPenSize(4);
    GUI_SetColor(bgr(C_RAISED)); GUI_AA_DrawArc(cx, cy, r, r, -45, 225);
    if (a < 224) { GUI_SetColor(bgr(cor)); GUI_AA_DrawArc(cx, cy, r, r, a, 225); }
    GUI_SetColor(bgr(C_BG)); GUI_AA_FillCircle(cx, cy, r - 6);
    int c = seno(a + 90), s = seno(a);
    GUI_SetPenSize(3); GUI_SetColor(bgr(C_PRIMARY));
    GUI_AA_DrawLine(cx + 6 * c / 1024, cy - 6 * s / 1024, cx + (r - 8) * c / 1024, cy - (r - 8) * s / 1024);
    GUI_SetPenSize(1);
}
#define ICONES_CAT  ((const char *const *)0x812684F4u)            /* [0] = nenhum, [1..18] = categorias */
#define FONTE_ICONE ((const void *)0x81058A20u)
void ui_icone(int cat, int x, int y, int w, int h, u32 cor)
{
    GuiRect r = {(short)x, (short)y, (short)(x + w - 1), (short)(y + h - 1)};
    if (cat < 0 || cat > 17) return;
    GUI_SetFont(FONTE_ICONE); GUI_SetTextMode(GUI_TM_TRANS); GUI_SetColor(bgr(cor));
    GUI_DispStringInRect(ICONES_CAT[cat + 1], &r, GUI_TA_HCENTER | GUI_TA_VCENTER);
}
void ui_bloco(int cat, int x, int y, int lado, int ligado, int sel)
{
    u32 cor = cat < 0 ? C_EDGE : cat < K_N ? ui_cat_cor[cat] : 0xB08CFF;
    ui_round(x, y, lado, lado, UI_RAIO, sel ? C_RAISED : cat < 0 ? C_SUNK : C_BG);
    if (cat < 0) {
        int m = lado / 2, t = lado / 7;
        ui_fill(x + m - t, y + m - 1, 2 * t + 1, 2, sel ? C_PRIMARY : C_OFF); ui_fill(x + m - 1, y + m - t, 2, 2 * t + 1, sel ? C_PRIMARY : C_OFF);
        if (sel) ui_borda(x, y, lado, lado, UI_RAIO, 2, C_PRIMARY);
        return;
    }
    ui_borda(x, y, lado, lado, UI_RAIO, lado > 50 ? 3 : 2, ligado ? cor : C_LINE);
    ui_icone(cat, x, y, lado, lado, ligado ? C_PRIMARY : C_OFF);
}
#ifdef TESTE_FONTES
static const void *const TODAS[] = {FONT_ASCII_16B, FONT_ASCII_20B, FONT_ASCII_32B, FONT_ASCII_21, FONT_ASCII_23,
    FONT_ASCII_25, FONT_ASCII_30, FONT_ASCII_35, FONT_ASCII_46, FONT_ASCII_55, FONT_ASCII_61, FONT_ASCII_80,
    FONT_NUM_26, FONT_NUM_40, FONT_ICONES_60};
#endif
static const void *fonte(int f)
{
#ifdef TESTE_FONTES
    if (f >= 100) return TODAS[f - 100];
#endif
    switch (f) {
    /* mapa conferido no emulador (35 e 55 sao fontes de icones; 21/23/30 finas; 20B/25/32B/46/61/80 negrito) */
    case F_14: return FONT_ASCII_16B;
    case F_17: return FONT_ASCII_20B;
    case F_19: return FONT_ASCII_23;
    case F_22: return FONT_ASCII_25;
    case F_28: return FONT_ASCII_32B;
    case F_34: return FONT_ASCII_46;
    case F_46: return FONT_ASCII_61;
    case F_52: return FONT_ASCII_61;
    default:   return FONT_ASCII_80;
    }
}
void ui_texto(int x, int y, int w, int h, const char *s, int f, u32 cor, int alinha)
{
    char t[48];
    int n;
    if (!s || !*s || w <= 0) return;
    GUI_SetFont(fonte(f));
    GUI_SetTextMode(GUI_TM_TRANS);
    GUI_SetColor(bgr(cor));
    copia(t, s, sizeof t);
    for (n = 0; t[n]; n++) {}
    if (GUI_GetStringDistX(t) > w) {                     /* corta com ".." */
        while (n > 1) {
            t[--n] = 0; t[n - 1] = '.';
            if (n >= 2) t[n - 2] = '.';
            if (GUI_GetStringDistX(t) <= w) break;
        }
    }
    GuiRect r = {(short)x, (short)y, (short)(x + w - 1), (short)(y + h - 1)};
    GUI_DispStringInRect(t, &r, (alinha == A_CENTRO ? GUI_TA_HCENTER : alinha == A_DIR ? GUI_TA_RIGHT : GUI_TA_LEFT) | GUI_TA_VCENTER);
}

int ui_largura(const char *s, int f) { GUI_SetFont(fonte(f)); return GUI_GetStringDistX(s); }

/* ---------- dados ---------- */
static UiDados D;
static u8 valido;
static u32 resumo_atual;
static int banco_cache = -1, carregado_cache = -1;

static void nome_do_efeito(char *d, int cat, u32 id)
{
    int pos = (int)(id & 0xFFFF), g = 0, i = 0;    /* SlotInfo ja da a posicao na lista da categoria (visto no emulador) */
    d[0] = 0;
    if (pos < 0) return;
    Separa(cat, pos, &g, &i);
    copia(d, NomeEfeito(cat, g, i), 24);
}

static int fx16(u32 b)                                   /* float IEEE -> inteiro *16, sem libgcc */
{
    int e = (int)(b >> 23 & 0xFF) - 127, m = (int)((b & 0x7FFFFF) | 0x800000), v;
    if (e < -4) return 0;
    if (e > 22) e = 22;
    v = e - 19 >= 0 ? m << (e - 19) : m >> (19 - e);
    return b >> 31 ? -v : v;
}

static void le_param_de(int h, UiParam *p)                  /* cartao de knob (telas 2 e 3 usam o mesmo widget) */
{
    u32 buf[40];
    p->usado = 0;
    if (!h) return;
    memset(buf, 0, sizeof buf);
    GetUserData(h, buf, 0x9C);
    const char *rot = (const char *)buf + 0x44, *val = (const char *)buf + 0x67;
    int mn = fx16(buf[0x38 / 4]), mx = fx16(buf[0x3C / 4]), v = fx16(buf[0x40 / 4]);
    copia(p->rotulo, rot, sizeof p->rotulo);
    copia(p->valor, val, sizeof p->valor);
    p->fracao_mil = mx > mn ? (v - mn) * 1000 / (mx - mn) : 0;
    p->cor = 0;
    for (int c = 0; c < K_N; c++) {                       /* rotulo "3-DRV Gain": cor da categoria */
        const char *a = ui_cat_nome[c], *b = rot;
        while (*b && *b != '-') b++;
        if (*b) b++;
        int j = 0;
        while (a[j] && a[j] == b[j]) j++;
        if (!a[j] && j) { p->cor = ui_cat_cor[c]; break; }
    }
    p->usado = rot[0] != 0;
}

static void le_param(int k, UiParam *p) { le_param_de(WM_GetDialogItem(*(int *)(CTX + 0x2A0), 0x801 + k), p); }

static void preenche(void)
{
    int n = *(volatile short *)(P + 0xA90), car = *(volatile short *)(P + 0xC);
    copia(D.preset, PresetTexto(n), sizeof D.preset);
    copia(D.nome, PresetNome(n), sizeof D.nome);
    if (n / 5 != banco_cache || car != carregado_cache) {   /* nomes do banco: le a flash so quando muda */
        for (int i = 0; i < 5; i++) copia(D.banco[i], PresetNome(n / 5 * 5 + i), sizeof D.banco[i]);
        banco_cache = n / 5; carregado_cache = car;
    }
    D.no_banco = n % 5;
    copia(D.banco[D.no_banco], D.nome, sizeof D.banco[0]);  /* o nome pode ter acabado de ser salvo */
    D.dsp = UsoDsp(); D.bpm = Bpm(); D.volume = VolumePatch(); D.cena = Cena(); D.modo_stomp = ModoStomp();
    for (int i = 0; i < 12; i++) {
        u32 cat = 0, id = 0, lig = 0;
        UiSlot *s = &D.slot[i];
        s->usado = 0;
        if (SlotInfo(SlotDaPos(i), &cat, &id, &lig) != 0) continue;
        int c = (signed char)(cat & 0xFF);
        if (c < 0 || c > 17) continue;                      /* vazio */
        s->usado = 1; s->cat = c; s->ligado = (lig & 0xFF) != 0;
        nome_do_efeito(s->nome, c, id);
    }
    for (int k = 0; k < 3; k++) le_param(k, &D.param[k]);
    for (int k = 0; k < 3; k++) D.medidor[k] = 0;            /* medidores: escala nao confirmada, fica vazio */
    valido = 1;
}

static u32 mistura(u32 h, const volatile u8 *p, int n) { while (n--) h = (h ^ *p++) * 16777619u; return h; }

static u32 calcula_resumo(void)
{
    u8 *c = CTX;
    u32 h = 2166136261u, buf[40];
    h = mistura(h, P + 0xA90, 2); h = mistura(h, P + 0xC, 2);
    u8 cena = Cena(), dsp = (u8)UsoDsp();
    h = mistura(h, &cena, 1); h = mistura(h, &dsp, 1);
    h = mistura(h, P + 0x277C + cena * 2, 2); h = mistura(h, P + 0x2772 + cena * 2, 2); h = mistura(h, P + 0x3A7, 1);
    h = mistura(h, P + 0xB7F, 12); h = mistura(h, P + 0x272C + cena * 0xE, 12);
    h = mistura(h, (const u8 *)0x20007070u, 16);
    h = mistura(h, c + 0x2C0, 1); h = mistura(h, c + 0x31C, 4);
    for (int k = 0; k < 3; k++) {
        int w = WM_GetDialogItem(*(int *)(c + 0x2A0), 0x801 + k);
        if (!w) continue;
        GetUserData(w, buf, 0x9C);
        h = mistura(h, (u8 *)buf + 0x38, 12); h = mistura(h, (u8 *)buf + 0x44, 12); h = mistura(h, (u8 *)buf + 0x67, 8);
    }
    return h;
}

void ui_topbar(const UiDados *d);
static int fica_fs(int id);
static void pinta_fs(void);
static void atualiza_fs(int w);
static void poe_skin(int h, int (*f)(const int *));
static int skin_volume(const int *k);

static void esconde_filhos(int w)
{
    for (int id = 0x801; id <= 0x829; id++) {
        if (CTX[0x2C0] && fica_fs(id)) continue;                /* modo Stomp: cartoes de fabrica com a nossa pintura */
        if (id == 0x804 || id == 0x805 || (id >= 0x823 && id <= 0x828)) continue;   /* 0x824..0x828: sobreposicao de volume */
        int h = WM_GetDialogItem(w, id);
        if (h && WM_IsVisible(h)) WM_HideWindow(h);
    }
}

/* ---------- gancho ---------- */
/* toque: os widgets da fabrica estao escondidos, entao o toque chega na janela (msg 576). Agimos ao soltar,
   no ponto em que o dedo desceu. Retangulos = layout de tela_patch.c / tela_comum.c. */
static int toque_x = -1, toque_y = -1;
static int dentro(int x, int y, int w, int h) { return toque_x >= x && toque_x < x + w && toque_y >= y && toque_y < y + h; }
static void toque(const GuiPid *t)
{
    if (t->pressed) {
        if (toque_x >= 0) return;
        toque_x = t->x; toque_y = t->y;
        for (int k = 0; k < 3 && !CTX[0x2C0]; k++)           /* knobs: avisar ja na descida; a fabrica separa curto de longo (tela 6) */
            if (dentro(8 + k * 262, 366, 260, 108)) { AcaoWidget(0x801 + k); toque_y = -1000; break; }
        return;
    }
    if (toque_x < 0) return;
    int id = 0;
    int fs = CTX[0x2C0] != 0;                                /* modo Stomp: so o cartao do patch muda de lugar */
    if (dentro(0, fs ? 78 : 134, fs ? 66 : 54, fs ? 136 : 222)) id = 0x807;                    /* < */
    else if (dentro(fs ? 414 : 746, fs ? 78 : 134, fs ? 66 : 54, fs ? 136 : 222)) id = 0x808;   /* > */
    else if (dentro(TB_MENU, 0, 46, 72)) id = 0x812;         /* menu -> ajustes */
    else if (dentro(TB_MODO, 0, 86, 72)) id = 0x80B;         /* Patch/Stomp */
    else if (dentro(TB_BPM, 0, 72, 72)) id = 0x80E;          /* BPM */
    else if (dentro(TB_VOL, 0, 66, 72)) id = 0x80F;          /* volume */
    else if (dentro(TB_BAT, 0, 46, 72)) id = 0x811;          /* bateria */
    else if (dentro(TB_SALVAR, 0, 46, 72)) id = 0x813;       /* salvar */
    else if (dentro(0, 0, TB_MODO, 72) || (fs && dentro(66, 78, 348, 136))) id = 0x816;          /* numero/nome do preset */
    else if (fs) {}
    else if (toque_y >= 134 && toque_y < 356) {              /* 5 patches do banco */
        int n = *(volatile short *)(P + 0xA90), car = *(volatile short *)(P + 0xC);
        for (int i = 0; i < 5; i++)                          /* carrega o patch, como pisar no footswitch; o atual nao recarrega */
            if (dentro(56 + i * 139, 134, 132, 222) && n / 5 * 5 + i != car) { PostaEvento(2, i, 1, 0); PostaEvento(2, i, 3, 0); }
    }
    toque_x = toque_y = -1;
    if (id == 0x816) *(int *)(CTX + 0x31C) = *(int *)(CTX + 0x320) = id;             /* sem isto o 1o toque so move o foco */
    if (id) { AcaoWidget(id); valido = 0; }
}

__attribute__((used)) void meu_cb(GuiMsg *m)
{
    u8 *c = CTX;
    if (m->id == WM_PAINT && c) {
        if (!valido) preenche();
        if (c[0x2C0]) pinta_fs(); else tela_patch(&D);
        return;
    }
    if (m->id == 576 && c && m->data) { toque((const GuiPid *)m->data); return; }
    CB_FABRICA(m);
    if (m->id == WM_INIT_DIALOG && c) { esconde_filhos(m->win); valido = 0; }
}

__attribute__((used)) int meu_exec(void)
{
    static u8 modo_antes = 0xFF;
    u8 *c = CTX;
    if (c) {
        int w = *(int *)(c + 0x2A0);
        if (c[0x2C0] != modo_antes) { modo_antes = c[0x2C0]; valido = 0; }
        esconde_filhos(w);
        poe_skin(WM_GetDialogItem(w, 0x828), skin_volume);
        if (c[0x2C0]) atualiza_fs(w);
        else {
            u32 r = calcula_resumo();
            if (r != resumo_atual || !valido) { preenche(); WM_InvalidateWindow(w); }
            resumo_atual = r;
        }
    }
    return GUI_Exec();
}

#include "pedal_cadeia.c"
#include "pedal_escolha.c"
#include "pedal_fs.c"
#include "pedal_afinador.c"
#include "pedal_looper.c"
#include "pedal_global.c"
#include "pedal_salvar.c"
#include "pedal_janelas.c"
#include "pedal_lista.c"
#include "pedal_bateria.c"
#include "pedal_ajustes.c"
#include "pedal_midi.c"
#include "pedal_calibra.c"
#include "pedal_clone.c"
