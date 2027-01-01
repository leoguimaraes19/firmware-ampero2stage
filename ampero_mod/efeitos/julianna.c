/* SPDX-License-Identifier: MIT */
/* Vibrato e chorus com carater de BBD, algoritmo proprio, inspirado nos controles publicos do Walrus Julianna
 * (D-C-V, Lag, Drift, tres ondas, segunda velocidade). Nao copia circuito nem codigo.
 *  - leitura da linha por sinc de 16 pontos (janela Kaiser, 256 fases interpoladas): a voz nao perde brilho nem ganha chiado ao balancar;
 *  - Warm: compressor e expansor iguais em volta da linha, como num pedal de BBD, com saturacao leve e mais escuro em Lag alto;
 *  - Depth em variacao de afinacao: mudar o Rate nao desafina mais. Drift mexe na fase: com Sync, nunca sai do andamento. */
#include "vfx_effect.h"
#include "vfx_math.h"

#define LEN   4096u                     /* quadros por canal, gravados duas vezes: toda leitura e continua */
#define MASK  (LEN - 1u)
#define TAPS  16
#define FASES 256
#define TICK  16u

#ifdef VFX_SEM_TEXTO
#define TXT(t) 0
#else
#define TXT(t) t
#endif

/* ordem: as duas chaves ficam no knob 3 de grupos do lado direito da tela */
enum { DCV, RATE, DEPTH, WAVE, LAG, SYNC, TONE, WIDTH, WARM, DRIFT, RATE2, FAST };
enum { SINE, TRIANGLE, RANDOM, TAPE, WAVES };

#define PCT(n, d) { .name = TXT(n), .min = 0, .max = 100, .step = 1, .def = d, .unit = VFX_PERCENT }
static const struct vfx_param params[] = {
    PCT("D-C-V", 100),
    { .name = TXT("Rate"),   .min = 0.1f, .max = 10, .step = 0.1f, .def = 4.5f, .unit = VFX_HZ,
      .flags = VFX_TEMPO_SYNCED, .sync_param = SYNC },
    PCT("Depth", 40),
    { .name = TXT("Wave"),   .min = 0, .max = 3, .step = 1, .def = 0, .options = TXT("Sine\0Triangle\0Random\0Tape\0") },
    PCT("Lag", 35),
    { .name = TXT("Sync"),   .min = 0, .max = 1, .step = 1, .def = 0, .flags = VFX_SWITCH, .options = TXT("Off\0On\0") },
    PCT("Tone", 75),
    PCT("Width", 25),
    PCT("Warm", 40),
    PCT("Drift", 15),
    { .name = TXT("Rate 2"), .min = 0.1f, .max = 10, .step = 0.1f, .def = 7, .unit = VFX_HZ },
    { .name = TXT("Fast"),   .min = 0, .max = 1, .step = 1, .def = 0, .flags = VFX_SWITCH, .options = TXT("Off\0On\0") },
};

struct ruido { float a, b, ph; uint32_t r; };           /* caminho aleatorio liso entre -1 e 1 */
struct state {
    float *line[2], *sinc;
    float rate;
    float hz, lag, depth, tone, warm, width, mix;       /* suavizados */
    float peso[WAVES];                                  /* mistura das ondas: trocar de onda nao estala */
    float ph, ph2, ph3;
    struct ruido rn[3];                                 /* esquerda, direita, drift */
    float gate, g, dg, w, dw;                           /* entrada do efeito; ganhos direto e da voz */
    float t[2], dt[2], d[2];                            /* atraso em quadros: alvo, passo e o que se usa */
    float a1[2], a2[2], a3[2], ic[2][2][2];             /* filtros: antes e depois da linha */
    float ec, ee, hp[2], drive, bias, off, norm;        /* compressor, expansor, corrente continua, saturacao */
    uint32_t pos, valid, left;
    uint8_t resting, fresh;
};

static int init(void *state, void *buffer, const struct vfx_env *env, const float *knobs)
{
    struct state *s = state;
    int p, j, n;
    (void)knobs;
    if (env->buffer_bytes < (4 * LEN + (FASES + 1) * TAPS) * sizeof(float))
        return 1;
    s->line[0] = buffer;
    s->line[1] = s->line[0] + 2 * LEN;
    s->sinc = s->line[1] + 2 * LEN;
    s->rate = env->rate;
    for (p = 0; p <= FASES; p++) {
        float *h = s->sinc + p * TAPS, soma = 0.0f;
        for (j = 0; j < TAPS; j++) {
            float x = (float)(j - TAPS / 2) + (float)p * (1.0f / FASES);
            float q = 20.25f * (1.0f - x * x * (4.0f / (TAPS * TAPS))), t = 1.0f, i0 = 1.0f;    /* Kaiser, beta 9 */
            for (n = 1; n < 20; n++) { t *= q / (float)(n * n); i0 += t; }
            h[j] = (vfx_absf(x) < 1e-6f ? 1.0f : vfx_sin01(0.5f * x) / (VFX_PI * x)) * i0;
            soma += h[j];
        }
        soma = 1.0f / soma;
        for (j = 0; j < TAPS; j++) h[j] *= soma;
    }
    s->ph = s->ph2 = s->ph3 = 0.0f;
    for (j = 0; j < 3; j++) {
        s->rn[j].a = s->rn[j].b = s->rn[j].ph = 0.0f;
        s->rn[j].r = 0x9E3779B9u * (uint32_t)(j + 1);
    }
    s->resting = 1;
    return 0;
}

static void wake(struct state *s)
{
    int i;
    float *z = &s->ic[0][0][0];
    for (i = 0; i < 8; i++) z[i] = 0.0f;
    s->gate = s->dg = s->w = s->dw = s->hp[0] = s->hp[1] = 0.0f;
    s->g = 1.0f;
    s->hz = s->lag = s->depth = s->tone = s->warm = s->width = s->mix = 0.0f;
    for (i = 0; i < WAVES; i++) s->peso[i] = 0.0f;
    s->ec = s->ee = 0.0f;
    s->pos = s->valid = s->left = 0;
    s->resting = 0;
    s->fresh = 1;
}

static inline float wrap(float x) { return x >= 1.0f ? x - 1.0f : x < 0.0f ? x + 1.0f : x; }

static float passeio(struct ruido *n, float passo)
{
    float p;
    n->ph += passo;
    if (n->ph >= 1.0f) {
        n->ph -= 1.0f;
        n->r ^= n->r << 13; n->r ^= n->r >> 17; n->r ^= n->r << 5;
        n->a = n->b;
        n->b = (float)(int32_t)n->r * (1.0f / 2147483648.0f);
    }
    p = n->ph;
    return n->a + (n->b - n->a) * p * p * (3.0f - 2.0f * p);
}

/* a cada TICK quadros */
static void control(struct state *s, const struct vfx_io *io)
{
    static const float giro[WAVES] = { 6.2832f, 4.0f, 6.0f, 6.9f };            /* inclinacao maxima de cada onda, por ciclo */
    const float *k = io->knobs, inv = 1.0f / (float)TICK, dts = (float)TICK / s->rate;
    const float ra = s->fresh ? 1.0f : 4.0f * dts, ka = s->fresh ? 1.0f : 14.0f * dts, la = s->fresh ? 1.0f : 7.0f * dts;
    int wave = (int)(k[WAVE] + 0.5f), i, c;
    float passo, dr, sl = 0.0f, centro, sw, fc, far = 0.0f, r[2];

    if (wave < 0 || wave >= WAVES) wave = 0;
    s->hz += (vfx_clampf(k[FAST] >= 0.5f ? k[RATE2] : k[RATE], 0.05f, 10.0f) - s->hz) * ra;      /* acelera e freia em rampa */
    s->depth += (k[DEPTH] * 0.01f - s->depth) * ka;
    s->tone += (k[TONE] * 0.01f - s->tone) * ka;
    s->warm += (k[WARM] * 0.01f - s->warm) * ka;
    s->width += (k[WIDTH] * 0.005f - s->width) * ka;
    s->mix += (k[DCV] * 0.01f - s->mix) * ka;
    s->lag += (k[LAG] * 0.01f - s->lag) * la;
    for (i = 0; i < WAVES; i++) {
        s->peso[i] += ((i == wave ? 1.0f : 0.0f) - s->peso[i]) * ka;
        sl += s->peso[i] * giro[i];
    }
    passo = s->hz * dts;
    s->ph = wrap(s->ph + passo);
    s->ph2 = wrap(s->ph2 + passo * 0.381966f);
    s->ph3 = wrap(s->ph3 + passo * 2.618034f);
    dr = k[DRIFT] * 0.004f * passeio(&s->rn[2], passo * 0.4f);                  /* ate 0,4 ciclo para la ou para ca */
    r[0] = passeio(&s->rn[0], 2.0f * passo);
    r[1] = passeio(&s->rn[1], 2.0f * passo);
    r[1] = r[0] + (r[1] - r[0]) * 2.0f * s->width;

    centro = 2.5f + 22.5f * s->lag * s->lag;
    sw = vfx_minf(1000.0f * 0.06f * s->depth * s->depth / (sl * s->hz), 0.8f * s->depth * (centro - 1.2f));
    for (c = 0; c < 2; c++) {
        float p = 1.0f + s->ph + dr + (c ? s->width : 0.0f), q = p + 0.25f, v;
        q -= (float)(int)q;
        v = s->peso[SINE] * vfx_sin01(p) + s->peso[TRIANGLE] * (4.0f * vfx_absf(q - 0.5f) - 1.0f) * -1.0f + s->peso[RANDOM] * r[c];
        if (s->peso[TAPE] > 1e-4f)
            v += s->peso[TAPE] * (0.55f * vfx_sin01(p) + 0.3f * vfx_sin01(s->ph2 + (c ? s->width : 0.0f)) + 0.15f * vfx_sin01(s->ph3 + (c ? s->width : 0.0f)));
        v = (centro + sw * v) * 0.001f * s->rate;
        if (s->fresh) s->t[c] = s->d[c] = v;
        s->dt[c] = (v - s->t[c]) * inv;
        far = vfx_maxf(far, vfx_maxf(v, s->d[c]));
    }
    /* Butterworth de 4a ordem dividido: metade antes da linha, metade depois. BBD lento (Lag alto) e mais escuro */
    fc = 1800.0f * vfx_exp2f(3.2f * s->tone) / (1.0f + 1.2f * s->warm * s->lag);
    fc = vfx_minf(fc / s->rate, 0.45f);
    fc = vfx_sin01(0.5f * fc) / vfx_cos01(0.5f * fc);
    for (i = 0; i < 2; i++) {
        s->a1[i] = 1.0f / (1.0f + fc * (fc + (i ? 0.765367f : 1.847759f)));
        s->a2[i] = fc * s->a1[i];
        s->a3[i] = fc * s->a2[i];
    }
    s->drive = 0.02f + 1.1f * s->warm;
    s->bias = 0.15f * s->warm;
    s->off = vfx_softclip(s->bias);
    sl = 1e-3f;                                                                 /* ganho pequeno sinal = 1 */
    s->norm = 2.0f * sl / (vfx_softclip(s->bias + sl * s->drive) - vfx_softclip(s->bias - sl * s->drive));

    if ((float)s->valid > far + 400.0f) s->gate = vfx_minf(s->gate + 0.05f, 1.0f);
    sw = 0.25f * s->mix * s->gate;                                              /* mistura de potencia constante */
    s->dg = (vfx_cos01(sw) - s->g) * inv;
    s->dw = (vfx_sin01(sw) - s->w) * inv;
    s->fresh = 0;
    s->left = TICK;
}

static inline float lp2(struct state *s, int i, int c, float x)
{
    float *z = s->ic[i][c], v3 = x - z[1], v1 = s->a1[i] * z[0] + s->a2[i] * v3, v2 = z[1] + s->a2[i] * z[0] + s->a3[i] * v3;
    z[0] = 2.0f * v1 - z[0];
    z[1] = 2.0f * v2 - z[1];
    return v2;
}

static float le(const struct state *s, int c, float d)
{
    uint32_t n = (uint32_t)d;
    float p = (d - (float)n) * (float)FASES, y0 = 0.0f, y1 = 0.0f;
    int j, q = (int)p;
    const float *restrict x = s->line[c] + ((s->pos - n - TAPS / 2) & MASK), *restrict h = s->sinc + q * TAPS, *restrict h1 = h + TAPS;
    p -= (float)q;
    for (j = 0; j < TAPS; j++) {
        y0 += x[j] * h[j];
        y1 += x[j] * h1[j];
    }
    return y0 + p * (y1 - y0);
}

static void process(void *state, const struct vfx_io *io)
{
    struct state *s = state;
    uint32_t i;
    float sobe, desce, da, hpk;
    if (s->resting) {
        if (!io->enabled)
            return;                                     /* o sinal, intacto */
        wake(s);
    }
    sobe = 1.0f - vfx_pole(1.5f, s->rate);
    desce = 1.0f - vfx_pole(60.0f, s->rate);
    da = 1.0f - vfx_pole(1.2f, s->rate);                /* alisa o atraso: a afinacao nunca da degrau */
    hpk = VFX_TWO_PI * 8.0f / s->rate;
    if (!io->enabled) {                                 /* ultimo bloco: sai em rampa e descansa */
        s->dg = (1.0f - s->g) / (float)io->frames;
        s->dw = -s->w / (float)io->frames;
        s->dt[0] = s->dt[1] = 0.0f;
        s->resting = 1;
    }
    for (i = 0; i < io->frames; i++) {
        float *x = io->io + 2 * i, y[2], m, gc, ge;
        int c;
        if (io->enabled) {
            if (!s->left) control(s, io);
            s->left--;
        }
        s->g += s->dg;
        s->w += s->dw;
        /* G = 0,2 / (0,05 + nivel do que esta na linha), de 4 vezes para baixo; o expansor mede o mesmo sinal, atrasado, e desfaz */
        gc = 1.0f + s->warm * (0.2f / (0.05f + s->ec) - 1.0f);
        m = 0.0f;
        for (c = 0; c < 2; c++) {
            float v = lp2(s, 0, c, x[c]) * gc;
            v = (vfx_softclip(s->bias + v * s->drive) - s->off) * s->norm;
            s->line[c][s->pos] = s->line[c][s->pos + LEN] = v;
            m = vfx_maxf(m, vfx_absf(v));
        }
        s->ec += (m - s->ec) * (m > s->ec ? sobe : desce);
        if (s->valid < LEN) s->valid++;
        m = 0.0f;
        for (c = 0; c < 2; c++) {
            s->t[c] += s->dt[c];
            s->d[c] += (s->t[c] - s->d[c]) * da;
            y[c] = s->d[c] + (float)(TAPS + 2) < (float)s->valid ? le(s, c, s->d[c]) : 0.0f;
            m = vfx_maxf(m, vfx_absf(y[c]));
        }
        ge = 1.0f / (1.0f + s->warm * (0.2f / (0.05f + s->ee) - 1.0f));
        s->ee += (m - s->ee) * (m > s->ee ? sobe : desce);
        for (c = 0; c < 2; c++) {
            float v = lp2(s, 1, c, y[c] * ge);
            s->hp[c] += hpk * (v - s->hp[c]);
            x[c] = x[c] * s->g + (v - s->hp[c]) * s->w;
        }
        s->pos = (s->pos + 1u) & MASK;
    }
}

VFX_EFFECT = {
    VFX_HEADER,
    .name = "Jul1anna", .category = "Mod", .block = VFX_MOD,
    .params = params, .nparams = VFX_COUNT(params),
    .state_size = sizeof(struct state),
    .buffer_size = (4 * LEN + (FASES + 1) * TAPS) * sizeof(float),
    .init = init, .process = process,
};
