/* Botoes proprios de cada efeito VFX num slot do Sound Clone (MCU, V1.7.0). Ligado por patch_slot_botoes.py.
 * A fabrica consulta nome, faixa e texto dos botoes por tabelas com uma funcao por categoria; estas ficam no lugar das da
 * categoria 16. Slot sem VFX, ou com VFX sem a descricao dos botoes: responde a funcao de fabrica, como antes.
 * Descricao (plataforma/botoes.py): logo depois do container VFX, dentro do .clo. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32;
#define MAGICA 0x31424E4Bu                       /* "KNB1" */
#define MAXB 12
#define MAXD 700
#define NC 4                                     /* so 2 Sound Clones cabem num patch; sobra para as listas */
#define CABE (24 + 0x88 + 16)                    /* registro: nome 20, valido 4, .clo: cabecalho 0x88 e inicio do VFX */

struct botao { char nome[16]; float min, max, padrao, passo; char unidade[8]; u8 tipo, chave; u16 lista; };   /* 44 bytes */
struct desc { u32 magica; u16 tam; u8 n, zero; u32 soma; struct botao b[]; };      /* lista: textos seguidos, a partir de desc */
enum { NUMERO, LISTA, LIGA, TEMPO };
struct memo { u32 marca[4], uso, slot; u32 d[MAXD / 4]; };

#define LE     ((int (*)(int, int, void *, int))0x105A1)     /* arquivo tipo 5 = Sound Clone; devolve os bytes lidos */
#define PEGA   ((void *(*)(u32))0x735)
#define SOLTA  ((void (*)(void *))0x793)
static struct memo memo[NC];
static u32 relogio;
static char texto[24];

static int confere(const struct desc *d, u32 max)
{
    u32 i, s = 0, ini;
    const u8 *p = (const u8 *)d;
    if (d->magica != MAGICA || d->n < 1 || d->n > MAXB || d->tam > max || d->tam > MAXD) return 0;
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

/* Bloco fisico do registro: mapa em RAM do sistema de arquivos. Toda gravacao muda o registro de bloco (0x10914), entao
 * comparar o bloco basta para saber se o slot mudou. O pedal faz milhares de consultas por segundo: nada de ler a flash nelas. */
#define ONDE   ((int (*)(int, u32, int *, int *))0x10329)
#define MAPA   (*(const u32 *)0x10388)
static struct { u16 bloco; u8 estado; } visto[30];                          /* estado: 0 nao lido, 1 sem descricao, 2 com */

/* completo: confere tambem a marca na flash (ao desenhar os nomes), para o caso de o bloco ser reusado sem consulta no meio */
static const struct desc *busca(int slot, int completo)
{
    u32 cab[CABE / 4], i, isr, tam, pos;
    struct memo *m = 0, *velho = memo;
    int a, b, bloco, tem;
    u8 *r;
    if (slot < 0 || slot >= 30 || ONDE(5, slot, &a, &b)) return 0;
    bloco = ((const u16 *)(MAPA + 0x6c))[a];
    for (i = 0; i < NC; i++) {
        if (memo[i].uso && memo[i].slot == slot) m = memo + i;
        if (memo[i].uso < velho->uso) velho = memo + i;
    }
    __asm volatile("mrs %0, ipsr" : "=r"(isr));
    if (visto[slot].estado && visto[slot].bloco == bloco && (isr || !completo)) {
        if (visto[slot].estado == 1) return 0;
        if (m) { m->uso = ++relogio; return (const struct desc *)m->d; }
    }
    if (isr) return 0;                                                      /* em interrupcao nao le a flash */
    tem = LE(5, slot, cab, CABE) == CABE && cab[6] == 0x49535456u && cab[40] == 0x00584656u;
    /* marca: CRC do .clo, versao, tamanho e CRC32 do VFX */
    if (!tem || !m || m->marca[0] != cab[8] || m->marca[1] != cab[41] || m->marca[2] != cab[42] || m->marca[3] != cab[43]) {
        if (m) m->uso = 0; else m = velho;
        tam = cab[42];
        if (tem && tam >= 64 && tam <= 8704) {
            m->uso = 0;                                                     /* o mais antigo da lugar */
            pos = 24 + 0x88 + ((tam + 3) & ~3u);
            tam = pos + MAXD > 8864 ? 8864 : pos + MAXD;
            r = PEGA(tam);
            if (!r) return 0;                                               /* sem memoria agora: tenta na proxima */
            tem = LE(5, slot, r, tam) == (int)tam && pos + sizeof(struct desc) <= tam && confere((const struct desc *)(r + pos), tam - pos);
            if (tem) for (i = 0; i < MAXD / 4; i++) m->d[i] = pos + 4 * i + 4 <= tam ? ((u32 *)(r + pos))[i] : 0;
            SOLTA(r);
            m->slot = slot;
            m->marca[0] = cab[8]; m->marca[1] = cab[41]; m->marca[2] = cab[42]; m->marca[3] = cab[43];
        } else tem = 0;
    }
    visto[slot].bloco = bloco;
    visto[slot].estado = 1 + tem;
    if (!tem) return 0;
    m->uso = ++relogio;
    return (const struct desc *)m->d;
}

static int ligada(const struct desc *d, int k, const float *p)       /* TEMPO com a chave Sync ligada: o valor e a figura */
{
    return d->b[k].tipo == TEMPO && p && p[d->b[k].chave] == 1.0f;
}
static int tempo_de(const struct desc *d, int k)                      /* a chave k comanda qual botao de tempo? */
{
    int i;
    for (i = 0; i < d->n; i++) if (d->b[i].tipo == TEMPO && d->b[i].chave == k) return i;
    return -1;
}

#define ACHA const struct desc *d = busca(item, 0)
#define MEU  (d && k >= 0 && k < d->n)
int b16_total(int g, int item) { ACHA; return d ? d->n : ((int (*)(int, int))F_TOTAL)(g, item); }
const char *b16_nome(int g, int item, int k) { const struct desc *d = busca(item, 1); return MEU ? d->b[k].nome : ((const char *(*)(int, int, int))F_NOME)(g, item, k); }
int b16_ordem(int g, int item, int k) { ACHA; return MEU ? k : ((int (*)(int, int, int))F_ORDEM)(g, item, k); }
int b16_volta(int g, int item, int k) { ACHA; return MEU ? k : ((int (*)(int, int, int))F_VOLTA)(g, item, k); }
int b16_existe(int g, int item, int k) { ACHA; return d ? (MEU ? 0 : -1) : ((int (*)(int, int, int))F_EXISTE)(g, item, k); }

typedef float (*ff)(int, int, int, const float *);
float b16_min(int g, int item, int k, const float *p) { ACHA; return !MEU ? ((ff)F_MIN)(g, item, k, p) : ligada(d, k, p) ? 0.0f : d->b[k].min; }
float b16_max(int g, int item, int k, const float *p) { ACHA; return !MEU ? ((ff)F_MAX)(g, item, k, p) : ligada(d, k, p) ? 10.0f : d->b[k].max; }
float b16_padrao(int g, int item, int k, const float *p) { ACHA; return !MEU ? ((ff)F_PADRAO)(g, item, k, p) : ligada(d, k, p) ? 4.0f : d->b[k].padrao; }
float b16_passo(int g, int item, int k, const float *p) { ACHA; return !MEU ? ((ff)F_PASSO)(g, item, k, p) : ligada(d, k, p) ? 1.0f : d->b[k].passo; }

/* chamada depois de mudar o botao k: ao virar a chave, o tempo passa a ser figura (4 = 1/4) ou volta ao padrao em ms */
float b16_mudou(int g, int item, int k, float *p)
{
    int t;
    ACHA;
    if (!MEU) return ((float (*)(int, int, int, float *))F_MUDOU)(g, item, k, p);
    t = tempo_de(d, k);
    if (t >= 0) p[t] = p[k] == 1.0f ? 4.0f : d->b[t].padrao;
    return 0.0f;
}
/* k nos 16 bits altos de r0; grupo e item em r1. Botao comandado pela chave k, ou 0xFFFF. A fabrica nao tem esta para a 16 */
int b16_chave(int k16, int gi)
{
    const struct desc *d = busca((short)gi, 0);
    int k = k16 >> 16, t = d && k >= 0 && k < d->n ? tempo_de(d, k) : -1;
    return t < 0 ? 0xFFFF : t;
}
int b16_categoria(int cat) { return cat == 1 || cat == 9 || cat == 10 || cat == 16; }

static char *poe(char *o, const char *t) { while (o < texto + sizeof texto - 1 && *t) *o++ = *t++; *o = 0; return o; }
static char *inteiro(char *o, u32 v)
{
    char n[11]; int i = 10;
    n[10] = 0;
    do { n[--i] = '0' + v % 10; v /= 10; } while (v);
    return poe(o, n + i);
}
const char *b16_texto(float v, int g, int item, int k, const float *p, int e)
{
    const struct botao *b;
    const char *t;
    char *o = texto;
    int n;
    ACHA;
    if (!MEU) return ((const char *(*)(float, int, int, int, const float *, int))F_TEXTO)(v, g, item, k, p, e);
    b = d->b + k;
    if (ligada(d, k, p)) {
        t = "1/1\0001/2\0001/2D\0001/2T\0001/4\0001/4D\0001/4T\0001/8\0001/8D\0001/8T\0001/16\0";
        n = 10;
    } else if (b->tipo == LISTA) { t = (const char *)d + b->lista; n = (int)b->max; }
    else if (b->tipo == LIGA) { t = "Off\0On\0"; n = 1; }
    else {
        u32 x;
        if (!(v > -100000.0f && v < 100000.0f)) return poe(o, "Error"), texto;
        if (v < 0) { v = -v; o = poe(o, "-"); }
        if (b->passo < 1.0f) { x = (u32)(v * 10 + 0.5f); o = inteiro(o, x / 10); o = poe(o, "."); o = inteiro(o, x % 10); }
        else o = inteiro(o, (u32)(v + 0.5f));
        poe(o, b->unidade);
        return texto;
    }
    if (!(v >= 0.0f && v < n + 0.5f)) return poe(o, "Error"), texto;       /* fora da faixa, como a fabrica */
    for (n = (int)(v + 0.5f); n--;) { while (*t) t++; t++; if (b->tipo == LISTA && !ligada(d, k, p) && t >= (const char *)d + d->tam) return poe(o, "Error"), texto; }
    poe(o, t);
    return texto;
}
