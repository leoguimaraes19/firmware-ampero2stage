/* SPDX-License-Identifier: MIT */
/* T1me+Sky: o delay de seis modos (delay6.c) seguido do reverb de seis modos (B1gSky.c), num efeito so.
 * As duas partes sao copias dos dois arquivos, sem mudar as contas: o som e igual ao dos dois blocos em serie (tools/sim/mede_timesky.py).
 * Os botoes sao 12, o maximo do pedal: o Mod vale para os dois e o Pre Delay do reverb fica fixo em 20 ms.
 * Mesma ordem de botoes do bloco T1me+Sky da v30. */
#include "vfx_effect.h"
#include "vfx_math.h"

#ifdef VFX_SEM_TEXTO
#define TXT(t) 0
#else
#define TXT(t) t
#endif

#define MIN_MS    40
#define MAX_MS    1200
#define PRE_DELAY 20.0f

enum { DLY_MIX, TIME, FEEDBACK, DLY_TYPE, DLY_TONE, MOD, REV_TYPE, REV_MIX, DECAY, REV_TONE, SYNC, TRAIL };

static const struct vfx_param params[] = {
    { .name = TXT("Dly Mix"),  .min = 0,      .max = 100,    .step = 1, .def = 35,  .unit = VFX_PERCENT },
    { .name = TXT("Time"),     .min = MIN_MS, .max = MAX_MS, .step = 1, .def = 380, .unit = VFX_MS,
      .flags = VFX_TEMPO_SYNCED, .sync_param = SYNC },
    { .name = TXT("Feedback"), .min = 0,      .max = 100,    .step = 1, .def = 35,  .unit = VFX_PERCENT },
    { .name = TXT("Dly Type"), .min = 0,      .max = 5,      .step = 1, .def = 0,
      .options = TXT("Digital\0Tape\0Analog\0Reverse\0Ducking\0Dual\0") },
    { .name = TXT("Dly Tone"), .min = 0,      .max = 100,    .step = 1, .def = 60,  .unit = VFX_PERCENT },
    { .name = TXT("Mod"),      .min = 0,      .max = 100,    .step = 1, .def = 30,  .unit = VFX_PERCENT },
    { .name = TXT("Rev Type"), .min = 0,      .max = 5,      .step = 1, .def = 2,
      .options = TXT("Room\0Spring\0Hall\0Bloom\0Cloud\0Shimmer\0") },
    { .name = TXT("Rev Mix"),  .min = 0,      .max = 100,    .step = 1, .def = 25,  .unit = VFX_PERCENT },
    { .name = TXT("Decay"),    .min = 0,      .max = 100,    .step = 1, .def = 50,  .unit = VFX_PERCENT },
    { .name = TXT("Rev Tone"), .min = 0,      .max = 100,    .step = 1, .def = 60,  .unit = VFX_PERCENT },
    { .name = TXT("Sync"),     .min = 0,      .max = 1,      .step = 1, .def = 0,
      .flags = VFX_SWITCH, .options = TXT("Off\0On\0") },
    { .name = TXT("Trail"),    .min = 0,      .max = 1,      .step = 1, .def = 1,
      .flags = VFX_SWITCH | VFX_TAIL_SWITCH, .options = TXT("Off\0On\0") },
};

/* ---------------------------------------------------------------- delay (delay6.c) */
#define DLEN    65536u
#define DMASK   (DLEN - 1u)
#define FLOOR   3.0e-5f                 /* cerca de -90 dB */

struct delay {
    float *line;                        /* quadros estereo intercalados */
    float rate, take, wet, td, env;     /* take/wet: ganho do que entra na linha e do que se ouve; td: tempo suavizado */
    float ph[4], lp[2], hp[2];          /* fases: wow, flutter, reverse, lenta */
    uint32_t pos, valid, quiet;
    uint8_t resting;
};

/* leitura d quadros atras da posicao de escrita, canal c, com interpolacao linear; fora do que foi gravado: silencio */
static float delay_tap(const struct delay *s, float d, int c)
{
    if (d + 4.0f > (float)s->valid)
        return 0.0f;
    float p = (float)s->pos - d;
    if (p < 0.0f)
        p += (float)DLEN;
    uint32_t i = (uint32_t)p;
    float f = p - (float)i, a = s->line[2 * (i & DMASK) + c], b = s->line[2 * ((i + 1u) & DMASK) + c];
    return a + f * (b - a);
}

static inline void advance(float *ph, float hz, float rate)
{
    *ph += hz / rate;
    if (*ph >= 1.0f) *ph -= 1.0f;
}

static void delay_run(struct delay *s, const struct vfx_io *io)
{
    if (!io->enabled && s->resting)
        return;                                         /* o sinal, intacto */
    s->resting = 0;
    const float rate = s->rate;
    const float mix = io->knobs[DLY_MIX] * 0.01f, fbg = io->knobs[FEEDBACK] * 0.0105f, mod = io->knobs[MOD] * 0.01f;
    const float tone = io->knobs[DLY_TONE] * 0.01f;
    const int type = (int)(io->knobs[DLY_TYPE] + 0.5f), tail = io->knobs[TRAIL] >= 0.5f;
    const float target = vfx_clampf(io->knobs[TIME], MIN_MS, MAX_MS) * rate * 0.001f;
    static const float cutoff_scale[6] = { 1.0f, 0.55f, 0.3f, 0.8f, 1.0f, 0.9f };
    float w = 6.2832f * 600.0f * vfx_exp2f(tone * 4.5f) * cutoff_scale[type] / rate;
    const float a = vfx_minf(w / (1.0f + w), 0.9f), hpk = 565.5f / rate;
    const float slew = vfx_pole(25.0f, rate), att = vfx_pole(4.0f, rate), rel = vfx_pole(220.0f, rate);
    const float slow_hz = type == 2 ? 0.4f : type == 5 ? 0.8f : 1.3f;
    const float dmin = 0.003f * rate;

    float take_to = io->enabled ? 1.0f : 0.0f, wet_to = io->enabled || tail ? 1.0f : 0.0f;
    if (s->take < 0.0f) {                               /* primeiro bloco: nada de onde partir */
        s->take = take_to;
        s->wet = wet_to;
        s->td = target;
    }
    float take = s->take, wet = s->wet;
    const float ts = (take_to - take) / (float)io->frames, ws = (wet_to - wet) / (float)io->frames;

    for (uint32_t i = 0; i < io->frames; i++) {
        float in[2] = { io->io[2 * i], io->io[2 * i + 1] }, y[2], v[2];
        take += ts;
        wet += ws;
        s->td = target + (s->td - target) * slew;
        advance(&s->ph[0], 0.55f, rate);
        advance(&s->ph[1], 6.5f, rate);
        advance(&s->ph[3], slow_hz, rate);

        float m = 0.0f;                                 /* modulacao do tempo, em quadros */
        if (type == 1)
            m = mod * rate * (0.0005f * vfx_sin01(s->ph[0]) + 0.00008f * vfx_sin01(s->ph[1]));
        else if (type == 0 || type == 2 || type == 5)
            m = mod * rate * (type == 2 ? 0.0009f : type == 0 ? 0.0006f : 0.0004f) * vfx_sin01(s->ph[3]);
        float d = s->td + m;

        if (type == 3) {                                /* duas cabecas de leitura que andam de tras para frente */
            float seg = 0.5f * s->td;
            s->ph[2] += 1.0f / seg;
            if (s->ph[2] >= 1.0f) s->ph[2] -= 1.0f;
            float p1 = s->ph[2] + 0.5f, w0 = vfx_sin01(0.5f * s->ph[2]);
            if (p1 >= 1.0f) p1 -= 1.0f;
            w0 *= w0;
            for (int c = 0; c < 2; c++)
                y[c] = w0 * delay_tap(s, dmin + 2.0f * seg * s->ph[2], c) + (1.0f - w0) * delay_tap(s, dmin + 2.0f * seg * p1, c);
        } else if (type == 5) {
            y[0] = delay_tap(s, d, 0);
            y[1] = delay_tap(s, 0.75f * d, 1);
        } else {
            y[0] = delay_tap(s, d, 0);
            y[1] = delay_tap(s, d, 1);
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
        if (type == 5) {                                /* ping-pong: a entrada vai so para a esquerda */
            v[0] = 0.5f * (in[0] + in[1]) * take + fb[1];
            v[1] = fb[0];
        } else {
            v[0] = in[0] * take + fb[0];
            v[1] = in[1] * take + fb[1];
        }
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
            io->io[2 * i + c] = in[c] + y[c] * duck * mix * wet;
        }
        s->quiet = loud ? 0 : s->quiet + 1;
        if (s->valid < DLEN)
            s->valid++;
        s->pos = (s->pos + 1u) & DMASK;
    }
    s->take = take_to;
    s->wet = wet_to;
    if (!io->enabled && (!tail || s->quiet >= DLEN)) {   /* descansa: sem cauda, ja; com cauda, quando a linha silenciou */
        s->resting = 1;
        s->valid = 0;
        s->quiet = 0;
        s->take = s->wet = 0.0f;                        /* ao voltar, entra em fade */
        s->lp[0] = s->lp[1] = s->hp[0] = s->hp[1] = s->env = 0.0f;     /* nada do som antigo volta */
    }
}

/* ---------------------------------------------------------------- reverb (B1gSky.c) */
#define RLEN     8192               /* amostras por linha */
#define RMASK    (RLEN - 1)
#define LINES    11                 /* 0..1 pre (linha dupla), 2..5 difusores, 6..9 rede, 10 oitava */
#define RPREMASK (2 * RLEN - 1)
#define SPRING   24                 /* estagios dispersivos */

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

struct reverb {
    float *buf;
    float k;                        /* rate / 44100 */
    float on;
    float lp[4], fb[4];
    float lfo;                      /* fase da modulacao, 0..1 */
    float z[SPRING];
    float shift;                    /* fase do deslocador de oitava, em amostras */
    uint32_t p;
};

/* atraso de n amostras na linha l */
static inline float reverb_tap(const struct reverb *s, int l, uint32_t n)
{
    return s->buf[l * RLEN + ((s->p - n) & RMASK)];
}

static inline void reverb_put(struct reverb *s, int l, float v)
{
    s->buf[l * RLEN + (s->p & RMASK)] = v;
}

static void reverb_run(struct reverb *s, const struct vfx_io *io)
{
    int type = (int)(io->knobs[REV_TYPE] + 0.5f);
    const struct mode *m = &modes[type];
    float mix = io->knobs[REV_MIX] * 0.01f, decay = io->knobs[DECAY] * 0.01f;
    float damp = 0.08f + 0.9f * io->knobs[REV_TONE] * 0.01f;          /* coeficiente do passa-baixa */
    float depth = io->knobs[MOD] * 0.16f;                        /* ate 16 amostras */
    uint32_t pre = 1u + (uint32_t)(PRE_DELAY * 44.1f * s->k);
    int trail = io->knobs[TRAIL] >= 0.5f;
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
        s->buf[s->p & RPREMASK] = on * 0.5f * (l + r);       /* desligado: nada novo entra na cauda */
        float x = s->buf[(s->p - pre) & RPREMASK];
        if (type == 1)
            for (int j = 0; j < SPRING; j++) {      /* dispersao: o "boing" da mola */
                float y = s->z[j] - 0.65f * x;
                s->z[j] = x + 0.65f * y;
                x = y;
            }
        for (int j = 0; j < 4; j++) {
            float d = reverb_tap(s, 2 + j, n[j]), v = x - m->g * d;
            reverb_put(s, 2 + j, v);
            x = d + m->g * v;
        }
        float a[4];
        s->lfo += 0.7f / 44100.0f / s->k;
        if (s->lfo >= 1.0f) s->lfo -= 1.0f;
        float mod = depth * vfx_absf(2.0f * s->lfo - 1.0f);
        for (int j = 0; j < 4; j++) {
            float at = j & 1 ? mod : depth - mod;           /* leitura fracionaria que vai e volta */
            uint32_t whole = (uint32_t)at;
            float d0 = reverb_tap(s, 6 + j, n[4 + j] - whole), d1 = reverb_tap(s, 6 + j, n[4 + j] - whole - 1u);
            s->lp[j] += damp * (d0 + (at - (float)whole) * (d1 - d0) - s->lp[j]);
            a[j] = s->lp[j] * g[j];
        }
        float u = a[0] + a[1], v = a[0] - a[1], y = a[2] + a[3], z = a[2] - a[3];
        s->fb[0] = 0.5f * (u + y);
        s->fb[1] = 0.5f * (v + z);
        s->fb[2] = 0.5f * (u - y);
        s->fb[3] = 0.5f * (v - z);
        if (type == 5) {                            /* uma oitava acima: duas leituras que se revezam */
            reverb_put(s, 10, s->fb[0]);
            s->shift += 1.0f;
            if (s->shift >= 2048.0f) s->shift -= 2048.0f;
            float o = 0.0f, ph = s->shift;
            for (int j = 0; j < 2; j++) {
                float w = 1.0f - vfx_absf(ph - 1024.0f) * (1.0f / 1024.0f);
                o += w * reverb_tap(s, 10, 2048u - (uint32_t)ph);
                ph += ph < 1024.0f ? 1024.0f : -1024.0f;
            }
            s->fb[0] += 0.45f * (o - s->fb[0]);
        }
        for (int j = 0; j < 4; j++)
            reverb_put(s, 6 + j, vfx_clampf((j & 1 ? -x : x) * 0.5f + s->fb[j], -4.0f, 4.0f));
        s->p++;

        float wl = a[0] + a[2], wr = a[1] + a[3], wet = trail ? mix : on * mix, dry = 0.5f * on * mix;
        io->io[2 * i] = l + wet * wl - dry * l;
        io->io[2 * i + 1] = r + wet * wr - dry * r;
    }
    s->on = to;
}

/* ---------------------------------------------------------------- os dois em serie */
struct state { struct delay d; struct reverb r; };
#define DELAY_BYTES  (DLEN * 2 * sizeof(float))
#define REVERB_BYTES (LINES * RLEN * sizeof(float))

static int init(void *state, void *buffer, const struct vfx_env *env, const float *knobs)
{
    struct state *s = state;
    float *w = state;
    (void)knobs;
    if (env->buffer_bytes < DELAY_BYTES + REVERB_BYTES)
        return 1;
    for (uint32_t i = 0; i < sizeof *s / 4; i++) w[i] = 0.0f;
    s->d.line = buffer;
    s->d.rate = env->rate;
    s->d.take = s->d.wet = s->d.td = -1.0f;
    s->r.buf = s->d.line + DLEN * 2;
    s->r.k = env->rate / 44100.0f;
    for (uint32_t i = 0; i < LINES * RLEN; i++) s->r.buf[i] = 0.0f;
    return 0;
}

static void process(void *state, const struct vfx_io *io)
{
    struct state *s = state;
    delay_run(&s->d, io);
    reverb_run(&s->r, io);
}

VFX_EFFECT = {
    VFX_HEADER,
    .name = "T1me+Sky", .category = "Delay", .block = VFX_DELAY,
    .params = params, .nparams = VFX_COUNT(params),
    .traits = VFX_HAS_TAIL,
    .state_size = sizeof(struct state),
    .buffer_size = DELAY_BYTES + REVERB_BYTES,
    .init = init, .process = process,
};
