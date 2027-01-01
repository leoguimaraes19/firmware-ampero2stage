/* SPDX-License-Identifier: MIT */
/* Delay de seis modos, algoritmos proprios: Digital, Tape, Analog, Reverse, Ducking e Dual.
 * Uma linha estereo de 65536 quadros; leitura fracionaria com interpolacao linear.
 *  Digital : repeticoes limpas, com filtro de tom e um leve chorus (Mod).
 *  Tape    : wow e flutter (Mod), repeticoes que escurecem e saturam de leve.
 *  Analog  : estilo balde (BBD): escuro, modulacao lenta, repeticoes sem graves.
 *  Reverse : repeticoes tocadas de tras para frente (janelas de metade do tempo, sobrepostas).
 *  Ducking : como o Digital, mas as repeticoes abaixam enquanto voce toca (Mod = forca do efeito).
 *  Dual    : ping-pong com duas leituras, 1x o tempo na esquerda e 3/4 do tempo na direita. */
#include "vfx_effect.h"
#include "vfx_math.h"

#define LEN     65536u
#define MASK    (LEN - 1u)
#define MIN_MS  40
#define MAX_MS  1200
#define FLOOR   3.0e-5f                 /* cerca de -90 dB */

#ifdef VFX_SEM_TEXTO                    /* no pedal a tela tem os proprios textos; aqui so gastariam espaco */
#define TXT(t) 0
#else
#define TXT(t) t
#endif

static const struct vfx_param params[] = {
    { .name = TXT("Mix"),      .min = 0,      .max = 100,    .step = 1, .def = 35,  .unit = VFX_PERCENT },
    { .name = TXT("Time"),     .min = MIN_MS, .max = MAX_MS, .step = 1, .def = 380, .unit = VFX_MS,
      .flags = VFX_TEMPO_SYNCED, .sync_param = 6 },
    { .name = TXT("Feedback"), .min = 0,      .max = 100,    .step = 1, .def = 35,  .unit = VFX_PERCENT },
    { .name = TXT("Type"),     .min = 0,      .max = 5,      .step = 1, .def = 0,
      .options = TXT("Digital\0Tape\0Analog\0Reverse\0Ducking\0Dual\0") },
    { .name = TXT("Mod"),      .min = 0,      .max = 100,    .step = 1, .def = 30,  .unit = VFX_PERCENT },
    { .name = TXT("Tone"),     .min = 0,      .max = 100,    .step = 1, .def = 60,  .unit = VFX_PERCENT },
    /* Sync ligado: a tela mostra uma figura (1/4, 1/8D...) e o adaptador entrega o Time ja em ms, pelo BPM */
    { .name = TXT("Sync"),     .min = 0,      .max = 1,      .step = 1, .def = 0,
      .flags = VFX_SWITCH, .options = TXT("Off\0On\0") },
    { .name = TXT("Trail"),    .min = 0,      .max = 1,      .step = 1, .def = 1,
      .flags = VFX_SWITCH | VFX_TAIL_SWITCH, .options = TXT("Off\0On\0") },
};

struct state {
    float *line;                        /* quadros estereo intercalados */
    float rate, take, wet, td, env;     /* take/wet: ganho do que entra na linha e do que se ouve; td: tempo suavizado */
    float ph[4], lp[2], hp[2];          /* fases: wow, flutter, reverse, lenta */
    uint32_t pos, valid, quiet;
    uint8_t resting;
};

static int init(void *state, void *buffer, const struct vfx_env *env, const float *knobs)
{
    struct state *s = state;
    (void)knobs;
    if (env->buffer_bytes < LEN * 2 * sizeof(float))
        return 1;
    s->line = buffer;
    s->rate = env->rate;
    s->pos = s->valid = s->quiet = 0;
    s->take = s->wet = s->td = -1.0f;
    s->env = s->ph[0] = s->ph[1] = s->ph[2] = s->ph[3] = 0.0f;
    s->lp[0] = s->lp[1] = s->hp[0] = s->hp[1] = 0.0f;
    s->resting = 0;
    return 0;
}

/* leitura d quadros atras da posicao de escrita, canal c, com interpolacao linear; fora do que foi gravado: silencio */
static float tap(const struct state *s, float d, int c)
{
    if (d + 4.0f > (float)s->valid)
        return 0.0f;
    float p = (float)s->pos - d;
    if (p < 0.0f)
        p += (float)LEN;
    uint32_t i = (uint32_t)p;
    float f = p - (float)i, a = s->line[2 * (i & MASK) + c], b = s->line[2 * ((i + 1u) & MASK) + c];
    return a + f * (b - a);
}

static inline void advance(float *ph, float hz, float rate)
{
    *ph += hz / rate;
    if (*ph >= 1.0f) *ph -= 1.0f;
}

static void process(void *state, const struct vfx_io *io)
{
    struct state *s = state;
    if (!io->enabled && s->resting)
        return;                                         /* o sinal, intacto */
    s->resting = 0;
    const float rate = s->rate;
    const float mix = io->knobs[0] * 0.01f, fbg = io->knobs[2] * 0.0105f, mod = io->knobs[4] * 0.01f;
    const float tone = io->knobs[5] * 0.01f;
    const int type = (int)(io->knobs[3] + 0.5f), tail = io->knobs[7] >= 0.5f;
    const float target = vfx_clampf(io->knobs[1], MIN_MS, MAX_MS) * rate * 0.001f;
    static const float cutoff_scale[6] = { 1.0f, 0.55f, 0.3f, 0.8f, 1.0f, 0.9f };
    float w = 6.2832f * 600.0f * vfx_exp2f(tone * 4.5f) * cutoff_scale[type > 5 ? 0 : type] / rate;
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
                y[c] = w0 * tap(s, dmin + 2.0f * seg * s->ph[2], c) + (1.0f - w0) * tap(s, dmin + 2.0f * seg * p1, c);
        } else if (type == 5) {
            y[0] = tap(s, d, 0);
            y[1] = tap(s, 0.75f * d, 1);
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
        if (s->valid < LEN)
            s->valid++;
        s->pos = (s->pos + 1u) & MASK;
    }
    s->take = take_to;
    s->wet = wet_to;
    if (!io->enabled && (!tail || s->quiet >= LEN)) {   /* descansa: sem cauda, ja; com cauda, quando a linha silenciou */
        s->resting = 1;
        s->valid = 0;
        s->quiet = 0;
        s->take = s->wet = 0.0f;                        /* ao voltar, entra em fade */
        s->lp[0] = s->lp[1] = s->hp[0] = s->hp[1] = s->env = 0.0f;     /* nada do som antigo volta */
    }
}

VFX_EFFECT = {
    VFX_HEADER,
    .name = "Ecos", .category = "Delay", .block = VFX_DELAY,
    .params = params, .nparams = VFX_COUNT(params),
    .traits = VFX_HAS_TAIL,
    .state_size = sizeof(struct state),
    .buffer_size = LEN * 2 * sizeof(float),
    .init = init, .process = process,
};
