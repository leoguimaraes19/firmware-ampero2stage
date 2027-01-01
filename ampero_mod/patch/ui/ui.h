/* Interface nova do Ampero II Stage: camada de desenho abstrata.
   As telas (tela_*.c) so usam estas funcoes. Implementacoes:
   - pc/mock.c  : no PC, gera comandos que pc/render.html desenha (simulacao);
   - pedal.c    : no pedal, chama a biblioteca grafica do firmware V1.7.0. */
#ifndef UI_H
#define UI_H
typedef unsigned int  u32;
typedef unsigned char u8;

/* cores 0xRRGGBB (o lado do pedal converte para 0x00BBGGRR) */
enum {
    /* visual inspirado na Quad Cortex: preto, cinzas neutros, verde = ativo, amarelo = cena.
       Cinzas multiplos de 8: a tela e RGB565 e os outros ficam arroxeados. */
    C_BG = 0x000000, C_LINE = 0x282828, C_OFF = 0x585858, C_TEXT = 0xF4F4F4, C_ACCENT = 0x3CF064,
    C_TUNED = 0x3CF064, C_CLIP = 0xFF3B3B, C_SURFACE = 0x202020, C_SUNK = 0x101010, C_RAISED = 0x404040,
    C_PRIMARY = 0xFFFFFF, C_SECOND = 0xACACAC, C_QUIET = 0x7A7A7A, C_ACCBG = 0x0B3A18, C_EDGE = 0x484848,
    C_ONFILL = 0x000000, C_WARN = 0xFF9F2E, C_SCENE = 0xFFD02E
};
/* fontes por tamanho aproximado em px */
enum { F_14, F_17, F_19, F_22, F_28, F_34, F_46, F_52, F_96, F_N };
/* alinhamento do texto na caixa */
enum { A_ESQ = 0, A_CENTRO = 1, A_DIR = 2 };

void ui_fill(int x, int y, int w, int h, u32 cor);                     /* retangulo cheio */
void ui_round(int x, int y, int w, int h, int r, u32 cor);             /* retangulo arredondado cheio */
void ui_borda(int x, int y, int w, int h, int r, int esp, u32 cor);    /* contorno arredondado */
void ui_linha(int x0, int y0, int x1, int y1, int esp, u32 cor);       /* linha horizontal/vertical */
void ui_losango(int cx, int cy, int r, u32 cor);
void ui_knob(int cx, int cy, int r, int mil, u32 cor);                 /* botao giratorio com arco (0..1000) */
void ui_icone(int cat, int x, int y, int w, int h, u32 cor);           /* icone da categoria (fonte da fabrica) */
void ui_bloco(int cat, int x, int y, int lado, int ligado, int sel);   /* quadrado preto, contorno colorido, icone */
#define UI_RAIO 8                                                      /* cantos: nada de pilula */
void ui_texto(int x, int y, int w, int h, const char *s, int fonte, u32 cor, int alinha); /* corta com "..." */

int  ui_largura(const char *s, int fonte);

/* categorias de efeito: cor do texto/borda e cor de fundo do bloco (do prototipo) */
enum { K_DYN, K_FREQ, K_WAH, K_DRV, K_AMP, K_PREAMP, K_CAB, K_IR, K_EQ, K_MOD, K_DLY, K_RVB, K_N };
extern const char *const ui_cat_nome[K_N];
extern const u32 ui_cat_cor[K_N], ui_cat_fundo[K_N];

/* dados que as telas mostram; no pedal, pedal.c preenche a partir do firmware */
typedef struct { int cat; u8 usado, ligado; char nome[24]; } UiSlot;
typedef struct { char rotulo[24]; char valor[12]; int fracao_mil; u32 cor; u8 usado; } UiParam;
typedef struct {
    char preset[8];          /* "A01-1" */
    char nome[24];
    char banco[5][24];       /* nomes dos 5 patches do banco */
    int  no_banco;           /* 0..4: qual dos 5 esta ativo */
    int  dsp, bpm, volume, cena;  /* cena 0..2 */
    int  modo_stomp;         /* 0 = Patch, 1 = Stomp */
    UiSlot slot[12];
    int  sel;                /* slot selecionado */
    int  split;              /* 1..6 = Split depois do bloco k (6 = inicio da linha B), 0 = serie de 12 */
    UiParam param[3];        /* tres knobs */
    int  medidor[3];         /* OUT, PRESET, IN em milesimos */
} UiDados;

/* barra de cima: nome a esquerda, botoes a direita (mesmas posicoes na Patch e na Cadeia) */
enum { TB_MODO = 380, TB_BPM = 470, TB_VOL = 542, TB_CENA = 612, TB_BAT = 658, TB_SALVAR = 704, TB_MENU = 750 };
void ui_titulo(const char *num, const char *nome, int x, int w);
void ui_medidor_dsp(int x, int y, int pct);
void ui_titulo_dsp(const char *n, const char *nome, int x, int w, int pct);
void ui_disquete(int cx, int cy, u32 cor);
void ui_menu(int cx, int cy, u32 cor);
extern const u32 ui_cor_patch[5];                                      /* cor do numero de cada patch do banco */
void ui_paragrafo(int x, int y, int w, int alt, int max, const char *s, u32 cor);
void tela_patch(const UiDados *d);
void tela_cadeia(const UiDados *d);
#endif
