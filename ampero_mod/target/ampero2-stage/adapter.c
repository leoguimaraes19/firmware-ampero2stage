/* VFX adapter for the Ampero II Stage module ABI observed in the simulator (docs/firmware-map.md, 2a).
 * EXPERIMENTAL: not run on the device. Descriptor as captured from the factory block loop in the simulator:
 * [0] audio (32 interleaved stereo frames, in place), [3] sample rate, [4] parameters. The parameters of drive modules are
 * floats 0..100 (read statically in Tube Clipper's process); they are mapped linearly onto the effect's own ranges.
 * [5] low half is on/off (seen in the simulator); the effect itself must pass the signal when it is 0. */
#include <stdlib.h>
#include "vfx_effect.h"

#define AMPERO_FRAMES 32        /* position buffers are 32 stereo frames */

/* Inside a patched firmware there is no C library of our own: use the factory's allocator. */
#ifdef AMPERO_MALLOC
#define malloc(n) (((void *(*)(unsigned int))AMPERO_MALLOC)(n))
#define free(p)   (((void (*)(void *))AMPERO_FREE)(p))
#endif

struct inst { void *state, *buffer; };

int vfx_create(void **out, const void *config)
{
    const struct vfx_effect *d = &VFX_DESCRIPTOR;
    float knobs[VFX_MAX_PARAMS];
    struct vfx_env env;
    struct inst *p = malloc(sizeof *p);
    int i;
    (void)config;
    if (!p) return 0;
    p->state = malloc(d->state_size);
    p->buffer = d->buffer_size ? malloc(d->buffer_size) : NULL;
    for (i = 0; i < d->nparams; i++) knobs[i] = d->params[i].def;
    env.api = VFX_API;
    env.rate = 44100.0f;
    env.max_frames = AMPERO_FRAMES;
    env.buffer_bytes = d->buffer_size;
    if (!p->state || (d->buffer_size && !p->buffer) || d->init(p->state, p->buffer, &env, knobs)) {
        free(p->buffer); free(p->state); free(p);
        return 0;
    }
    *out = p;
    return 1;
}

void vfx_destroy(void *instance)
{
    struct inst *p = instance;
    free(p->buffer); free(p->state); free(p);
}

#ifdef AMPERO_SYNC      /* index of the time parameter; AMPERO_SYNC_SWITCH: index of its switch */
/* With Sync on, the MCU sends the index of the note shown on the screen (0 = 1/1, 1/2, 1/2D, 1/2T, 1/4 ... 10 = 1/16) in place
 * of the time. Here in twelfths of a beat. Checked on the factory Ping-Pong in the simulator, both cores. */
static const unsigned char note12[16] = { 48, 24, 36, 16, 12, 18, 8, 6, 9, 4, 3, 3, 3, 3, 3, 3 };
#endif

#ifdef AMPERO_TAP       /* slot effects: index of the time parameter; its 0..100 knob picks the note and the time follows the tempo */
/* shortest to longest, one per 10 of the knob: 1/16 1/8T 1/8 1/4T 1/8D 1/4 1/2T 1/4D 1/2 1/2D 1/1, in twelfths of a beat */
static const unsigned char tap12[11] = { 3, 4, 6, 8, 9, 12, 16, 18, 24, 36, 48 };
#endif

void vfx_process(void *instance, void *const *desc)
{
    struct inst *p = instance;
    const struct vfx_effect *d = &VFX_DESCRIPTOR;
    const float *panel = desc[4];       /* 0..100, one per knob of the replaced effect */
    float knobs[VFX_MAX_PARAMS];
    struct vfx_io io;
    int i;
    for (i = 0; i < d->nparams; i++)
#ifdef AMPERO_KNOBS     /* the host block has fewer knobs than the effect: the others stay at their defaults */
        if (i >= AMPERO_KNOBS) knobs[i] = d->params[i].def; else
#endif
#ifdef AMPERO_RAW       /* o MCU ja foi alterado para mostrar as faixas do efeito: o valor chega pronto */
        knobs[i] = panel[i] < d->params[i].min ? d->params[i].min : panel[i] > d->params[i].max ? d->params[i].max : panel[i];
#else
        knobs[i] = d->params[i].min + panel[i] * 0.01f * (d->params[i].max - d->params[i].min);
#endif
#ifdef AMPERO_SYNC
    if (panel[AMPERO_SYNC_SWITCH] >= 0.5f) {
        /* word 6: pointer to the milliseconds per beat */
        int beat = desc[6] ? *(const int *)desc[6] : 500;
        float ms;
        if (beat < 100 || beat > 3000) beat = 500;
        ms = (float)(note12[(int)panel[AMPERO_SYNC] & 15] * beat) * (1.0f / 12.0f);
#ifdef AMPERO_SYNC_HZ   /* the parameter is a rate: one cycle per note */
        ms = 1000.0f / ms;
        while (ms > d->params[AMPERO_SYNC].max) ms *= 0.5f;
#else
        while (ms > d->params[AMPERO_SYNC].max) ms *= 0.5f;     /* longer than the line: half keeps the rhythm */
#endif
        knobs[AMPERO_SYNC] = ms;                                /* may be below min: the effect clamps it */
    }
#endif
#ifdef AMPERO_SYNC2     /* a second time parameter with its own switch */
    if (panel[AMPERO_SYNC2_SWITCH] >= 0.5f) {
        int beat = desc[6] ? *(const int *)desc[6] : 500;
        float ms;
        if (beat < 100 || beat > 3000) beat = 500;
        ms = (float)(note12[(int)panel[AMPERO_SYNC2] & 15] * beat) * (1.0f / 12.0f);
        while (ms > d->params[AMPERO_SYNC2].max) ms *= 0.5f;
        knobs[AMPERO_SYNC2] = ms;
    }
#endif
#ifdef AMPERO_TAP
    {
        int beat = desc[6] ? *(const int *)desc[6] : 500, n = (int)(panel[AMPERO_TAP] * 0.1f + 0.5f);
        float ms;
        if (beat < 100 || beat > 3000) beat = 500;
        ms = (float)(tap12[n < 0 ? 0 : n > 10 ? 10 : n] * beat) * (1.0f / 12.0f);
        while (ms > d->params[AMPERO_TAP].max) ms *= 0.5f;      /* as in AMPERO_SYNC */
        knobs[AMPERO_TAP] = ms;
    }
#endif
    io.io = desc[0];
    io.dry = NULL;
    io.knobs = knobs;
    io.beat_ms = 500;
    io.frames = AMPERO_FRAMES;
    /* the module is still called while the block is off: word 5, low half, is the position's on/off */
    io.enabled = ((unsigned int)desc[5] & 0xffffu) != 0;
    VFX_DESCRIPTOR.process(p->state, &io);
}
