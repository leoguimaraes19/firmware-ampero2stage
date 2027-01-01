/* Tela Patch (modo Patch): igual a V.patch() de prototipo_ui/index.html. */
#include "ui.h"
void ui_topbar(const UiDados *d);
void ui_dock(const UiDados *d, int y);

const u32 ui_cor_patch[5] = {0x3CF064, 0x2F8CFF, 0xFF8A2E, 0xE64CFF, 0x1ED2C8};

void ui_paragrafo(int x, int y, int w, int alt, int max, const char *s, u32 cor)   /* quebra nos espacos */
{
    char l[24];
    int f = F_22, k = 0;
    for (const char *p = s; ; p++) {                    /* palavra comprida demais: letra menor */
        if (*p && *p != ' ') { if (k < 23) l[k++] = *p; continue; }
        l[k] = 0; k = 0;
        if (l[0] && ui_largura(l, F_22) > w) f = F_17;
        if (!*p) break;
    }
    while (*s && max--) {
        int n = 0, corte = 0;
        while (s[n] && n < 23) {
            l[n] = s[n]; l[n + 1] = 0; n++;
            if (ui_largura(l, f) > w) { n--; break; }
            if (!s[n] || s[n] == ' ') corte = n;
        }
        if (!corte || !max) corte = n;
        if (!corte) return;
        for (int i = 0; i < corte; i++) l[i] = s[i];
        l[corte] = 0;
        ui_texto(x, y, w + 4, alt, l, f, cor, A_ESQ);
        y += alt; s += corte;
        while (*s == ' ') s++;
    }
}

void tela_patch(const UiDados *d)
{
    ui_fill(0, 0, 800, 480, C_BG);
#ifdef TESTE_FONTES
    static const char *const nome[] = {"16B","20B","32B","21","23","25","30","35","46","55","61","80","N26","N40","I60"};
    for (int i = 0; i < 15; i++) {
        int y = i < 8 ? i * 60 : (i - 8) * 68, x = i < 8 ? 0 : 400;
        ui_texto(x, y, 60, 30, nome[i], F_17, C_ACCENT, A_ESQ);
        ui_texto(x + 50, y, 350, 60, "Ab<> 12-3 Patch", 100 + i, C_PRIMARY, A_ESQ);
    }
    return;
#endif
    ui_topbar(d);
    ui_fill(8, 98, 784, 2, C_EDGE);                     /* cadeia: fio e 12 blocos */
    for (int i = 0; i < 12; i++) {
        const UiSlot *s = &d->slot[i];
        ui_bloco(s->usado ? s->cat : -1, 26 + i * 64, 77, 44, s->ligado, 0);
    }
    ui_texto(0, 134, 54, 222, "<", F_46, C_SECOND, A_CENTRO);
    ui_texto(746, 134, 54, 222, ">", F_46, C_SECOND, A_CENTRO);
    for (int i = 0; i < 5; i++) {                       /* os 5 patches do banco: ladrilhos, o atual preenchido */
        int x = 56 + i * 139, sel = i == d->no_banco;
        char n[2] = {(char)('1' + i), 0};
        ui_round(x, 134, 132, 222, UI_RAIO, sel ? C_ACCENT : C_SURFACE);
        ui_texto(x + 12, 140, 60, 56, n, F_46, sel ? C_ONFILL : ui_cor_patch[i], A_ESQ);
        ui_paragrafo(x + 12, 204, 112, 28, 3, d->banco[i], sel ? C_ONFILL : C_PRIMARY);
        if (sel) {                                      /* amplificador do patch atual */
            for (int k = 0; k < 12; k++) if (d->slot[k].usado && d->slot[k].cat == K_AMP) {
                ui_texto(x + 12, 324, 112, 24, d->slot[k].nome, F_14, C_ONFILL, A_ESQ); break;
            }
        }
    }
    ui_dock(d, 366);
}
