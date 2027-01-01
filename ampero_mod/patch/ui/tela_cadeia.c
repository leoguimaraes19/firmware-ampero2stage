/* Tela Stomp/Cadeia: igual a V.chain() + graph() de prototipo_ui/index.html (Split em qualquer posicao: k comuns + A + B). */
#include "ui.h"
void ui_topbar(const UiDados *d);
void ui_dock(const UiDados *d, int y);

static void bloco(const UiDados *d, int i, int x, int y, int w, int h)
{
    const UiSlot *s = &d->slot[i];
    int sel = d->sel == i;
    if (!s->usado) {
        ui_borda(x, y, w, h, 12, 2, sel ? C_ACCENT : C_EDGE);
        ui_texto(x, y, w, h, "+", F_28, C_OFF, A_CENTRO);
        return;
    }
    u32 cor = s->ligado ? ui_cat_cor[s->cat] : C_QUIET;
    ui_round(x, y, w, h, 12, s->ligado ? ui_cat_fundo[s->cat] : C_SUNK);
    if (sel) ui_borda(x, y, w, h, 12, 3, cor);
    ui_texto(x, y + 12, w, 24, ui_cat_nome[s->cat], F_19, cor, A_CENTRO);
    ui_texto(x + 4, y + 38, w - 8, 18, s->nome, F_14, cor, A_CENTRO);
}

static void no(int cx, int cy, const char *t)
{
    ui_round(cx - 20, cy - 14, 40, 28, 14, C_PRIMARY);
    ui_texto(cx - 20, cy - 14, 40, 28, t, F_14, C_BG, A_CENTRO);
}

void tela_cadeia(const UiDados *d)
{
    const int H = 70;
    ui_fill(0, 0, 800, 480, C_BG);
    ui_topbar(d);
    if (d->split == 0) {                                /* serie de 12 em duas linhas */
        ui_linha(40, 130, 750, 130, 3, C_EDGE); ui_linha(750, 130, 750, 190, 3, C_EDGE);
        ui_linha(50, 190, 750, 190, 3, C_EDGE); ui_linha(50, 190, 50, 246, 3, C_EDGE);
        ui_linha(50, 246, 760, 246, 3, C_EDGE);
        for (int i = 0; i < 12; i++) bloco(d, i, 80 + (i % 6) * 108, i < 6 ? 95 : 211, 92, H);
        no(34, 130, "IN"); no(766, 246, "OUT");
    } else {
        int k = d->split, r = 12 - k, a = (r + 1) / 2, b = r / 2, n = k + a;
        int pitch = 660 / n < 84 ? 660 / n : 84, w = pitch - 6 < 72 ? pitch - 6 : 72;
        int yA = 130, yB = 236, sx = 70 + k * pitch - 3;
        ui_linha(34, yA, 70 + n * pitch + 6, yA, 3, C_EDGE);
        ui_linha(sx, yA, sx, yB, 3, C_EDGE);
        ui_linha(sx, yB, 70 + (k + b) * pitch + 6, yB, 3, C_EDGE);
        for (int i = 0; i < n; i++) bloco(d, i, 70 + i * pitch + 3, yA - H / 2, w - 4, H);
        for (int j = 0; j < b; j++) bloco(d, n + j, 70 + (k + j) * pitch + 3, yB - H / 2, w - 4, H);
        no(30, yA, "IN");
        ui_losango(sx, yA, 15, C_PRIMARY);
        no(772, yA, "A-L"); no(772, yB, "B-R");
        char t[40] = "Comum ", *p = t + 6;
        *p++ = '0' + k; for (const char *q = " - Cadeia A "; *q; ) *p++ = *q++;
        *p++ = '0' + a; for (const char *q = " - Cadeia B "; *q; ) *p++ = *q++;
        *p++ = '0' + b; *p = 0;
        ui_texto(70, yB + 40, 420, 22, t, F_19, C_SECOND, A_ESQ);
    }
    const UiSlot *s = &d->slot[d->sel];
    ui_round(20, 318, 110, 46, 23, s->usado && s->ligado ? C_ACCENT : C_SURFACE);
    ui_texto(20, 318, 110, 46, !s->usado ? "Vazio" : s->ligado ? "Ligado" : "Desligado", F_19,
             s->usado && s->ligado ? C_ONFILL : C_PRIMARY, A_CENTRO);
    ui_round(140, 318, 230, 46, 23, C_SURFACE);
    ui_texto(150, 318, 210, 46, s->usado ? s->nome : "Escolher efeito", F_19, C_PRIMARY, A_CENTRO);
    ui_round(380, 318, 110, 46, 23, C_SURFACE);
    ui_texto(380, 318, 110, 46, "Editar", F_19, C_PRIMARY, A_CENTRO);
    ui_round(500, 318, 288, 46, 23, C_SURFACE);
    ui_texto(500, 318, 288, 46, d->split ? "Dupla L/R" : "Serie de 12", F_19, C_PRIMARY, A_CENTRO);
    ui_dock(d, 374);
}
