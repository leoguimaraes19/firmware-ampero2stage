/* SPDX-License-Identifier: MIT */
/* Reverb de seis modos: Room, Spring, Hall, Bloom, Cloud, Shimmer. Algoritmos proprios e compactos:
 * pre-atraso -> 4 passa-tudos em serie -> rede de 4 linhas realimentadas (matriz de Hadamard) com abafamento.
 * Spring acrescenta uma cadeia dispersiva; Shimmer realimenta a cauda uma oitava acima. */
#include "vfx_effect.h"
#include "vfx_math.h"

#define LEN     8192                /* amostras por linha (170 ms a 48 kHz) */
#define MASK    (LEN - 1)
#define LINES   11                  /* 0..1 pre (linha dupla), 2..5 difusores, 6..9 rede, 10 oitava */
#define PREMASK (2 * LEN - 1)
#define SPRING  24                  /* estagios dispersivos */

static const struct vfx_param params[] = {
    { .name = "Mix",       .min = 0, .max = 100, .step = 1, .def = 25, .unit = VFX_PERCENT },
    { .name = "Pre Delay", .min = 0, .max = 300, .step = 1, .def = 20, .unit = VFX_MS },
    { .name = "Decay",     .min = 0, .max = 100, .step = 1, .def = 50, .unit = VFX_PERCENT },
    { .name = "Type",      .min = 0, .max = 5,   .step = 1, .def = 2,  .options = "Room\0Spring\0Hall\0Bloom\0Cloud\0Shimmer\0" },
    { .name = "Tone",      .min = 0, .max = 100, .step = 1, .def = 60, .unit = VFX_PERCENT },
    { .name = "Mod",       .min = 0, .max = 100, .step = 1, .def = 30, .unit = VFX_PERCENT },
    { .name = "Trail",     .min = 0, .max = 1,   .step = 1, .def = 1,  .flags = VFX_SWITCH | VFX_TAIL_SWITCH },
};

struct mode {
    short ap[4], line[4];           /* amostras a 44100 Hz */
    float g, t60min, t60max;        /* difusao; faixa do decaimento em segundos */
};

static const struct mode modes[6] = {
    /* room    */ { {  113,  162,  241,  399 }, {  743,  877, 1013, 1151 }, 0.50f, 0.20f,  2.0f },
    /* spring  */ { {   61,   97,  151,  211 }, { 1301, 1553, 1747, 1999 }, 0.60f, 0.60f,  3.5f },
    /* hall    */ { {  142,  379,  557,  887 }, { 2477, 2971, 3469, 3907 }, 0.62f, 1.00f,  8.0f },
    /* bloom   */ { {  911, 1693, 2887, 4099 }, { 2203, 2767, 3319, 3793 }, 0.72f, 1.50f, 10.0f },
    /* cloud   */ { {  661, 1319, 2203, 3371 }, { 4231, 5003, 5839, 6673 }, 0.70f, 3.00f, 20.0f },
    /* shimmer */ { {  223,  443,  883, 1327 }, { 2801, 3323, 3911, 4513 }, 0.65f, 2.00f, 12.0f },
};

struct state {
    float *buf;
    float k;                        /* rate / 44100 */
    float on;
    float lp[4], fb[4];
    float lfo;                      /* fase da modulacao, 0..1 */
    float z[SPRING];
    float shift;                    /* fase do deslocador de oitava, em amostras */
    uint32_t p;
};

static int init(void *state, void *buffer, const struct vfx_env *env, const float *knobs)
{
    struct state *s = state;
    float *w = state;
    for (uint32_t i = 0; i < sizeof *s / 4; i++) w[i] = 0.0f;
    s->buf = buffer;
    s->k = env->rate / 44100.0f;
    for (uint32_t i = 0; i < LINES * LEN; i++) s->buf[i] = 0.0f;
    return 0;
}

/* atraso de n amostras na linha l */
static inline float tap(const struct state *s, int l, uint32_t n)
{
    return s->buf[l * LEN + ((s->p - n) & MASK)];
}

static inline void put(struct state *s, int l, float v)
{
    s->buf[l * LEN + (s->p & MASK)] = v;
}

static void process(void *state, const struct vfx_io *io)
{
    struct state *s = state;
    int type = (int)(vfx_clampf(io->knobs[3], 0.0f, 5.0f) + 0.5f);
    const struct mode *m = &modes[type];
    float mix = io->knobs[0] * 0.01f, decay = io->knobs[2] * 0.01f;
    float damp = 0.08f + 0.9f * io->knobs[4] * 0.01f;          /* coeficiente do passa-baixa */
    float depth = io->knobs[5] * 0.16f;                        /* ate 16 amostras */
    uint32_t pre = 1u + (uint32_t)(vfx_clampf(io->knobs[1], 0.0f, 300.0f) * 44.1f * s->k);
    int trail = io->knobs[6] >= 0.5f;
    float t60 = m->t60min + (m->t60max - m->t60min) * decay * decay;
    uint32_t n[8];
    float g[4];
    for (int i = 0; i < 4; i++) {
        n[i] = (uint32_t)((float)m->ap[i] * s->k);
        n[4 + i] = (uint32_t)((float)m->line[i] * s->k);
        g[i] = vfx_exp2f(-9.966f * (float)m->line[i] / (44100.0f * t60));   /* -60 dB em t60 */
    }
    float to = io->enabled ? 1.0f : 0.0f, step = (to - s->on) / (float)io->frames, on = s->on;

    for (uint32_t i = 0; i < io->frames; i++) {
        float l = io->io[2 * i], r = io->io[2 * i + 1];
        on += step;
        s->buf[s->p & PREMASK] = on * 0.5f * (l + r);       /* desligado: nada novo entra na cauda */
        float x = s->buf[(s->p - pre) & PREMASK];
        if (type == 1)
            for (int j = 0; j < SPRING; j++) {      /* dispersao: o "boing" da mola */
                float y = s->z[j] - 0.65f * x;
                s->z[j] = x + 0.65f * y;
                x = y;
            }
        for (int j = 0; j < 4; j++) {
            float d = tap(s, 2 + j, n[j]), v = x - m->g * d;
            put(s, 2 + j, v);
            x = d + m->g * v;
        }
        float a[4];
        s->lfo += 0.7f / 44100.0f / s->k;
        if (s->lfo >= 1.0f) s->lfo -= 1.0f;
        float mod = depth * vfx_absf(2.0f * s->lfo - 1.0f);
        for (int j = 0; j < 4; j++) {
            float at = j & 1 ? mod : depth - mod;           /* leitura fracionaria que vai e volta */
            uint32_t whole = (uint32_t)at;
            float d0 = tap(s, 6 + j, n[4 + j] - whole), d1 = tap(s, 6 + j, n[4 + j] - whole - 1u);
            s->lp[j] += damp * (d0 + (at - (float)whole) * (d1 - d0) - s->lp[j]);
            a[j] = s->lp[j] * g[j];
        }
        float u = a[0] + a[1], v = a[0] - a[1], y = a[2] + a[3], z = a[2] - a[3];
        s->fb[0] = 0.5f * (u + y);
        s->fb[1] = 0.5f * (v + z);
        s->fb[2] = 0.5f * (u - y);
        s->fb[3] = 0.5f * (v - z);
        if (type == 5) {                            /* uma oitava acima: duas leituras que se revezam */
            put(s, 10, s->fb[0]);
            s->shift += 1.0f;
            if (s->shift >= 2048.0f) s->shift -= 2048.0f;
            float o = 0.0f, ph = s->shift;
            for (int j = 0; j < 2; j++) {
                float w = 1.0f - vfx_absf(ph - 1024.0f) * (1.0f / 1024.0f);
                o += w * tap(s, 10, 2048u - (uint32_t)ph);
                ph += ph < 1024.0f ? 1024.0f : -1024.0f;
            }
            s->fb[0] += 0.45f * (o - s->fb[0]);
        }
        for (int j = 0; j < 4; j++)
            put(s, 6 + j, vfx_clampf((j & 1 ? -x : x) * 0.5f + s->fb[j], -4.0f, 4.0f));
        s->p++;

        float wl = a[0] + a[2], wr = a[1] + a[3], wet = trail ? mix : on * mix, dry = 0.5f * on * mix;
        io->io[2 * i] = l + wet * wl - dry * l;
        io->io[2 * i + 1] = r + wet * wr - dry * r;
    }
    s->on = to;
}

VFX_EFFECT = {
    VFX_HEADER,
    .name = "Ambientes", .category = "Reverb", .block = VFX_REVERB,
    .params = params, .nparams = VFX_COUNT(params),
    .traits = VFX_HAS_TAIL,
    .state_size = sizeof(struct state),
    .buffer_size = LINES * LEN * sizeof(float),
    .init = init, .process = process,
};
