/* Efeitos VFX (github.com/tonefx-hub/vfx-guitar-plugin-spec) no MCU do Ampero II Stage V1.7.0. Ligado por patch_vfx_spec.py.
 * - Cada container instalado aparece no bloco dele (DYN, FREQ, WAH, DRV, EQ, MOD, DLY, RVB), num grupo "VFX" depois dos de fabrica.
 *   O firmware consulta tudo por tabelas com uma funcao por categoria; a parte de baixo deste arquivo fica no lugar delas.
 * - Os 30 slots de Sound Clone sao so o armazenamento. O preset guarda categoria + id_mod(identificador), nunca o slot.
 * - Comandos 0x1000, 0x1001 e 0x1003 (spec/08-transport.md) por USB e por Bluetooth, ao lado do protocolo da Hotone.
 * Nada aqui foi executado num pedal. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32;
#include "fabrica.h"                    /* FAB[29][18], NGRUPOS[18], NTOTAL[18]: gerado pelo patch a partir da imagem original */

#define LE      ((int (*)(int, int, void *, int))0x105A1)   /* (tipo, n, destino, tamanho) -> bytes lidos; tipo 5 = slot */
#define GRAVA   ((int (*)(int, void *))0x3ACE5)             /* (slot, registro de 8864 bytes), o mesmo do comando da Hotone */
#define AVISA   ((void (*)(int, int, int, u32))0x3AB3D)     /* telas: a lista de slots mudou */
#define ENVIA   ((void (*)(void))0x273FD)                   /* arquivos dos slots e preset, para o DSP */
#define PEGA    ((void *(*)(u32))0x735)
#define SOLTA   ((void (*)(void *))0x793)
#define ONDE    ((int (*)(int, u32, int *, int *))0x10329)
#define MAPA    (*(const u32 *)0x10388)
enum { USB, BT };                                           /* os dois receptores rodam em sequencia, no mesmo laco */
#define LE_SYSEX(canal, b, max) ((int (*)(u8 *, int))((canal) == USB ? 0x34A6B : 0x6B8D))(b, max)
#define MANDA(canal, b, n)      ((int (*)(const u8 *, int))((canal) == USB ? 0x34AC1 : 0x6BD3))(b, n)

enum { SLOTS = 30, REG = 8864, CAB = 24, CLO = 0x88, INI = CAB + CLO, MAXC = 8704 };
#define TARGET  "ampero-sharc\0\0\0\0"     /* o nome do alvo no SDK, igual no Stage e no Stomp */
#define ANTIGO_ALVO "ampero2-stage\0\0\0"  /* arquivos feitos antes da troca de nome, .clo inclusive: o mesmo ABI */
#define ABI     1

static u32 w32(const void *p) { const u8 *b = p; return b[0] | b[1] << 8 | b[2] << 16 | (u32)b[3] << 24; }
static u32 w16(const void *p) { const u8 *b = p; return b[0] | b[1] << 8; }
void *memset(void *d, int v, u32 n) { u8 *p = d; while (n--) { *p++ = v; __asm volatile(""); } return d; }
void *memcpy(void *d, const void *s, u32 n) { u8 *p = d; const u8 *q = s; while (n--) { *p++ = *q++; __asm volatile(""); } return d; }
static int igual(const void *a, const void *b, u32 n) { const u8 *p = a, *q = b; while (n--) if (*p++ != *q++) return 0; return 1; }

/* ------------------------------------------------ container */
/* gate pre wah drive amp eq mod delay reverb -> categoria do pedal. amp nao e aceito */
static const signed char CATEGORIA[9] = { 0, 1, 2, 3, -1, 8, 9, 10, 11 };
static int bloco_de(int cat) { int b; for (b = 0; b < 9; b++) if (CATEGORIA[b] == cat && cat >= 0) return b; return -1; }

struct botao { char nome[16]; float min, max, padrao, passo; char unidade[8]; u8 tipo, chave; u16 lista; };   /* 44 bytes */
struct desc { u32 magica; u16 tam; u8 n, zero; u32 soma; struct botao b[]; };
struct extra { u32 magica; u8 cauda, custo, n, zero; char categoria[12]; u8 u[][2]; };    /* por botao: unidade, bandeiras da consulta */
enum { NUMERO, LISTA, LIGA, TEMPO };
#define KNB1 0x31424E4Bu
#define DSC1 0x31435344u
#define MAXB 12
#define MAXD 768                        /* descricao + extra */
#define F_ONOFF 0x80                    /* bandeira interna: as opcoes sao "Off" e "On" */

static u32 crc32(u32 c, const u8 *p, u32 n)
{
    int k;
    while (n--) { c ^= *p++; for (k = 0; k < 8; k++) c = (c >> 1) ^ (c & 1 ? 0xEDB88320u : 0); }
    return c;
}
/* o que o carregador do DSP confere, mais os limites daqui -> estado da spec (0 = bom) */
static int valida(const u8 *c, u32 n)
{
    static const u8 zero[4];
    const u8 *r = c + 64;
    u32 t, im, re;
    if (n > MAXC) return 2;
    if (n < 64 || w32(c) != 0x00584656u || w16(c + 4) != 5 || w16(c + 6) != 64) return 3;
    t = w32(c + 8);
    if (t > MAXC) return 2;
    if (t != n || t & 3) return 3;
    if (~crc32(crc32(crc32(~0u, c, 12), zero, 4), c + 16, n - 16) != w32(c + 12)) return 4;
    if ((!igual(c + 16, TARGET, 16) && !igual(c + 16, ANTIGO_ALVO, 16)) || w16(c + 32) != ABI) return 5;
    if (c[34] > 8 || CATEGORIA[c[34]] < 0) return 6;
    if (c[35] || c[63] || n < 96 || w32(r) != w32(c + 36) || w32(r + 4) != c[34]) return 8;
    im = w32(r + 12); re = w32(r + 16);
    if (!im || im & 3 || im > n - 96 || re > (n - 96 - im) / 2) return 8;
    if (w32(r + 20) >= im / 2 || w32(r + 24) >= im / 2 || w32(r + 28) >= im / 2) return 8;
    return 0;
}
static u32 fim_reloc(const u8 *c) { return (96 + w32(c + 64 + 12) + 2 * w32(c + 64 + 16) + 3) & ~3u; }

static int confere(const struct desc *d, u32 max)
{
    u32 i, s = 0, ini;
    const u8 *p = (const u8 *)d;
    if (max < sizeof *d || d->magica != KNB1 || d->n < 1 || d->n > MAXB || d->tam > max || d->tam > MAXD) return 0;
    ini = sizeof *d + d->n * sizeof d->b[0];
    if (d->tam < ini || p[d->tam - 1]) return 0;
    for (i = 12; i < d->tam; i++) s = s * 31 + p[i];
    if (s != d->soma) return 0;
    for (i = 0; i < d->n; i++) {
        const struct botao *b = d->b + i;
        if (b->nome[15] || b->unidade[7] || b->tipo > TEMPO) return 0;
        if (b->tipo == LISTA && (b->lista < ini || b->lista >= d->tam)) return 0;
        if (b->tipo == TEMPO && (b->chave >= d->n || d->b[b->chave].tipo != LIGA)) return 0;
    }
    return 1;
}
static const struct extra *extra_de(const struct desc *d)
{
    const struct extra *x = (const struct extra *)((const u8 *)d + ((d->tam + 3) & ~3u));
    if (((d->tam + 3) & ~3u) + sizeof *x + 2 * d->n > MAXD || x->magica != DSC1 || x->n != d->n || x->categoria[11]) return 0;
    return x;
}

/* ------------------------------------------------ catalogo dos slots */
/* Toda gravacao muda o bloco fisico do registro no sistema de arquivos, entao comparar o bloco basta para saber que o slot mudou:
 * estas funcoes sao chamadas milhares de vezes por segundo. Em interrupcao vale o ultimo estado conhecido. */
enum { NAOLIDO, OUTRO, ANTIGO, VFX };   /* ANTIGO: container sem descricao dentro (arquivos .clo anteriores), so em Sound Clone */
static struct item { u16 bloco; u8 estado, cat; u32 id; float custo; char nome[24]; } tab[SLOTS] __attribute__((section(".bss2")));
enum { NM = 10 };
static struct memo { u32 uso; short slot; u16 bloco; u8 tem; u32 d[MAXD / 4]; } memo[NM];
static u32 relogio;
static char texto[24];

static int em_isr(void) { u32 i; __asm volatile("mrs %0, ipsr" : "=r"(i)); return i != 0; }
static int bloco_fisico(int slot) { int a, b; return ONDE(5, slot, &a, &b) ? -1 : ((const u16 *)(MAPA + 0x6c))[a]; }

#define FORA __attribute__((noinline))
static FORA struct item *slot_info(int slot)
{
    struct item *t = tab + slot;
    u32 cab[(INI + 64) / 4], n;
    u8 *r;
    int bl = bloco_fisico(slot), e = OUTRO;
    if (bl < 0) { t->estado = OUTRO; return t; }
    if ((t->estado && t->bloco == bl) || em_isr()) return t;
    if (LE(5, slot, cab, sizeof cab) == (int)sizeof cab && cab[CAB / 4] == 0x49535456u && cab[INI / 4] == 0x00584656u) {
        const u8 *c = (const u8 *)cab + INI;
        n = w32(c + 8);
        if (n <= MAXC && n >= 96) {
            r = PEGA(INI + n);
            if (!r) return t;                                               /* sem memoria agora: tenta na proxima */
            if (LE(5, slot, r, INI + n) == (int)(INI + n) && !valida(r + INI, n)) {
                const u8 *c = r + INI;
                const struct desc *d = (const struct desc *)(c + fim_reloc(c));
                const struct extra *x;
                e = ANTIGO;
                if (fim_reloc(c) < n && confere(d, n - fim_reloc(c)) && fim_reloc(c) + ((d->tam + 3) & ~3u) + sizeof *x + 2 * d->n <= n && (x = extra_de(d))) {
                    e = VFX;
                    t->cat = CATEGORIA[c[34]];
                    t->id = w32(c + 36);
                    t->custo = (float)x->custo * 11.2f;                     /* 1..100 % -> unidade do medidor (305 = 27,2 %) */
                    memcpy(t->nome, c + 40, 24);
                }
            }
            SOLTA(r);
        }
    }
    t->bloco = bl; t->estado = e;
    return t;
}

/* ID de modulo que o preset guarda: tipo da categoria, bit 23 ligado (os de fabrica sao pequenos) e 23 bits do identificador */
static u32 id_mod(int cat, u32 id) { return (FAB_ID0[cat] & 0xFF000000u) | 0x800000u | (id * 2654435761u) >> 9; }
static int nosso(u32 mod) { return (mod & 0x800000u) && mod != 0xFFFFFFFFu; }

/* os efeitos de uma categoria, por identificador; repetido vale o do menor slot. v: slots -> quantidade */
static FORA int lista(int cat, u8 *v)
{
    int n = 0, i, j, k;
    for (i = 0; i < SLOTS; i++) {
        struct item *t = slot_info(i);
        if (t->estado != VFX || t->cat != cat) continue;
        for (j = 0; j < n && id_mod(cat, tab[v[j]].id) != id_mod(cat, t->id); j++);
        if (j < n) continue;
        for (j = 0; j < n && tab[v[j]].id < t->id; j++);
        for (k = n++; k > j; k--) v[k] = v[k - 1];
        v[j] = i;
    }
    return n;
}
static FORA int slot_do_id(int cat, u32 mod)
{
    u8 v[SLOTS]; int i, n;
    if (!nosso(mod) || bloco_de(cat) < 0) return -1;
    n = lista(cat, v);
    for (i = 0; i < n; i++) if (id_mod(cat, tab[v[i]].id) == mod) return v[i];
    return -1;
}
static FORA int slot_do_item(int cat, int i) { u8 v[SLOTS]; int n = lista(cat, v); return i >= 0 && i < n ? v[i] : -1; }

/* descricao dos botoes de um slot, com copia em RAM */
static FORA const struct desc *busca(int slot)
{
    struct memo *m = 0, *velho = memo;
    struct item *t;
    u32 cab[INI / 4 + 16], n, pos, tam;
    u8 *r;
    int i;
    if (slot < 0 || slot >= SLOTS) return 0;
    t = slot_info(slot);
    if (t->estado != VFX && t->estado != ANTIGO) return 0;
    for (i = 0; i < NM; i++) {
        if (memo[i].uso && memo[i].slot == slot) m = memo + i;
        if (memo[i].uso < velho->uso) velho = memo + i;
    }
    if (m && m->bloco == t->bloco) { m->uso = ++relogio; return m->tem ? (const struct desc *)m->d : 0; }
    if (em_isr()) return 0;
    if (!m) m = velho;
    if (LE(5, slot, cab, sizeof cab) != (int)sizeof cab) return 0;
    n = w32((u8 *)cab + INI + 8);
    tam = INI + n + (t->estado == ANTIGO ? MAXD : 0);
    if (tam > REG) tam = REG;
    r = PEGA(tam);
    if (!r) return 0;
    m->uso = 0;
    if (LE(5, slot, r, tam) == (int)tam) {
        pos = INI + (t->estado == VFX ? fim_reloc(r + INI) : (n + 3) & ~3u);
        m->tem = pos + sizeof(struct desc) <= tam && confere((const struct desc *)(r + pos), tam - pos);
        for (i = 0; i < MAXD / 4; i++) m->d[i] = m->tem && pos + 4 * i + 4 <= tam ? w32(r + pos + 4 * i) : 0;
        m->slot = slot; m->bloco = t->bloco; m->uso = ++relogio;
    }
    SOLTA(r);
    return m->uso && m->tem ? (const struct desc *)m->d : 0;
}

/* ------------------------------------------------ botoes: as mesmas respostas para os blocos VFX e para o Sound Clone antigo */
static int ligada(const struct desc *d, int k, const float *p) { return d->b[k].tipo == TEMPO && p && p[d->b[k].chave] == 1.0f; }
static int tempo_de(const struct desc *d, int k)
{
    int i;
    for (i = 0; i < d->n; i++) if (d->b[i].tipo == TEMPO && d->b[i].chave == k) return i;
    return -1;
}
static const char vazio[] = "-", FIGURAS[] = "1/1\0001/2\0001/2D\0001/2T\0001/4\0001/4D\0001/4T\0001/8\0001/8D\0001/8T\0001/16\0";
#define TEM (d && k >= 0 && k < d->n)
static FORA const char *v_nome(const struct desc *d, int k) { return TEM ? d->b[k].nome : vazio; }
static FORA float v_min(const struct desc *d, int k, const float *p) { return !TEM || ligada(d, k, p) ? 0.0f : d->b[k].min; }
static FORA float v_max(const struct desc *d, int k, const float *p) { return !TEM ? 1.0f : ligada(d, k, p) ? 10.0f : d->b[k].max; }
static FORA float v_padrao(const struct desc *d, int k, const float *p) { return !TEM ? 0.0f : ligada(d, k, p) ? 4.0f : d->b[k].padrao; }
static FORA float v_passo(const struct desc *d, int k, const float *p) { return !TEM || ligada(d, k, p) ? 1.0f : d->b[k].passo; }
/* depois de mudar o botao k: ao virar a chave, o tempo passa a ser figura (4 = 1/4) ou volta ao padrao */
static FORA float v_mudou(const struct desc *d, int k, float *p)
{
    int t = TEM ? tempo_de(d, k) : -1;
    if (t >= 0) p[t] = p[k] == 1.0f ? 4.0f : d->b[t].padrao;
    return 0.0f;
}
static FORA int v_chave(const struct desc *d, int k) { int t = TEM ? tempo_de(d, k) : -1; return t < 0 ? 0xFFFF : t; }
static char *poe(char *o, const char *t) { while (o < texto + sizeof texto - 1 && *t) *o++ = *t++; *o = 0; return o; }
static char *inteiro(char *o, u32 v)
{
    char n[11]; int i = 10;
    n[10] = 0;
    do { n[--i] = '0' + v % 10; v /= 10; } while (v);
    return poe(o, n + i);
}
static FORA const char *v_texto(float v, const struct desc *d, int k, const float *p)
{
    const struct botao *b;
    const char *t, *fim;
    char *o = texto;
    int n;
    if (!TEM) return vazio;
    b = d->b + k;
    if (ligada(d, k, p)) { t = FIGURAS; fim = t + sizeof FIGURAS; n = 10; }
    else if (b->tipo == LISTA) { t = (const char *)d + b->lista; fim = (const char *)d + d->tam; n = (int)b->max; }
    else if (b->tipo == LIGA) { t = "Off\0On\0"; fim = t + 8; n = 1; }
    else {
        u32 x;
        if (!(v > -100000.0f && v < 100000.0f)) { poe(o, "Error"); return texto; }
        if (v < 0) { v = -v; o = poe(o, "-"); }
        if (b->passo < 1.0f) { x = (u32)(v * 10 + 0.5f); o = inteiro(o, x / 10); o = poe(o, "."); o = inteiro(o, x % 10); }
        else o = inteiro(o, (u32)(v + 0.5f));
        poe(o, b->unidade);
        return texto;
    }
    if (!(v >= 0.0f && v < n + 0.5f)) { poe(o, "Error"); return texto; }
    for (n = (int)(v + 0.5f); n--;) { while (*t) t++; if (++t >= fim) { poe(o, "Error"); return texto; } }
    poe(o, t);
    return texto;
}

/* ------------------------------------------------ tabelas por categoria */
/* Grupo G = NGRUPOS[c]: os efeitos VFX. Um efeito que falta (preset com um identificador que nao esta instalado) e o item
 * "n" em diante desse grupo, fora da lista da tela: tem nome, nao tem botoes, e o DSP passa o som. O preset conserva o ID. */
#define CAT_G(c) NGRUPOS[c]
static FORA const struct desc *desc_de(int c, int i) { return busca(slot_do_item(c, i)); }
#define DESC(c, i) desc_de(c, i)
static FORA int quantos(int c) { u8 v[SLOTS]; return lista(c, v); }

static FORA float c_custo(int c, int i) { int s = slot_do_item(c, i); return s < 0 ? 0.0f : tab[s].custo; }
static FORA float c_ext(int c, int maior)
{
    u8 v[SLOTS]; int i, n = lista(c, v); float m = n ? tab[v[0]].custo : 0.0f;
    for (i = 1; i < n; i++) if (maior ? tab[v[i]].custo > m : tab[v[i]].custo < m) m = tab[v[i]].custo;
    return m;
}
/* IDs que faltam, para a ida e volta ID -> posicao -> ID do firmware devolver o mesmo: sao os itens n, n + 1... do grupo */
enum { FALTAS = 12 };
static u32 faltas[FALTAS], vez;
static FORA u32 c_id(int c, int i)
{
    u8 v[SLOTS]; int n = lista(c, v);
    if (i >= 0 && i < n) return id_mod(c, tab[v[i]].id);
    return i >= n && i < n + FALTAS && faltas[i - n] ? faltas[i - n] : (FAB_ID0[c] & 0xFF000000u) | 0xFFFFFEu;
}
static FORA int falta(u32 id)
{
    int k;
    for (k = 0; k < FALTAS; k++) if (faltas[k] == id) return k;
    for (k = 0; k < FALTAS && faltas[k]; k++);
    if (k == FALTAS) { k = vez; vez = (vez + 1) % FALTAS; }
    faltas[k] = id;
    return k;
}
static FORA const char *c_nome(int c, int i) { int s = slot_do_item(c, i); return s < 0 ? "VFX not found" : tab[s].nome; }
static FORA int c_pos(int c, u32 id, short *g, short *i)
{
    u8 v[SLOTS]; int n = lista(c, v), k;
    for (k = 0; k < n && id_mod(c, tab[v[k]].id) != id; k++);
    if (k == n) k += falta(id);
    *g = CAT_G(c); *i = k;
    return NTOTAL[c] + k;
}

typedef float (*ff)(int, int, int, const float *);
#define F(t, c, tipo) ((tipo)FAB[t][c])
#define CATEG(c) \
static float t0_##c(int g) { return g == CAT_G(c) ? c_ext(c, 0) : F(0, c, float (*)(int))(g); } \
static float t1_##c(int g) { return g == CAT_G(c) ? c_ext(c, 1) : F(1, c, float (*)(int))(g); } \
static int t4_##c(void) { return CAT_G(c) + (quantos(c) > 0); } \
static const char *t5_##c(int g) { return g == CAT_G(c) ? "VFX" : F(5, c, const char *(*)(int))(g); } \
static int t6_##c(int g) { return g == CAT_G(c) ? quantos(c) : F(6, c, int (*)(int))(g); } \
static int t7_##c(void) { return NTOTAL[c] + quantos(c) + FALTAS; } \
static u32 t8_##c(int pos, short *g, short *i) { if (pos >= NTOTAL[c]) { *g = CAT_G(c); *i = pos - NTOTAL[c]; return c_id(c, *i); } \
    return F(8, c, u32 (*)(int, short *, short *))(pos, g, i); } \
static u32 t10_##c(int g, int i) { return g == CAT_G(c) ? c_id(c, i) : F(10, c, u32 (*)(int, int))(g, i); } \
static int t11_##c(u32 id, short *g, short *i) { return nosso(id) ? c_pos(c, id, g, i) : F(11, c, int (*)(u32, short *, short *))(id, g, i); } \
static int t12_##c(int g, int i) { return g == CAT_G(c) ? NTOTAL[c] + i : F(12, c, int (*)(int, int))(g, i); } \
static int t13_##c(u32 id) { return nosso(id) ? 0 : F(13, c, int (*)(u32))(id); } \
static const char *t14_##c(int g, int i) { return g == CAT_G(c) ? c_nome(c, i) : F(14, c, const char *(*)(int, int))(g, i); } \
static int t15_##c(int g, int i) { return g == CAT_G(c) ? 0 : F(15, c, int (*)(int, int))(g, i); } \
static float t16_##c(int g, int i) { return g == CAT_G(c) ? c_custo(c, i) : F(16, c, float (*)(int, int))(g, i); } \
static int t17_##c(int g, int i) { const struct desc *d; if (g != CAT_G(c)) return F(17, c, int (*)(int, int))(g, i); d = DESC(c, i); return d ? d->n : 0; } \
static const char *t18_##c(int g, int i, int k) { return g == CAT_G(c) ? v_nome(DESC(c, i), k) : F(18, c, const char *(*)(int, int, int))(g, i, k); } \
static int t19_##c(int g, int i, int k) { return g == CAT_G(c) ? k : F(19, c, int (*)(int, int, int))(g, i, k); } \
static int t20_##c(int g, int i, int k) { return g == CAT_G(c) ? k : F(20, c, int (*)(int, int, int))(g, i, k); } \
static int t21_##c(int g, int i, int k) { const struct desc *d; if (g != CAT_G(c)) return F(21, c, int (*)(int, int, int))(g, i, k); d = DESC(c, i); return TEM ? 0 : -1; } \
static float t22_##c(int g, int i, int k, const float *p) { return g == CAT_G(c) ? v_min(DESC(c, i), k, p) : F(22, c, ff)(g, i, k, p); } \
static float t23_##c(int g, int i, int k, const float *p) { return g == CAT_G(c) ? v_max(DESC(c, i), k, p) : F(23, c, ff)(g, i, k, p); } \
static float t24_##c(int g, int i, int k, const float *p) { return g == CAT_G(c) ? v_padrao(DESC(c, i), k, p) : F(24, c, ff)(g, i, k, p); } \
static float t25_##c(int g, int i, int k, const float *p) { return g == CAT_G(c) ? v_passo(DESC(c, i), k, p) : F(25, c, ff)(g, i, k, p); } \
static float t26_##c(int g, int i, int k, float *p) { return g == CAT_G(c) ? v_mudou(DESC(c, i), k, p) : F(26, c, float (*)(int, int, int, float *))(g, i, k, p); } \
static int t27_##c(int k16, int gi) { if (gi >> 16 == CAT_G(c)) return v_chave(DESC(c, (short)gi), k16 >> 16); \
    return FAB[27][c] ? F(27, c, int (*)(int, int))(k16, gi) : 0xFFFF; } \
static const char *t28_##c(float v, int g, int i, int k, const float *p, int e) { return g == CAT_G(c) ? v_texto(v, DESC(c, i), k, p) \
    : F(28, c, const char *(*)(float, int, int, int, const float *, int))(v, g, i, k, p, e); } \
__attribute__((used, section(".manter.t"))) const void *const NOVA_##c[29] = { t0_##c, t1_##c, 0, 0, t4_##c, t5_##c, t6_##c, t7_##c, t8_##c, 0, t10_##c, t11_##c, t12_##c, t13_##c, \
    t14_##c, t15_##c, t16_##c, t17_##c, t18_##c, t19_##c, t20_##c, t21_##c, t22_##c, t23_##c, t24_##c, t25_##c, t26_##c, t27_##c, t28_##c };
CATEG(0) CATEG(1) CATEG(2) CATEG(3) CATEG(8) CATEG(9) CATEG(10) CATEG(11)

/* Sound Clone (categoria 16). Presets ja salvos com um efeito pelo caminho antigo continuam com os botoes dele; na lista, o slot
 * aparece como ocupado, nao como uma captura com o nome do efeito. */
#define S16(i) const struct desc *d = busca(i)
static const char *t14_16(int g, int i) { return i >= 0 && i < SLOTS && slot_info(i)->estado == VFX ? "(VFX)" : F(14, 16, const char *(*)(int, int))(g, i); }
static int t17_16(int g, int i) { S16(i); return d ? d->n : F(17, 16, int (*)(int, int))(g, i); }
static const char *t18_16(int g, int i, int k) { S16(i); return TEM ? d->b[k].nome : F(18, 16, const char *(*)(int, int, int))(g, i, k); }
static int t19_16(int g, int i, int k) { S16(i); return TEM ? k : F(19, 16, int (*)(int, int, int))(g, i, k); }
static int t20_16(int g, int i, int k) { S16(i); return TEM ? k : F(20, 16, int (*)(int, int, int))(g, i, k); }
static int t21_16(int g, int i, int k) { S16(i); return d ? (TEM ? 0 : -1) : F(21, 16, int (*)(int, int, int))(g, i, k); }
static float t22_16(int g, int i, int k, const float *p) { S16(i); return TEM ? v_min(d, k, p) : F(22, 16, ff)(g, i, k, p); }
static float t23_16(int g, int i, int k, const float *p) { S16(i); return TEM ? v_max(d, k, p) : F(23, 16, ff)(g, i, k, p); }
static float t24_16(int g, int i, int k, const float *p) { S16(i); return TEM ? v_padrao(d, k, p) : F(24, 16, ff)(g, i, k, p); }
static float t25_16(int g, int i, int k, const float *p) { S16(i); return TEM ? v_passo(d, k, p) : F(25, 16, ff)(g, i, k, p); }
static float t26_16(int g, int i, int k, float *p) { S16(i); return TEM ? v_mudou(d, k, p) : F(26, 16, float (*)(int, int, int, float *))(g, i, k, p); }
static int t27_16(int k16, int gi) { return v_chave(busca((short)gi), k16 >> 16); }
static const char *t28_16(float v, int g, int i, int k, const float *p, int e)
{ S16(i); return TEM ? v_texto(v, d, k, p) : F(28, 16, const char *(*)(float, int, int, int, const float *, int))(v, g, i, k, p, e); }
__attribute__((used, section(".manter.t"))) const void *const NOVA_16[29] = { [14] = t14_16, [17] = t17_16, t18_16, t19_16, t20_16, t21_16, t22_16, t23_16, t24_16, t25_16, t26_16, t27_16, t28_16 };

__attribute__((used, section(".manter"))) int vfx_tem_chave(int cat) { return cat == 16 || bloco_de(cat) >= 0; }      /* quem consulta a tabela 27 */

/* ------------------------------------------------ preset -> DSP (chamadas trocadas no ITCM) */
#define ID_POS ((int (*)(int, u32))0x80E205AD)
/* indice na mensagem do preset: 0x1000 + slot diz a fabrica do DSP que o modulo e um efeito VFX */
__attribute__((used, section(".manter"))) int vfx_indice(int cat, u32 id)
{
    int s;
    if (!nosso(id) || bloco_de(cat) < 0) return ID_POS(cat, id);
    s = slot_do_id(cat, id);
    return 0x1000 + (s < 0 ? SLOTS : s);
}
__attribute__((used, section(".manter"))) u32 vfx_tipo(u32 id) { return nosso(id) ? 0x0F000000u : id & 0xFF000000u; }     /* 0x0F: mandar o arquivo de um slot */
__attribute__((used, section(".manter"))) int vfx_slot(int cat, u32 id)
{
    int s;
    if (!nosso(id) || bloco_de(cat) < 0) return ID_POS(cat, id);
    s = slot_do_id(cat, id);
    return s < 0 ? SLOTS : s;
}
__attribute__((used, section(".manter"))) int vfx_slot_da_posicao(int pos)
{
    const u8 *e = (const u8 *)0x20006570u;
    int cat = (signed char)e[0xB8D + pos];
    return cat < 0 || cat >= 18 ? -1 : vfx_slot(cat, w32(e + 0xB9C + 4 * pos));
}
/* no lugar de 0x34824: reenvia ao DSP se o slot esta no preset atual. A de fabrica consulta uma lista de dois lugares (0x20010988 + 0x280),
 * seguida do numero da cena: com muitos efeitos o envio escreveria por cima dele, entao o patch tira essa escrita e aqui se olha a cadeia. */
__attribute__((used, section(".manter"))) void vfx_em_uso(int slot)
{
    const u8 *e = (const u8 *)0x20006570u;
    int i;
    for (i = 0; i < 12; i++) if (vfx_tipo(w32(e + 0xB9C + 4 * i)) == 0x0F000000u && e[0xB8D + i] < 18 && vfx_slot_da_posicao(i) == slot) { ENVIA(); return; }
}
/* registro do slot para mandar ao DSP. Efeito que falta: um container vazio, que o carregador recusa deixando o som passar */
__attribute__((used, section(".manter"))) int vfx_le_slot(int slot, u8 *r)
{
    if (slot < SLOTS) return ((int (*)(int, u8 *))0x27A51)(slot, r);
    memset(r, 0, REG);
    memcpy(r + INI, "VFX", 4);
    return 1;
}

/* ------------------------------------------------ transporte (spec/08-transport.md) */
enum { PEDACO = 119, MSG = INI + 8 - 16 };            /* a mensagem entra em rx de modo que o container caia no lugar dele no registro */
static u32 rx32[(8 + REG + 3) / 4];
static u32 tx32[400] __attribute__((section(".bss2")));
#define rx ((u8 *)rx32)
#define tx ((u8 *)tx32)
static struct { u32 total, tem; u8 seq, crc, canal; } ent;
static struct { u32 total, vai; u8 seq, idx, confirma, seq_confirma, canal; } sai;     /* a resposta volta pelo canal do pedido */

static u8 crc8(u8 c, const u8 *p, u32 n) { int k; while (n--) { c ^= *p++; for (k = 0; k < 8; k++) c = c & 0x80 ? c << 1 ^ 0x31 : c << 1; } return c; }
static int quadro(u8 *f, u32 total, u32 off, u8 seq, u8 idx, const u8 *d, int n)
{
    int i;
    f[0] = 0xF0; f[1] = 0x7F;
    for (i = 0; i < 3; i++) { f[3 + i] = total >> 7 * i & 0x7F; f[6 + i] = off >> 7 * i & 0x7F; }
    f[9] = seq & 0x7F; f[10] = idx & 0x7F;
    for (i = 0; i < n; i++) { f[11 + 2 * i] = d[i] >> 4; f[12 + 2 * i] = d[i] & 15; }
    f[11 + 2 * n] = 0xF7;
    f[2] = crc8(0, f + 3, 8 + 2 * n) & 0x7F;
    return 12 + 2 * n;
}
/* manda o que der; o que a fila do canal nao aceitar fica para a proxima volta do laco */
static void bombeia(int canal)
{
    u8 f[256];
    u32 n;
    if (canal != sai.canal) return;
    if (sai.confirma) { if (MANDA(canal, f, quadro(f, 0, 0, sai.seq_confirma, 0, f, 0)) <= 0) return; sai.confirma = 0; }
    while (sai.vai < sai.total) {
        n = sai.total - sai.vai; if (n > PEDACO) n = PEDACO;
        if (MANDA(canal, f, quadro(f, sai.total, sai.vai, sai.seq, sai.idx, tx + sai.vai, n)) <= 0) return;
        sai.vai += n; sai.idx++;
    }
}
static u8 *o; static int cheio;                          /* escrita da resposta */
static void b8(u32 v) { if (o < tx + sizeof tx32) *o++ = v; else cheio = 1; }
static void b16(u32 v) { b8(v & 255); b8(v >> 8 & 255); }
static void b32(u32 v) { b16(v & 0xFFFF); b16(v >> 16); }
static void bf(float f) { u32 v; memcpy(&v, &f, 4); b32(v); }
static void btxt(const char *t, int max) { while (*t && max--) { b8(*t >= ' ' && *t <= '~' ? *t : '?'); t++; } b8(0); }
static void bfixo(const char *t, int n) { while (n--) { b8(*t >= ' ' && *t <= '~' ? *t : 0); if (*t) t++; } }
static void responde(u32 cmd)
{
    u32 n = o - tx - 12;
    tx[0] = 1; tx[2] = n + 8; tx[3] = (n + 8) >> 8;
    tx[4] = 3; tx[5] = cmd >> 12;
    tx[6] = tx[8] = cmd; tx[7] = tx[9] = cmd >> 8;
    tx[10] = n; tx[11] = n >> 8;
    tx[1] = crc8(0, tx + 4, n + 8);
    sai.total = cheio ? 0 : n + 12; sai.vai = 0; sai.idx = 0;
    sai.seq = sai.seq % 0x7F + 1;
}

static u16 crc_clo(const u8 *p, u32 n)
{
    u32 c = 0xFFFF; int k;
    while (n--) { c ^= *p++; for (k = 0; k < 8; k++) c = c & 1 ? c >> 1 ^ 0xA001 : c >> 1; }
    return (c & 0xFF) << 8 | c >> 8;
}
/* container ja conferido em rx -> registro do slot, pelas rotinas do firmware; depois le de volta */
static int guarda(int slot, u32 n)
{
    u8 *r = rx + 8, *c = r + CAB, b[64];
    u32 i, v, k;
    memset(r, 0, INI);
    memset(r + INI + n, 0, REG - INI - n);
    for (i = 0; i < 16 && r[INI + 40 + i]; i++) r[i] = r[INI + 40 + i];
    v = 0x2200; memcpy(c + 20, &v, 4);
    v = crc_clo(c + 12, REG - CAB - 12); memcpy(c + 8, &v, 4);
    v = 0x49535456; memcpy(c, &v, 4);
    v = REG - CAB; memcpy(c + 4, &v, 4);
    tab[slot].estado = NAOLIDO;
    if (GRAVA(slot, r) != REG) return 7;
    for (i = 0; i < NM; i++) if (memo[i].slot == slot) memo[i].uso = 0;
    /* a leitura so comeca do inicio do registro: confere tudo com uma copia, ou so o comeco se faltar memoria */
    { u8 *q = PEGA(REG); k = q ? REG : sizeof b; if (LE(5, slot, q ? q : b, k) != (int)k || !igual(q ? q : b, r, k)) k = 0; if (q) SOLTA(q); }
    return k ? 0 : 7;
}
static void grava_cmd(const u8 *m, u32 n, u32 total)
{
    u32 slot = w16(m + 12); int e;
    if (n < 4) return;
    if (slot < 1 || slot > SLOTS) e = 1;
    else if (n - 4 > MAXC || total > 16 + MAXC) e = 2;
    else {
        const u8 *c = m + 16;
        e = valida(c, n - 4);
        if (!e) {                                          /* sem a descricao dos botoes o efeito nao teria como aparecer no bloco */
            u32 f = fim_reloc(c); const struct desc *d = (const struct desc *)(c + f);
            if (f >= n - 4 || !confere(d, n - 4 - f) || f + ((d->tam + 3) & ~3u) + sizeof(struct extra) + 2 * d->n > n - 4 || !extra_de(d)) e = 8;
        }
        if (!e) e = guarda(slot - 1, n - 4);
        if (!e) { AVISA(6, 4, 0, 0x07000000u); vfx_em_uso(slot - 1); }
    }
    b16(e); b16(slot);
    responde(0x1000);
}
static void info_cmd(void)
{
    int i;
    b16(1); b16(ABI); bfixo(TARGET, 16); b16(SLOTS); b16(0);
    for (i = 0; i < SLOTS; i++) {
        u32 cab[CAB / 4]; struct item *t = slot_info(i);
        int vazia = LE(5, i, cab, CAB) != CAB || cab[5] != 1;
        b16(i + 1); b16(vazia); b32(MAXC);
        if (!vazia && t->estado == VFX) { b32(t->id); b8(bloco_de(t->cat)); b8(0); b8(0); b8(0); bfixo(t->nome, 23); b8(0); continue; }
        b32(0); b32(0);
        cab[5] = 0;
        bfixo(vazia ? "" : (const char *)cab, 23); b8(0);
    }
    responde(0x1003);
}
/* efeitos de fabrica: o que as tabelas dizem. Nao ha unidade nem nomes de opcoes; nomes de botao cortados em 11 letras */
static void de_fabrica(int c, int pos)
{
    static float p[25];
    short g = 0, i = 0; int n, k; u32 v;
    F(8, c, int (*)(int, short *, short *))(pos, &g, &i);
    n = F(17, c, int (*)(int, int))(g, i); if (n > 15) n = 15;
    for (k = 0; k < 25; k++) p[k] = 0.0f;
    v = (u32)(F(16, c, float (*)(int, int))(g, i) / 11.2f + 0.5f);
    b32(F(10, c, u32 (*)(int, int))(g, i)); b8(bloco_de(c)); b8(v < 1 ? 1 : v > 100 ? 100 : v); b8(n); b8(0);
    btxt(F(14, c, const char *(*)(int, int))(g, i), 23); b8(0);
    for (k = 0; k < n; k++) {
        btxt(F(18, c, const char *(*)(int, int, int))(g, i, k), 11);
        bf(F(22, c, ff)(g, i, k, p)); bf(F(23, c, ff)(g, i, k, p)); bf(F(25, c, ff)(g, i, k, p)); bf(F(24, c, ff)(g, i, k, p));
        b8(k); b8(0); b8(0); b8(0xFF); b8(0); b8(0);
    }
}
static void consulta_cmd(const u8 *m, u32 n)
{
    u8 v[SLOTS]; u32 bl = m[12], idx = w16(m + 14); int c, q, k, j, s;
    const struct desc *d; const struct extra *x;
    if (n < 4 || bl > 8) return;
    c = CATEGORIA[bl]; q = c < 0 ? 0 : lista(c, v);
    k = c < 0 ? 0 : NTOTAL[c];
    s = (int)idx >= k && (int)idx < k + q ? v[idx - k] : -1;
    d = s >= 0 ? busca(s) : 0; x = d ? extra_de(d) : 0;
    b8(bl); b8(s >= 0); b16(idx); b16(k + q); b16(0);
    if (c >= 0 && (int)idx < k) de_fabrica(c, idx);
    else if (x) {
        b32(tab[s].id); b8(bl); b8(x->custo); b8(d->n); b8(x->cauda);
        btxt(tab[s].nome, 23); btxt(x->categoria, 11);
        for (j = 0; j < d->n; j++) {
            const struct botao *b = d->b + j; const char *t; int ops = 0, a;
            btxt(b->nome, 11); bf(b->min); bf(b->max); bf(b->passo); bf(b->padrao);
            b8(j); b8(x->u[j][0]); b8(x->u[j][1] & 0x0F); b8(x->u[j][1] & 1 ? b->chave : 0xFF);
            for (t = b->unidade; *t == ' '; t++);
            btxt(x->u[j][0] ? "" : t, 7);
            t = "Off\0On";
            if (b->tipo == LISTA) { ops = (int)(b->max - b->min) + 1; t = (const char *)d + b->lista; }
            else if (x->u[j][1] & F_ONOFF) ops = 2;
            b8(ops);
            for (a = 0; a < ops; a++) { btxt(t, 40); while (*t) t++; t++; }
        }
    }
    responde(0x1001);
}
static void mensagem(u32 total)
{
    const u8 *m = rx + MSG;
    u32 cmd, n;
    if (total < 12 || m[0] != 1 || w16(m + 2) + 4 != total || ent.crc != m[1]) return;
    cmd = w16(m + 6); n = w16(m + 10);
    if (cmd != w16(m + 8) || n > total - 12) return;
    o = tx + 12; cheio = 0;
    if (cmd == 0x1000 && m[4] == 0) grava_cmd(m, n, total);
    else if (cmd == 0x1001 && m[4] == 3) consulta_cmd(m, n);
    else if (cmd == 0x1003 && m[4] == 3) info_cmd();
}
static void recebe(const u8 *f, int n, int canal)
{
    u32 total = f[3] | f[4] << 7 | f[5] << 14, off = f[6] | f[7] << 7 | f[8] << 14;
    int i, d = (n - 12) / 2;
    if (!total && canal != ent.canal) return;              /* confirmacao de um canal nao interrompe a transferencia do outro */
    if (!total || off == 0) ent.tem = 0, ent.total = total, ent.seq = f[9], ent.crc = 0, ent.canal = canal;
    if (!total || canal != ent.canal || total != ent.total || f[9] != ent.seq || off != ent.tem || off + d > total) return;
    for (i = 0; i < d; i++) {
        u8 b = f[11 + 2 * i] << 4 | (f[12 + 2 * i] & 15); u32 p = MSG + ent.tem;
        if (ent.tem >= 4) ent.crc = crc8(ent.crc, &b, 1);
        if (p < 8 + REG) rx[p] = b;                        /* o que passar do maior container so entra na soma: a resposta e "grande demais" */
        ent.tem++;
    }
    if (ent.tem < total) return;
    ent.total = ent.tem = 0;
    sai.confirma = 1; sai.seq_confirma = f[9]; sai.total = 0; sai.canal = canal;
    mensagem(total);
}
/* no lugar das funcoes (uma por canal) que entregam ao receptor da Hotone um SysEx por vez: os quadros F0 7F bem formados ficam aqui */
static int le_sysex(u8 *b, int max, int canal)
{
    int n, volta;
    bombeia(canal);
    for (volta = 0; volta < 100; volta++) {
        n = LE_SYSEX(canal, b, max);
        if (n < 12 || n & 1 || b[0] != 0xF0 || b[1] != 0x7F || b[n - 1] != 0xF7 || (crc8(0, b + 3, n - 4) & 0x7F) != b[2]) return n;
        recebe(b, n, canal);
        bombeia(canal);
    }
    return 0;
}
__attribute__((used, section(".manter"))) int vfx_usb_le(u8 *b, int max) { return le_sysex(b, max, USB); }
__attribute__((used, section(".manter"))) int vfx_bt_le(u8 *b, int max) { return le_sysex(b, max, BT); }
