/* Item "Favorites" abaixo do None na tela MODULE/FX SELECT (tela 13) do Ampero II Stage V1.7.0.
   Compilado e gravado por patch_fav_aba.py. Mapa da tela: docs/ui/TELA-SELETOR.md.
   Estado: bytes +0x35F (modo) e +0x36E (linha marcada) da estrutura da tela, zerados pela propria tela ao abrir.
   Lista da esquerda: linha 0 None, 1 Favorites, n >= 2 categoria n-2 (de fabrica: categoria n-1). */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
#define FN(end, ret, ...) ((ret (*)(__VA_ARGS__))((end) | 1))
/* devolvem float em s0 */
typedef __attribute__((pcs("aapcs-vfp"))) float (*FCat)(int);
typedef __attribute__((pcs("aapcs-vfp"))) float (*FEfeito)(int, int, int);

/* emWin / listas */
#define Item          FN(0x37DE8, int, int, int)
#define Redesenha     FN(0x38508, void, int)
#define Texto         FN(0x1F2DC, const char *, int)
#define Linhas        FN(0x290E6, int, int)
#define Apaga         FN(0x28E88, void, int, u32)
#define Acrescenta    FN(0x28CB0, int, int, const char *, int)
#define Dado          FN(0x29574, void, int, u32, u32)          /* bits 0..15 = 1: cinza; 16..31: icone */
#define Rola          FN(0x29640, void, int, int)
/* lista da esquerda */
#define EsqCursor     FN(0x80E39300, u16, int)
#define EsqMarcada    FN(0x80E39318, u16, int)
#define EsqVisivel    FN(0x80E39330, int, int, int)
#define EsqCor        FN(0x80E3938C, void, int, int, u32)
#define EsqPoeCursor  FN(0x80E3941C, void, int, int)
#define EsqPoeMarcada FN(0x80E39486, void, int, int)
/* listas do meio e da direita */
#define Cursor        FN(0x80E3E2E4, u16, int)
#define Visivel       FN(0x80E3E314, int, int, int)
#define PoeCursor     FN(0x80E3E3D6, void, int, int)
#define PoeMarcada    FN(0x80E3E3FA, void, int, int)
#define Moldura       FN(0x80E3E442, void, int, int)
/* funcoes originais da tela 13 trocadas aqui */
#define EnchMeio      FN(0x80E0567C, u32, u8 *)
#define EnchDir       FN(0x80E057D0, u32, u8 *)
#define EscEsq        FN(0x80E05B6C, void, u8 *)
#define EscMeio       FN(0x80E055A4, void, u8 *)
#define EscDir        FN(0x80E05500, void, u8 *)
/* efeitos */
#define NomeCategoria FN(0x80E2D774, const char *, int)
#define NomeEfeito    FN(0x80E245FC, const char *, int, int, int)
#define PosDoId       FN(0x80E205AC, int, int, u32)
#define Separa        FN(0x80E21B10, void, int, int, short *, short *)
#define Icone         FN(0x80E221D4, int, int, int)
#define CustoCat      ((FCat)(0x80E2C9D0 | 1))
#define CustoEfeito   ((FEfeito)(0x80E269E4 | 1))
/* presets e sistema de arquivos */
#define Copiar        FN(0xAA9C, int, int)
#define Colar         FN(0x262BC, int, int)
#define LeAviso       FN(0x19B1C, int, void)                    /* "ha modulo copiado" */
#define PoeAviso      FN(0x2E990, void, int)
#define Ler           FN(0x105A0, int, int, int, void *, int)
#define Gravar        FN(0x10914, int, int, int, const void *, int)

/* troca de telas e teclado de nomes do pedal (tela 16, a do SAVE) */
#define TrocaTela     FN(0x3AC48, void, int, const u8 *)
#define TELAS         ((u8 *)0x200047F0)                        /* [1] tela atual, [2] tela anterior */
#define Atualiza      FN(0x80E062E8, void, u8 *)
#define TecMonta      FN(0x80E1AFA0, void, u8 *, int)
#define TecSalva      FN(0x80E1A4C0, void, u8 *)
#define Esconde       FN(0x383C4, void, int)
#define Rotulo        FN(0x31962, void, int, const char *)
#define CampoLe       FN(0x206FE, void, int, char *, int)
#define CampoMax      FN(0x20850, void, int, int)
#define CampoPoe      FN(0x2091A, void, int, const char *)
#define CampoTam      FN(0x20760, int, int)
#define CampoCursor   FN(0x207DC, void, int, int)
#define TECMODO(t)    ((t)[0x2BE])                              /* 0..3 do firmware; 4 = nome de favorito */

#define CLIP ((u8 *)0x20010C20)
#define TAM 539
#define TIPO 7                 /* 8o tipo de registro: 0 = ultima copia (FAV-COPY), 1.. = favoritos */
#define MAXFAV 30
#define NOME 16                /* letras do nome. Registro (TIPO, MAXFAV + n): cabecalho do favorito n (8) + nome */
#define ALT 0x30
#define TOT 0x118              /* altura para completar uma lista curta */
#define COR 0x0042C5F5         /* dourado, em BGR */

#define JANELA(p)  (*(int *)((p) + 0x2A0))
#define FOCO(p)    ((p)[0x2AA])
#define SLOT(p)    ((signed char)(p)[0x2AC])
#define CAT(p)     ((signed char)(p)[0x2AD])
#define MODO(p)    ((p)[0x35F])                                 /* 0 fora, 1 abrir, 2 apagar, 3 renomear */
#define REFAZ(p)   ((p)[0x364])
#define NCAB(p)    ((p)[0x366])
#define NCLONE(p)  ((p)[0x367])
#define DSP(p)     ((float)*(u32 *)((p) + 0x368))
#define ATUAL(p)   ((p)[0x36E])                                 /* linha marcada + 1; 0 = nenhuma */

/* ---- tabelas das 20 linhas e fonte com a estrela ---- */
extern const u32 estrela_fonte[];                               /* estrela.h, gerado pelo patch */
#include "estrela.h"
static const char ESTRELA[] = "\xEE\x80\x80";                   /* U+E000 */
#define ICONES_ORIG ((const char *const *)0x812684F4u)
#define CORES_ORIG  ((const u32 *)0x80FB52B4u)
const char *icones[20] = { [0 ... 19] = ESTRELA };
u32 cores[20] = { [0 ... 19] = COR };
static u8 guarda[TAM + 5], rec[TAM + 5];
static u8 pedido, editando, volta, anterior;                    /* n a renomear; n no teclado; ao voltar; tela antes do seletor */

static void copia(u8 *d, const u8 *s, int n) { while (n--) *d++ = *s++; }

static void limpa(int h) { for (int n = Linhas(h); n > 0; n--) Apaga(h, 0); }

/* mesmos limites da tela original: memoria do DSP, 2 CAB/IR, 1 Sound Clone */
static int proibido(u8 *p, int cat, float custo)
{
    return custo > DSP(p) || ((cat == 7 || cat == 16) && NCAB(p) >= 2) || (cat == 17 && NCLONE(p));
}

/* favorito n (1..MAXFAV): devolve a posicao do efeito na categoria, ou -1 se vazio */
static int favorito(int n, int *cat, short *g, short *i)
{
    u32 cab[2] = { 0, 0 };
    if (Ler(TIPO, n, cab, 8) != 8) return -1;
    *cat = cab[0] >> 24;
    if (*cat >= 18) return -1;                                   /* apagado = 0xFF */
    int pos = PosDoId(*cat, cab[1]);
    if (pos < 0) return -1;
    Separa(*cat, pos, g, i);
    return pos;
}

static int da_linha(int linha)                                   /* linha da lista -> n do favorito, 0 = nao ha */
{
    int cat; short g, i;
    for (int n = 1; n <= MAXFAV; n++)
        if (favorito(n, &cat, &g, &i) >= 0 && linha-- == 0) return n;
    return 0;
}

static int livre(void)
{
    int cat; short g, i;
    for (int n = 1; n <= MAXFAV; n++) if (favorito(n, &cat, &g, &i) < 0) return n;
    return 0;
}

static int igual(const u8 *a, const u8 *b, int n) { while (n--) if (*a++ != *b++) return 0; return 1; }

/* nome mostrado do favorito n: o do usuario, se houver e for deste favorito, senao o do efeito. d: NOME_MAX + 1 */
#define NOME_MAX 23
static int nome_de(int n, char *d)                              /* 1 = nome do usuario */
{
    int cat, k = 0; short g, i; u32 cab[2]; u8 r[8 + NOME + 1];
    d[0] = 0;
    if (favorito(n, &cat, &g, &i) < 0) return 0;
    if (Ler(TIPO, n, cab, 8) == 8 && Ler(TIPO, MAXFAV + n, r, sizeof r) == sizeof r && igual(r, (u8 *)cab, 8) && r[8]) {
        for (; k < NOME && r[8 + k]; k++) d[k] = r[8 + k];
        d[k] = 0;
        return 1;
    }
    for (const char *s = NomeEfeito(cat, g, i); k < NOME_MAX && s[k]; k++) d[k] = s[k];
    d[k] = 0;
    return 0;
}

/* nome vazio = volta ao nome do efeito */
static void grava_nome(int n, const char *nome)
{
    u8 r[8];
    if (Ler(TIPO, MAXFAV + n, r, 8) != 8 && !nome[0]) return;    /* nunca teve nome */
    for (int k = 0; k < TAM; k++) rec[k] = 0;
    if (nome[0]) {
        if (Ler(TIPO, n, rec, 8) != 8) return;
        for (int k = 0; k < NOME && nome[k]; k++) rec[8 + k] = nome[k];
    }
    Gravar(TIPO, MAXFAV + n, rec, TAM);
}

static int linha_de(int n)                                       /* n do favorito -> linha + 1 */
{
    int linhas = 0, cat; short g, i;
    for (int k = 1; k <= n; k++) linhas += favorito(k, &cat, &g, &i) >= 0;
    return linhas;
}

/* ---- teclado ---- */
/* no lugar da atualizacao da tela 13: a troca de tela nao pode ser feita dentro do toque na lista */
__attribute__((used)) void atualiza(u8 *p)
{
    static const u8 modo = 4;
    if (!pedido) { Atualiza(p); return; }
    editando = volta = pedido; pedido = 0;
    anterior = TELAS[2];
    TrocaTela(16, &modo);
}

__attribute__((used)) void tec_monta(u8 *t, int janela)
{
    static const u8 some[] = { 0x03, 0x04, 0x05, 0x24, 0x32, 0x39, 0x3A, 0x3B, 0x3C, 0x3D, 0x3E };
    char d[NOME_MAX + 1];
    TecMonta(t, janela);
    if (TECMODO(t) != 4) return;
    for (unsigned k = 0; k < sizeof some; k++) Esconde(Item(janela, 0x800 + some[k]));
    Rotulo(Item(janela, 0x831), Texto(0x189));                   /* RENAME */
    int h = Item(janela, 0x833);
    nome_de(editando, d);
    d[NOME] = 0;
    CampoMax(h, NOME);
    CampoPoe(h, d);
    CampoCursor(h, CampoTam(h));
}

__attribute__((used)) void tec_salva(u8 *t)
{
    char d[NOME + 1], efeito[NOME_MAX + 1];
    if (TECMODO(t) != 4) { TecSalva(t); return; }
    CampoLe(Item(JANELA(t), 0x833), d, sizeof d);
    int f = NOME;                                                /* tira espacos do fim */
    d[NOME] = 0;
    for (int k = 0; k < NOME; k++) if (!d[k]) { f = k; break; }
    while (f && d[f - 1] == ' ') f--;
    d[f] = 0;
    if (!nome_de(editando, efeito)) {                            /* sem nome proprio e nada mudou */
        efeito[NOME] = 0;
        int k = 0;
        while (d[k] && d[k] == efeito[k]) k++;
        if (d[k] == efeito[k]) return;
    }
    grava_nome(editando, d);
}

static void completa(int h, int n) { if (n < 6) Acrescenta(h, " ", TOT - n * ALT); }

__attribute__((used)) int enche_esq(u8 *p)
{
    int h = Item(JANELA(p), 0x810);
    if (volta) {                                                 /* voltou do teclado: continua nos favoritos */
        if (TELAS[2] == 16) { TELAS[2] = anterior; MODO(p) = 1; ATUAL(p) = linha_de(volta); }
        volta = 0;
    }
    icones[0] = ICONES_ORIG[0]; cores[0] = CORES_ORIG[0];
    for (int c = 0; c < 18; c++) { icones[c + 2] = ICONES_ORIG[c + 1]; cores[c + 2] = CORES_ORIG[c + 1]; }
    if (FOCO(p) != 1) Moldura(h, 0);
    limpa(h);
    Acrescenta(h, Texto(0x21A), ALT); Dado(h, 0, 0);
    Acrescenta(h, "Favorites", ALT);  Dado(h, 1, 0);
    for (int c = 0; c < 18; c++) {
        Acrescenta(h, NomeCategoria(c), ALT);
        Dado(h, c + 2, proibido(p, c, CustoCat(c)));
    }
    int linha = MODO(p) ? 1 : CAT(p) < 0 ? 0 : CAT(p) + 2;
    EsqCor(h, 4, cores[linha]);
    EsqPoeMarcada(h, linha);
    EsqPoeCursor(h, linha);
    if (!EsqVisivel(h, linha)) Rola(h, linha);
    Redesenha(h);
    return 20;
}

__attribute__((used)) void escolhe_esq(u8 *p)
{
    int h = Item(JANELA(p), 0x810), linha = EsqCursor(h);
    if (linha == 1) {
        if (!MODO(p)) { MODO(p) = 1; ATUAL(p) = 0; }
        REFAZ(p) = 1;
        return;
    }
    if (MODO(p)) { MODO(p) = 0; REFAZ(p) = 1; }
    /* a original trabalha com "linha = categoria + 1": entrega assim e depois volta para as 20 linhas */
    EsqPoeMarcada(h, CAT(p) + 1);
    EsqPoeCursor(h, linha ? linha - 1 : 0);
    EscEsq(p);
    int m = EsqMarcada(h);
    EsqPoeMarcada(h, m ? m + 1 : 0);
    EsqPoeCursor(h, linha);
}

__attribute__((used)) u32 enche_meio(u8 *p)
{
    if (!MODO(p)) return EnchMeio(p);
    int h = Item(JANELA(p), 0x811), linha = MODO(p) >= 2 ? MODO(p) : 0;
    if (FOCO(p) != 2) Moldura(h, 0);
    limpa(h);
    Acrescenta(h, "Open", ALT);
    Acrescenta(h, CAT(p) < 0 ? "No effect" : livre() ? "Save current" : "List full", ALT);
    Acrescenta(h, "Delete", ALT);
    Acrescenta(h, "Rename", ALT);
    for (int i = 0; i < 4; i++) Dado(h, i, 0);
    completa(h, 4);
    PoeMarcada(h, linha); PoeCursor(h, linha);
    Redesenha(h);
    return 4;
}

__attribute__((used)) void escolhe_meio(u8 *p)
{
    if (!MODO(p)) { EscMeio(p); return; }
    int linha = Cursor(Item(JANELA(p), 0x811)), n;
    MODO(p) = linha >= 2 ? linha : 1;
    REFAZ(p) = 1;
    if (linha != 1 || CAT(p) < 0 || !(n = livre())) return;
    int aviso = LeAviso();                                       /* nao mexe no que o usuario copiou */
    copia(guarda, CLIP, TAM);
    Copiar(SLOT(p));
    copia(rec, CLIP, TAM);
    copia(CLIP, guarda, TAM);
    PoeAviso(aviso);
    ATUAL(p) = 0;
    if (Gravar(TIPO, n, rec, TAM) != TAM) return;
    grava_nome(n, "");                                           /* nome que tenha sobrado nesta posicao */
    ATUAL(p) = linha_de(n);
}

__attribute__((used)) u32 enche_dir(u8 *p)
{
    if (!MODO(p)) return EnchDir(p);
    int h = Item(JANELA(p), 0x812), linhas = 0, cat, pos; short g, i;
    if (FOCO(p) != 3) Moldura(h, 0);
    limpa(h);
    for (int n = 1; n <= MAXFAV; n++) {
        char t[32], *d = t;
        if ((pos = favorito(n, &cat, &g, &i)) < 0) continue;
        int v = linhas + 1;
        *d++ = '0' + v / 10; *d++ = '0' + v % 10; *d++ = '.'; *d++ = ' ';
        nome_de(n, d);
        Acrescenta(h, t, ALT);
        /* ao apagar nao ha limite de DSP */
        Dado(h, linhas, (u32)Icone(cat, pos) << 16 | (MODO(p) == 1 && proibido(p, cat, CustoEfeito(cat, g, i))));
        linhas++;
    }
    int total = linhas;
    if (!linhas) { Acrescenta(h, "(empty)", ALT); Dado(h, 0, 0xFFu << 16); total = 1; }
    completa(h, total);
    int atual = ATUAL(p) && ATUAL(p) <= linhas ? ATUAL(p) - 1 : -1;
    PoeMarcada(h, atual < 0 ? 0xFFFF : atual);
    PoeCursor(h, atual < 0 ? 0 : atual);
    if (atual >= 0 && !Visivel(h, atual)) Rola(h, atual);
    Redesenha(h);
    return total;
}

__attribute__((used)) void escolhe_dir(u8 *p)
{
    if (!MODO(p)) { EscDir(p); return; }
    int linha = Cursor(Item(JANELA(p), 0x812)), n = da_linha(linha), cat; short g, i;
    if (!n || favorito(n, &cat, &g, &i) < 0) return;
    if (MODO(p) == 2) {
        for (int k = 0; k < TAM; k++) rec[k] = 0;
        rec[3] = 0xFF;
        Gravar(TIPO, n, rec, TAM);
        MODO(p) = 1; ATUAL(p) = 0; REFAZ(p) = 1;
        return;
    }
    if (MODO(p) == 3) { pedido = n; return; }
    if (proibido(p, cat, CustoEfeito(cat, g, i)) || Ler(TIPO, n, rec, TAM) != TAM) return;
    copia(guarda, CLIP, TAM);
    copia(CLIP, rec, TAM);
    Colar(SLOT(p));
    copia(CLIP, guarda, TAM);
    ATUAL(p) = linha + 1;
    REFAZ(p) = 1;
}
