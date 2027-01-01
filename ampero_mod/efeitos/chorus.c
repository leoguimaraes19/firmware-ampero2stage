/* SPDX-License-Identifier: MIT */
/* Modulacao de quatro tipos, algoritmos proprios, sobre uma linha de atraso curta com leitura cubica:
 *  Chorus   : uma voz por lado, cerca de 10 ms.
 *  Ensemble : tres vozes por lado, com um balanco lento e um tremor rapido.
 *  Vibrato  : so a voz modulada; com Mix de 50 para cima nao ha som direto.
 *  Flanger  : atraso de 0,4 a 5 ms com realimentacao.
 * Width afasta as modulacoes dos dois lados. A variacao de afinacao tem teto: Rate alto nao desafina mais. */
#include "vfx_effect.h"
#include "vfx_math.h"

#define LEN   2048u                     /* quadros: 42 ms a 48 kHz */
#define MASK  (LEN - 1u)
#define TICK  16u                       /* quadros entre contas da modulacao */
#define FILL  0.025f                    /* segundos de som na linha antes de o efeito entrar */

#ifdef VFX_SEM_TEXTO
#define TXT(t) 0
#else
#define TXT(t) t
#endif

enum { MIX, RATE, DEPTH, TYPE, TONE, FEEDBACK, SYNC, WIDTH };
enum { CHORUS, ENSEMBLE, VIBRATO, FLANGER };

static const struct vfx_param params[] = {
    { .name = TXT("Mix"),      .min = 0,    .max = 100, .step = 1,    .def = 50, .unit = VFX_PERCENT },
    { .name = TXT("Rate"),     .min = 0.1f, .max = 10,  .step = 0.1f, .def = 0.8f, .unit = VFX_HZ,
      .flags = VFX_TEMPO_SYNCED, .sync_param = SYNC },
    { .name = TXT("Depth"),    .min = 0,    .max = 100, .step = 1,    .def = 50, .unit = VFX_PERCENT },
    { .name = TXT("Type"),     .min = 0,    .max = 3,   .step = 1,    .def = 0,
      .options = TXT("Chorus\0Ensemble\0Vibrato\0Flanger\0") },
    { .name = TXT("Tone"),     .min = 0,    .max = 100, .step = 1,    .def = 70, .unit = VFX_PERCENT },
    { .name = TXT("Feedback"), .min = 0,    .max = 100, .step = 1,    .def = 20, .unit = VFX_PERCENT },
    { .name = TXT("Sync"),     .min = 0,    .max = 1,   .step = 1,    .def = 0,
      .flags = VFX_SWITCH, .options = TXT("Off\0On\0") },
    { .name = TXT("Width"),    .min = 0,    .max = 100, .step = 1,    .def = 80, .unit = VFX_PERCENT },
};

/* por tipo: atraso central (ms), balanco maximo (ms) e variacao maxima de velocidade (0.012 = 20 cents) */
static const float base_ms[4] = { 10.0f, 12.0f, 7.0f, 0.4f }, swing_ms[4] = { 3.0f, 3.0f, 5.0f, 2.3f };
static const float bend[4] = { 0.012f, 0.008f, 0.03f, 0.03f };

struct state {
    float *line;
    float rate, ph, fast;               /* fases: principal e tremor do Ensemble */
    float gate;                         /* 0..1: entrada e saida do efeito, e troca de tipo */
    float swing, width, mix, fb;        /* suavizados */
    float d[6], dd[6];                  /* atraso de cada voz, em quadros, e passo por quadro; pares = esquerda */
    float g, dg, w, dw, f, df;          /* ganhos: som direto, efeito e realimentacao, e passos */
    float side;                         /* Ensemble: quanto as vozes se separam entre os lados */
    float lp[2];
    uint32_t pos, valid, left;
    int type;
    uint8_t resting, fresh;
};

static int init(void *state, void *buffer, const struct vfx_env *env, const float *knobs)
{
    struct state *s = state;
    (void)knobs;
    if (env->buffer_bytes < LEN * 2 * sizeof(float))
        return 1;
    s->line = buffer;
    s->rate = env->rate;
    s->ph = s->fast = 0.0f;
    s->resting = 1;
    return 0;
}

static void wake(struct state *s)
{
    int i;
    s->gate = 0.0f;
    s->g = 1.0f;
    s->dg = s->w = s->dw = s->f = s->df = s->lp[0] = s->lp[1] = 0.0f;
    s->swing = s->width = s->mix = s->fb = s->side = 0.0f;
    for (i = 0; i < 6; i++) { s->d[i] = 16.0f; s->dd[i] = 0.0f; }
    for (i = 0; i < (int)(LEN * 2); i++) s->line[i] = 0.0f;
    s->pos = s->valid = s->left = 0;
    s->type = -1;
    s->resting = 0;
    s->fresh = 1;
}

/* leitura cubica d quadros atras do ultimo escrito (d >= 2) */
static inline float tap(const float *line, uint32_t pos, float d, uint32_t c)
{
    uint32_t n = (uint32_t)d, i = pos - n;
    float f = d - (float)n;
    float a = line[2 * ((i + 1u) & MASK) + c], b = line[2 * (i & MASK) + c];
    float e = line[2 * ((i - 1u) & MASK) + c], h = line[2 * ((i - 2u) & MASK) + c];
    float c1 = 0.5f * (e - a), c2 = a - 2.5f * b + 2.0f * e - 0.5f * h, c3 = 0.5f * (h - a) + 1.5f * (b - e);
    return ((c3 * f + c2) * f + c1) * f + b;
}

static inline float wrap(float x) { return x >= 1.0f ? x - 1.0f : x; }

/* a cada TICK quadros: para onde vao atrasos e ganhos no proximo trecho */
static void control(struct state *s, const struct vfx_io *io)
{
    const float *k = io->knobs, ms = s->rate * 0.001f, inv = 1.0f / (float)TICK;
    const float hz = vfx_clampf(k[RATE], 0.05f, 10.0f), depth = k[DEPTH] * 0.01f;
    int type = (int)(k[TYPE] + 0.5f), i, c, voices;
    float a, m, to, sw, fsw = 0.0f, off, center, want = 0.0f;

    if (type < 0 || type > 3) type = 0;
    if (s->type != type && s->gate <= 0.0f) { s->type = type; s->fresh = 1; }   /* troca com o efeito em silencio */
    if (s->type == type && (float)s->valid >= FILL * s->rate) want = 1.0f;
    s->gate = want > s->gate ? vfx_minf(s->gate + 0.0625f, 1.0f) : want < s->gate ? vfx_maxf(s->gate - 0.0625f, 0.0f) : s->gate;
    type = s->type;

    s->ph = wrap(s->ph + hz * (float)TICK / s->rate);
    s->fast = wrap(s->fast + vfx_minf(hz * 6.3f, 7.0f) * (float)TICK / s->rate);

    a = s->fresh ? 0.0f : 1.0f - (float)TICK / (0.04f * s->rate);               /* cerca de 40 ms */
    to = depth * vfx_minf(swing_ms[type], 1000.0f * bend[type] / (VFX_TWO_PI * hz));
    s->swing = to + (s->swing - to) * a;
    to = k[WIDTH] * 0.01f * (type == FLANGER ? 0.25f : 0.5f);
    s->width = to + (s->width - to) * a;
    s->side = type == ENSEMBLE ? 1.6f * s->width : 0.0f;
    to = k[MIX] * 0.01f;
    if (type == VIBRATO) to = vfx_minf(2.0f * to, 1.0f);
    s->mix = to + (s->mix - to) * a;
    to = k[FEEDBACK] * 0.01f;
    to = type == FLANGER ? 0.3f + 0.55f * to : 0.5f * to;
    s->fb = to + (s->fb - to) * a;

    sw = s->swing;
    center = base_ms[type] + (type == FLANGER ? sw : 0.0f);
    if (type == ENSEMBLE) fsw = depth * vfx_minf(0.3f, 4.0f / (VFX_TWO_PI * vfx_minf(hz * 6.3f, 7.0f)));
    voices = type == ENSEMBLE ? 3 : 1;
    for (i = 0; i < voices; i++)
        for (c = 0; c < 2; c++) {
            off = (float)i * (1.0f / 3.0f) + (c ? s->width : 0.0f);
            to = center + sw * vfx_sin01(s->ph + off);
            if (type == ENSEMBLE) to += fsw * vfx_sin01(s->fast + off);
            to *= ms;
            if (s->fresh) s->d[2 * i + c] = to;
            s->dd[2 * i + c] = (to - s->d[2 * i + c]) * inv;
        }
    /* metade e metade soa mais baixo que o som direto: o ganho compensa no meio do curso */
    m = s->mix * s->gate;
    a = 1.0f + (type == VIBRATO ? 0.0f : 1.2f) * m * (1.0f - m);
    s->dg = ((1.0f - m) * a - s->g) * inv;
    s->dw = (m * a * (type == ENSEMBLE ? 0.55f : type == FLANGER ? 1.35f - 0.5f * s->fb : 1.0f) - s->w) * inv;
    /* a realimentacao some junto com o efeito: o salto do atraso na troca de tipo nao entra na linha */
    s->df = (s->fb * s->gate * (type == ENSEMBLE ? 0.333f : 1.0f) - s->f) * inv;
    s->fresh = 0;
    s->left = TICK;
}

static void process(void *state, const struct vfx_io *io)
{
    struct state *s = state;
    uint32_t i;
    float w, a;
    if (s->resting) {
        if (!io->enabled)
            return;                                     /* o sinal, intacto */
        wake(s);
    }
    w = VFX_TWO_PI * 1200.0f * vfx_exp2f(io->knobs[TONE] * 0.039f) / s->rate;
    a = w / (1.0f + w);

    if (!io->enabled) {                                 /* ultimo bloco: sai em rampa e descansa */
        s->dg = (1.0f - s->g) / (float)io->frames;
        s->dw = -s->w / (float)io->frames;
        s->resting = 1;
    }
    for (i = 0; i < io->frames; i++) {
        uint32_t c;
        if (io->enabled) {
            if (!s->left) control(s, io);
            s->left--;
        }
        s->g += s->dg;
        s->w += s->dw;
        s->f += s->df;
        for (c = 0; c < 2; c++) {
            float in = io->io[2 * i + c], y;
            s->d[c] += s->dd[c];
            y = tap(s->line, s->pos - 1u, s->d[c] - 1.0f, c);           /* a linha ainda nao tem o quadro atual */
            if (s->type == ENSEMBLE) {
                s->d[2 + c] += s->dd[2 + c];
                s->d[4 + c] += s->dd[4 + c];
                y = y * (c ? 1.0f - s->side : 1.0f + s->side) + tap(s->line, s->pos - 1u, s->d[2 + c] - 1.0f, c)
                  + tap(s->line, s->pos - 1u, s->d[4 + c] - 1.0f, c) * (c ? 1.0f + s->side : 1.0f - s->side);
            }
            s->lp[c] += a * (y - s->lp[c]);
            y = s->lp[c];
            s->line[2 * s->pos + c] = in + vfx_softclip(y * s->f);
            io->io[2 * i + c] = in * s->g + y * s->w;
        }
        s->pos = (s->pos + 1u) & MASK;
        if (s->valid < LEN) s->valid++;
    }
}

VFX_EFFECT = {
    VFX_HEADER,
    .name = "Chorus", .category = "Mod", .block = VFX_MOD,
    .params = params, .nparams = VFX_COUNT(params),
    .state_size = sizeof(struct state),
    .buffer_size = LEN * 2 * sizeof(float),
    .init = init, .process = process,
};
