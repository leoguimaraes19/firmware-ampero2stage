/* Tela "Favorites" do Ampero II Stage V1.7.0. Sem variaveis globais: o slot e o modo vao no Id da janela.
   Compilado e gravado por patch_fav3.py, que passa FAV_COPY (funcao da etapa 1) em -D. */
typedef unsigned char u8;
typedef unsigned int u32;
typedef struct { int id, win, src; void *data; } Msg;
typedef struct { int x, y; u8 pressed; } Pid;

#define FN(end, ret, ...) ((ret (*)(__VA_ARGS__))((end) | 1))
#define TELA(off) (0x80DB3AD0u + (off))          /* atalhos da GUI */
#define ITCM(off) ((off) - 0x1C)                 /* sistema de arquivos e presets */

#define CreateDialogBox FN(TELA(0x4C7CE), int, const u32 *, int, void (*)(Msg *), int, int, int)
#define EndDialog       FN(TELA(0x4C800), void, int, int)
#define DefaultProc     FN(TELA(0x4DB06), void, Msg *)
#define SetBkColor      FN(TELA(0x4DB10), void, int, u32)
#define GetId           FN(TELA(0x4DB2E), int, int)
#define SetColor        FN(TELA(0x4C6B6), void, u32)
#define GetFont         FN(TELA(0x4C670), const void *, int)
#define SetFont         FN(TELA(0x4D0E8), void, const void *)
#define Texto           FN(TELA(0x4DACA), void, const char *, int, int)
#define PosDoId         FN(TELA(0x6CADC), int, int, u32)
#define Separa          FN(TELA(0x6E040), void, int, int, int *, int *)
#define NomeEfeito      FN(TELA(0x70B2C), const char *, int, int, int)
#define NomeCategoria   FN(TELA(0x79CA4), const char *, int)
#define Ler             FN(ITCM(0x105BC), int, int, int, void *, int)
#define Gravar          FN(ITCM(0x10930), int, int, int, const void *, int)
#define Colar           FN(ITCM(0x262D8), int, int)

#define CLIP ((u8 *)0x20010C20)
#define TAM 539
#define TIPO 7                  /* 8o tipo de registro, criado na etapa 1: 0 = ultima copia, 1..5 = favoritos */
#define ALTURA 60
#define TOPO 20
#define ID_BASE 0x800           /* Id = base | carregar << 4 | slot */

static void trata(Msg *m);

static void abre(int slot, int carregar)
{
    const u32 *modelo = (const u32 *)0x80FB2300u;      /* registro WINDOW 800x480 de uma tela do fabricante */
    u32 r[7];
    for (int i = 0; i < 7; i++) r[i] = modelo[i];
    r[2] = (r[2] & 0xFFFF0000u) | ID_BASE | carregar << 4 | (slot & 15);
    CreateDialogBox(r, 1, trata, 0, 0, 0);
}

__attribute__((section(".text.copiar"), used)) int copiar(int slot)
{
    int ret = FN(FAV_COPY, int, int)(slot);             /* copia e guarda como "ultimo copiado" */
    abre(slot, 0);
    return ret;
}

__attribute__((used)) int colar(int slot)
{
    abre(slot, 1);
    return 0;
}

static char *junta(char *d, const char *s)
{
    for (int i = 0; s && s[i] && i < 24; i++) *d++ = s[i];
    *d = 0;
    return d;
}

/* linha n: "3  DRV  Nome do efeito" */
static void descreve(char *d, int n)
{
    u32 cab[2];                                          /* bytes 0..7 do registro: [3]=categoria, [4..7]=ID */
    d[0] = '0' + n; d[1] = ' '; d[2] = ' '; d += 3;
    if (!n) { junta(d - 3, "Ultimo copiado"); return; }
    if (Ler(TIPO, n, cab, 8) != 8) { junta(d, "(vazio)"); return; }
    int cat = cab[0] >> 24;
    if (cat >= 12) { junta(d, "(vazio)"); return; }
    d = junta(d, NomeCategoria(cat));
    int pos = PosDoId(cat, cab[1]);
    if (pos < 0) return;
    int grupo = 0, item = 0;
    Separa(cat, pos, &grupo, &item);
    d = junta(d, "  ");
    junta(d, NomeEfeito(cat, (short)grupo, (short)item));
}

static void trata(Msg *m)
{
    if (m->id != 29 && m->id != 15 && m->id != 576) { DefaultProc(m); return; }
    if (m->id == 29) { SetBkColor(m->win, 0x00401000); return; }
    int id = GetId(m->win), carregar = id >> 4 & 1, slot = id & 15;
    int primeiro = carregar ? 0 : 1;                     /* ao salvar nao ha linha "ultimo copiado" */
    int linhas = 6 - primeiro;                           /* depois delas vem "Sair" */
    if (m->id == 15) {
        char t[64];
        SetColor(0x00FFFFFF);
        SetFont(GetFont(1));
        for (int i = 0; i < linhas; i++) {
            descreve(t, primeiro + i);
            Texto(t, 40, TOPO + 15 + i * ALTURA);
        }
        Texto(carregar ? "Sair" : "Sair sem salvar", 40, TOPO + 15 + linhas * ALTURA);
        Texto(carregar ? "CARREGAR" : "SALVAR EM", 600, TOPO + 15);
        return;
    }
    const Pid *p = m->data;
    if (!p || p->pressed || p->y < TOPO) return;         /* age so ao soltar o dedo */
    int i = (p->y - TOPO) / ALTURA;
    if (i > linhas) return;
    if (i < linhas) {
        int n = primeiro + i;
        if (!carregar) {
            Gravar(TIPO, n, CLIP, TAM);
        } else {
            u32 cab[2];
            if (Ler(TIPO, n, cab, 8) != 8 || (cab[0] >> 24) >= 12) return;   /* linha vazia: continua aberta */
            if (Ler(TIPO, n, CLIP, TAM) != TAM) return;
            Colar(slot);
        }
    }
    EndDialog(m->win, 0);
}
