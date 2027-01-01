/* SPDX-License-Identifier: MIT */
/* Dois delays independentes em paralelo, A e B: cada um com tipo, tempo, Sync, mistura e repeticoes proprios.
 * As contas de cada um sao as de delay6.c (Digital, Tape, Analog, Reverse, Ducking); Tone e Mod valem para os dois.
 * Ordem dos botoes: na tela, A fica na metade esquerda e B na direita; as chaves Sync ficam na linha de cima (toque da v29). */
#include "vfx_effect.h"
#include "vfx_math.h"

#define LEN     55296u                  /* 1,25 s: o tempo maximo e a folga da modulacao */
#define PARTE   32u
#define MIN_MS  40
#define MAX_MS  1200
#define FLOOR   3.0e-5f                 /* cerca de -90 dB */

#ifdef VFX_SEM_TEXTO                    /* no pedal a tela tem os proprios textos; aqui so gastariam espaco */
#define TXT(t) 0
#else
#define TXT(t) t
#endif

#define TIPOS "Digital\0Tape\0Analog\0Reverse\0Ducking\0"
static const struct vfx_param params[] = {
    { .name = TXT("Type A"), .min = 0,      .max = 4,      .step = 1, .def = 0, .options = TXT(TIPOS) },
    { .name = TXT("Time A"), .min = MIN_MS, .max = MAX_MS, .step = 1, .def = 500, .unit = VFX_MS,
      .flags = VFX_TEMPO_SYNCED, .sync_param = 2 },
    { .name = TXT("Sync A"), .min = 0,      .max = 1,      .step = 1, .def = 0,
      .flags = VFX_SWITCH, .options = TXT("Off\0On\0") },
    { .name = TXT("Type B"), .min = 0,      .max = 4,      .step = 1, .def = 1, .options = TXT(TIPOS) },
    { .name = TXT("Time B"), .min = MIN_MS, .max = MAX_MS, .step = 1, .def = 375, .unit = VFX_MS,
      .flags = VFX_TEMPO_SYNCED, .sync_param = 5 },
    { .name = TXT("Sync B"), .min = 0,      .max = 1,      .step = 1, .def = 0,
      .flags = VFX_SWITCH, .options = TXT("Off\0On\0") },
    { .name = TXT("Mix A"), .min = 0, .max = 100, .step = 1, .def = 35, .unit = VFX_PERCENT },
    { .name = TXT("Fbk A"), .min = 0, .max = 100, .step = 1, .def = 30, .unit = VFX_PERCENT },
    { .name = TXT("Tone"), .min = 0, .max = 100, .step = 1, .def = 60, .unit = VFX_PERCENT },
    { .name = TXT("Mix B"), .min = 0, .max = 100, .step = 1, .def = 30, .unit = VFX_PERCENT },
    { .name = TXT("Fbk B"), .min = 0, .max = 100, .step = 1, .def = 30, .unit = VFX_PERCENT },
    { .name = TXT("Mod"), .min = 0, .max = 100, .step = 1, .def = 30, .unit = VFX_PERCENT },
};

struct voz {
    float *line;                        /* quadros estereo intercalados */
    float rate, take, td, env;          /* take: ganho do que entra na linha; td: tempo suavizado */
    float ph[4], lp[2], hp[2];          /* fases: wow, flutter, reverse, lenta */
    uint32_t pos, valid, quiet;
    uint8_t resting;
};
struct state { struct voz v[2]; };

static int init(void *state, void *buffer, const struct vfx_env *env, const float *knobs)
{
    struct state *st = state;
    (void)knobs;
    if (env->buffer_bytes < 2 * LEN * 2 * sizeof(float))
        return 1;
    for (int k = 0; k < 2; k++) {
        struct voz *s = &st->v[k];
        s->line = (float *)buffer + k * 2 * LEN;
        s->rate = env->rate;
        s->pos = s->valid = s->quiet = 0;
        s->take = s->td = -1.0f;
        s->env = s->ph[0] = s->ph[1] = s->ph[2] = s->ph[3] = 0.0f;
        s->lp[0] = s->lp[1] = s->hp[0] = s->hp[1] = 0.0f;
        s->resting = 0;
    }
    return 0;
}

/* leitura d quadros atras da posicao de escrita, canal c, com interpolacao linear; fora do que foi gravado: silencio */
static float tap(const struct voz *s, float d, int c)
{
    if (d + 4.0f > (float)s->valid)
        return 0.0f;
    float p = (float)s->pos - d;
    if (p < 0.0f)
        p += (float)LEN;
    uint32_t i = (uint32_t)p;
    float f = p - (float)i, a, b;
    if (i >= LEN) i -= LEN;
    a = s->line[2 * i + c];
    b = s->line[2 * (i + 1u < LEN ? i + 1u : 0u) + c];
    return a + f * (b - a);
}

static inline void advance(float *ph, float hz, float rate)
{
    *ph += hz / rate;
    if (*ph >= 1.0f) *ph -= 1.0f;
}

/* soma em out as repeticoes de um delay; k: seus botoes (tipo, tempo), mix e repeticoes ja em 0..1 */
static void voz(struct voz *s, const float *ent, float *out, uint32_t frames, int enabled,
                const float *k, float mix, float fbg, float tone, float mod)
{
    if (!enabled && s->resting)
        return;                                         /* o sinal, intacto */
    s->resting = 0;
    const float rate = s->rate;
    const int type = (int)(k[0] + 0.5f);
    const float target = vfx_clampf(k[1], MIN_MS, MAX_MS) * rate * 0.001f;
    static const float cutoff_scale[5] = { 1.0f, 0.55f, 0.3f, 0.8f, 1.0f };
    float w = 6.2832f * 600.0f * vfx_exp2f(tone * 4.5f) * cutoff_scale[type] / rate;
    const float a = vfx_minf(w / (1.0f + w), 0.9f), hpk = 565.5f / rate;
    const float slew = vfx_pole(25.0f, rate), att = vfx_pole(4.0f, rate), rel = vfx_pole(220.0f, rate);
    const float slow_hz = type == 2 ? 0.4f : 1.3f;
    const float dmin = 0.003f * rate;

    float take_to = enabled ? 1.0f : 0.0f;
    if (s->take < 0.0f) {                               /* primeiro bloco: nada de onde partir */
        s->take = take_to;
        s->td = target;
    }
    float take = s->take;
    const float ts = (take_to - take) / (float)frames;

    for (uint32_t i = 0; i < frames; i++) {
        float in[2] = { ent[2 * i], ent[2 * i + 1] }, y[2], v[2];
        take += ts;
        s->td = target + (s->td - target) * slew;
        advance(&s->ph[0], 0.55f, rate);
        advance(&s->ph[1], 6.5f, rate);
        advance(&s->ph[3], slow_hz, rate);

        float m = 0.0f;                                 /* modulacao do tempo, em quadros */
        if (type == 1)
            m = mod * rate * (0.0005f * vfx_sin01(s->ph[0]) + 0.00008f * vfx_sin01(s->ph[1]));
        else if (type == 0 || type == 2)
            m = mod * rate * (type == 2 ? 0.0009f : 0.0006f) * vfx_sin01(s->ph[3]);
        float d = s->td + m;

        if (type == 3) {                                /* duas cabecas de leitura que andam de tras para frente */
            float seg = 0.5f * s->td;
            s->ph[2] += 1.0f / seg;
            if (s->ph[2] >= 1.0f) s->ph[2] -= 1.0f;
            float p1 = s->ph[2] + 0.5f, w0 = vfx_sin01(0.5f * s->ph[2]);
            if (p1 >= 1.0f) p1 -= 1.0f;
            w0 *= w0;
            for (int c = 0; c < 2; c++)
                y[c] = w0 * tap(s, dmin + 2.0f * seg * s->ph[2], c) + (1.0f - w0) * tap(s, dmin + 2.0f * seg * p1, c);
        } else {
            y[0] = tap(s, d, 0);
            y[1] = tap(s, d, 1);
        }
        for (int c = 0; c < 2; c++) {                   /* tom, e o carater de cada modo */
            s->lp[c] += a * (y[c] - s->lp[c]);
            float f = s->lp[c];
            if (type == 1 || type == 2) {               /* sem graves nas repeticoes */
                s->hp[c] += hpk * (f - s->hp[c]);
                f -= s->hp[c];
            }
            if (type == 1)
                f = vfx_softclip(f * 1.8f) * (1.0f / 1.8f);
            else if (type == 2)
                f = vfx_softclip(f * 1.3f) * (1.0f / 1.3f);
            y[c] = f;
        }
        float fb[2] = { vfx_clampf(y[0] * fbg, -1.0f, 1.0f), vfx_clampf(y[1] * fbg, -1.0f, 1.0f) };
        v[0] = in[0] * take + fb[0];
        v[1] = in[1] * take + fb[1];
        float duck = 1.0f;
        if (type == 4) {                                /* a repeticao abaixa enquanto a guitarra toca */
            float x = vfx_maxf(vfx_absf(in[0]), vfx_absf(in[1]));
            s->env = x + (s->env - x) * (x > s->env ? att : rel);
            duck = 1.0f - (0.5f + 0.5f * mod) * vfx_minf(s->env * 8.0f, 1.0f);
        }
        int loud = 0;
        for (int c = 0; c < 2; c++) {
            s->line[2 * s->pos + c] = v[c];
            loud |= vfx_absf(v[c]) >= FLOOR;
            out[2 * i + c] += y[c] * duck * mix;
        }
        s->quiet = loud ? 0 : s->quiet + 1;
        if (s->valid < LEN)
            s->valid++;
        s->pos = s->pos + 1u < LEN ? s->pos + 1u : 0u;
    }
    s->take = take_to;
    if (!enabled && s->quiet >= LEN) {                  /* descansa quando a linha silenciou */
        s->resting = 1;
        s->valid = 0;
        s->quiet = 0;
        s->take = 0.0f;                  /* ao voltar, entra em fade */
        s->lp[0] = s->lp[1] = s->hp[0] = s->hp[1] = s->env = 0.0f;     /* nada do som antigo volta */
    }
}

static void process(void *state, const struct vfx_io *io)
{
    struct state *st = state;
    const float *k = io->knobs;
    float ent[2 * PARTE];
    for (uint32_t i = 0; i < io->frames;) {
        uint32_t n = io->frames - i;
        float *x = io->io + 2 * i;
        if (n > PARTE) n = PARTE;
        for (uint32_t j = 0; j < 2 * n; j++) ent[j] = x[j];
        for (int v = 0; v < 2; v++)
            voz(&st->v[v], ent, x, n, io->enabled, k + 3 * v, k[6 + 3 * v] * 0.01f, k[7 + 3 * v] * 0.0105f, k[8] * 0.01f, k[11] * 0.01f);
        i += n;
    }
}

VFX_EFFECT = {
    VFX_HEADER,
    .name = "T1meL1ne Dual", .category = "Delay", .block = VFX_DELAY,
    .params = params, .nparams = VFX_COUNT(params),
    .traits = VFX_HAS_TAIL,
    .state_size = sizeof(struct state),
    .buffer_size = 2 * LEN * 2 * sizeof(float),
    .init = init, .process = process,
};
