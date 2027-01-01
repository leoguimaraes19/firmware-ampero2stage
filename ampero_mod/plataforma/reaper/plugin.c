/* The slot effects as CLAP plugins: the same effect sources as the .clo, called the way target/ampero2-stage/adapter.c calls them
 * (32-frame blocks, note table, milliseconds per beat). tabela.c is written by plataforma/reaper.py. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <xmmintrin.h>
#include "vfx_effect.h"
#include "clap_abi.h"
#include "tabela.h"

#define BLOCO 32
#define ID_NOTA 100     /* + index of the time parameter */
#define ID_BYPASS 200
#define MAXP (VFX_MAX_PARAMS + 3)

static const char *const NOTAS[11] = { "1/1", "1/2", "1/2D", "1/2T", "1/4", "1/4D", "1/4T", "1/8", "1/8D", "1/8T", "1/16" };
static const unsigned char note12[11] = { 48, 24, 36, 16, 12, 18, 8, 6, 9, 4, 3 };

struct plug {
    clap_plugin p;
    const struct efeito *e;
    const struct vfx_effect *d;
    int np; uint32_t ids[MAXP];
    double v[ID_BYPASS + 1];
    void *state, *buffer; int ok; double rate;
    float in[BLOCO * 2], out[BLOCO * 2]; int pos; int beat;
};
static struct plug *P(const clap_plugin *p) { return p->data; }

static bool faixa(const struct plug *s, uint32_t id, double *a, double *b, double *def)
{
    if (id < s->d->nparams) { const struct vfx_param *q = &s->d->params[id]; *a = q->min; *b = q->max; *def = q->def; }
    else if (id == ID_BYPASS) { *a = 0; *b = 1; *def = 0; }
    else if (id >= ID_NOTA && id < ID_NOTA + s->d->nparams && (s->d->params[id - ID_NOTA].flags & VFX_TEMPO_SYNCED)) { *a = 0; *b = 10; *def = 4; }
    else return false;
    if (id < s->d->nparams && s->d->params[id].step < 1) { *a = round(*a * 1000) / 1000; *def = round(*def * 1000) / 1000; }
    return true;
}
static double passo(const struct plug *s, uint32_t id, double v)
{
    double a, b, d, inv = 1;
    if (!faixa(s, id, &a, &b, &d)) return 0;
    if (!(v >= a)) v = a;
    if (v > b) v = b;
    if (id < s->d->nparams && s->d->params[id].step > 0) inv = round(1.0 / s->d->params[id].step);
    return inv >= 1 ? round(v * inv) / inv : v;
}
static void poe(struct plug *s, uint32_t id, double v) { double a, b, d; if (faixa(s, id, &a, &b, &d)) s->v[id] = v; }
static void evento(struct plug *s, const clap_event *e)
{
    if (e->space == 0 && e->type == EV_PARAM) { const clap_event_param *q = (const void *)e; poe(s, q->param_id, q->value); }
}

static void liga(struct plug *s)
{
    struct vfx_env env = { VFX_API, (float)s->rate, BLOCO, s->d->buffer_size };
    float k[VFX_MAX_PARAMS];
    for (int i = 0; i < s->d->nparams; i++) k[i] = s->d->params[i].def;     /* as the adapter does */
    s->ok = s->state && (s->buffer || !s->d->buffer_size) && s->d->init(s->state, s->buffer, &env, k) == 0;
    memset(s->in, 0, sizeof s->in); memset(s->out, 0, sizeof s->out); s->pos = 0;
}
static bool p_init(const clap_plugin *p) { (void)p; return true; }
static void p_destroy(const clap_plugin *p) { struct plug *s = P(p); _aligned_free(s->state); _aligned_free(s->buffer); free(s); }
static bool p_activate(const clap_plugin *p, double rate, uint32_t a, uint32_t b)
{
    struct plug *s = P(p); (void)a; (void)b;
    if (rate < VFX_MIN_RATE || rate > VFX_MAX_RATE) return false;       /* the effects size their lines for 48 kHz */
    s->rate = rate;
    if (!s->state) s->state = _aligned_malloc(s->d->state_size, 16);
    if (!s->buffer && s->d->buffer_size) s->buffer = _aligned_malloc(s->d->buffer_size, 16);
    liga(s);
    return s->ok;
}
static void p_nada(const clap_plugin *p) { (void)p; }
static bool p_start(const clap_plugin *p) { (void)p; return true; }
static void p_reset(const clap_plugin *p) { if (P(p)->state) liga(P(p)); }

static void bloco(struct plug *s)
{
    float k[VFX_MAX_PARAMS];
    const struct vfx_effect *d = s->d;
    for (int i = 0; i < d->nparams; i++) {
        const struct vfx_param *q = &d->params[i];
        k[i] = (float)passo(s, i, s->v[i]);
        if (k[i] < q->min) k[i] = q->min;
        if (k[i] > q->max) k[i] = q->max;
        if ((q->flags & VFX_TEMPO_SYNCED) && passo(s, q->sync_param, s->v[q->sync_param]) >= 0.5) {
            float ms = (float)(note12[(int)passo(s, ID_NOTA + i, s->v[ID_NOTA + i])] * s->beat) * (1.0f / 12.0f);
            if (q->unit == VFX_HZ) ms = 1000.0f / ms;
            while (ms > q->max) ms *= 0.5f;
            k[i] = ms;
        }
    }
    struct vfx_io io = { s->in, NULL, k, 500, BLOCO, s->v[ID_BYPASS] < 0.5 };
    d->process(s->state, &io);
    memcpy(s->out, s->in, sizeof s->out);
}
static int32_t p_process(const clap_plugin *p, const clap_proc *c)
{
    struct plug *s = P(p);
    uint32_t ne = c->ein ? c->ein->size(c->ein) : 0, ie = 0;
    unsigned csr = _mm_getcsr();
    const float *l = NULL, *r = NULL; float *ol = NULL, *or_ = NULL;
    if (c->nin && c->in[0].channels && c->in[0].data32) { l = c->in[0].data32[0]; r = c->in[0].channels > 1 ? c->in[0].data32[1] : l; }
    if (c->nout && c->out[0].channels && c->out[0].data32) { ol = c->out[0].data32[0]; or_ = c->out[0].channels > 1 ? c->out[0].data32[1] : ol; }
    if (c->transport && (c->transport->flags & HAS_TEMPO) && c->transport->tempo > 0) {
        int b = (int)lround(60000.0 / c->transport->tempo);
        s->beat = b < 100 || b > 3000 ? 500 : b;
    }
    _mm_setcsr(csr | 0x8040);       /* the DSP has no denormals either */
    for (uint32_t i = 0; i < c->frames; i++) {
        while (ie < ne) { const clap_event *e = c->ein->get(c->ein, ie); if (e->time > i) break; evento(s, e); ie++; }
        float a = l ? l[i] : 0, b = r ? r[i] : 0;
        if (ol) { float x = s->out[2 * s->pos], y = s->out[2 * s->pos + 1]; if (or_ == ol) ol[i] = 0.5f * (x + y); else { ol[i] = x; or_[i] = y; } }
        s->in[2 * s->pos] = a; s->in[2 * s->pos + 1] = b;
        if (++s->pos == BLOCO) { s->pos = 0; bloco(s); }
    }
    while (ie < ne) evento(s, c->ein->get(c->ein, ie++));
    _mm_setcsr(csr);
    if (c->nout) c->out[0].constant = 0;
    return 1;
}

static uint32_t a_count(const clap_plugin *p) { return (uint32_t)P(p)->np; }
static bool a_info(const clap_plugin *p, uint32_t i, clap_param_info *o)
{
    struct plug *s = P(p); uint32_t id;
    if (i >= (uint32_t)s->np) return false;
    memset(o, 0, sizeof *o); id = s->ids[i]; o->id = id; o->flags = P_AUTO;
    faixa(s, id, &o->min, &o->max, &o->def);
    if (id == ID_BYPASS) { strcpy(o->name, "Bypass"); o->flags |= P_STEPPED | P_BYPASS; }
    else if (id >= ID_NOTA) { snprintf(o->name, sizeof o->name, "%s (Sync)", s->e->b[id - ID_NOTA].nome); o->flags |= P_STEPPED | P_ENUM; }
    else {
        strcpy(o->name, s->e->b[id].nome);
        if (s->d->params[id].step == 1) o->flags |= P_STEPPED;
        if (s->e->b[id].op) o->flags |= P_ENUM;
    }
    return true;
}
static bool a_get(const clap_plugin *p, uint32_t id, double *v) { double a, b, d; if (!faixa(P(p), id, &a, &b, &d)) return false; *v = P(p)->v[id]; return true; }
static const char *opcao(const struct plug *s, uint32_t id, int n)
{
    static const char *const sn[2] = { "Off", "On" };
    if (id == ID_BYPASS) return n >= 0 && n < 2 ? sn[n] : NULL;
    if (id >= ID_NOTA) return n >= 0 && n < 11 ? NOTAS[n] : NULL;
    return s->e->b[id].op && n >= 0 && n <= (int)s->d->params[id].max ? s->e->b[id].op[n] : NULL;
}
static bool a_text(const clap_plugin *p, uint32_t id, double v, char *o, uint32_t n)
{
    struct plug *s = P(p); double a, b, d; const char *t;
    if (!faixa(s, id, &a, &b, &d)) return false;
    v = passo(s, id, v);
    if ((t = opcao(s, id, (int)v))) snprintf(o, n, "%s", t);
    else snprintf(o, n, s->d->params[id].step < 1 ? "%.1f%s%s" : "%.0f%s%s", v, *s->e->b[id].un ? " " : "", s->e->b[id].un);
    return true;
}
static bool a_from(const clap_plugin *p, uint32_t id, const char *t, double *v)
{
    struct plug *s = P(p); double a, b, d; const char *q; char *fim;
    if (!faixa(s, id, &a, &b, &d)) return false;
    for (int i = 0; i < 16 && (q = opcao(s, id, i)); i++) if (!_stricmp(q, t)) { *v = i; return true; }
    d = strtod(t, &fim); if (fim == t) return false;
    *v = passo(s, id, d); return true;
}
static void a_flush(const clap_plugin *p, const clap_in *e, const void *o) { (void)o; if (e) for (uint32_t i = 0, n = e->size(e); i < n; i++) evento(P(p), e->get(e, i)); }
static const clap_params PARAMS = { a_count, a_info, a_get, a_text, a_from, a_flush };

static uint32_t t_count(const clap_plugin *p, bool in) { (void)p; (void)in; return 1; }
static bool t_get(const clap_plugin *p, uint32_t i, bool in, clap_port_info *o)
{
    (void)p; if (i) return false;
    memset(o, 0, sizeof *o); o->id = in ? 0 : 1; strcpy(o->name, in ? "In" : "Out"); o->flags = 1; o->channels = 2; o->type = "stereo"; o->pair = 0xffffffffu;
    return true;
}
static const clap_ports PORTS = { t_count, t_get };
static uint32_t l_get(const clap_plugin *p) { (void)p; return BLOCO; }
static const clap_u32 LATENCY = { l_get };
static uint32_t c_get(const clap_plugin *p) { return (uint32_t)(P(p)->rate * 20); }
static const clap_u32 TAIL = { c_get };

/* state: "VFXR", count, then { id, value } */
static bool tudo(const clap_stream *f, void *b, uint64_t n) { char *c = b; while (n) { int64_t k = f->io(f, c, n); if (k <= 0) return false; c += k; n -= (uint64_t)k; } return true; }
static bool s_save(const clap_plugin *p, const clap_stream *f)
{
    struct plug *s = P(p); uint32_t h[2] = { 0x52584656u, (uint32_t)s->np };
    if (!tudo(f, h, 8)) return false;
    for (int i = 0; i < s->np; i++) { uint32_t id = s->ids[i]; double v = s->v[id]; if (!tudo(f, &id, 4) || !tudo(f, &v, 8)) return false; }
    return true;
}
static bool s_load(const clap_plugin *p, const clap_stream *f)
{
    struct plug *s = P(p); uint32_t h[2], id; double v, a, b, d;
    if (!tudo(f, h, 8) || h[0] != 0x52584656u || h[1] > 64) return false;
    while (h[1]--) { if (!tudo(f, &id, 4) || !tudo(f, &v, 8)) return false; if (faixa(s, id, &a, &b, &d)) s->v[id] = v < a ? a : v > b ? b : v == v ? v : d; }
    return true;
}
static const clap_state STATE = { s_save, s_load };

static const void *p_ext(const clap_plugin *p, const char *id)
{
    (void)p;
    return !strcmp(id, "clap.params") ? (const void *)&PARAMS : !strcmp(id, "clap.audio-ports") ? (const void *)&PORTS : !strcmp(id, "clap.latency") ? (const void *)&LATENCY
         : !strcmp(id, "clap.tail") ? (const void *)&TAIL : !strcmp(id, "clap.state") ? (const void *)&STATE : NULL;
}
static const char *const FEAT[][4] = { { "audio-effect", "delay", "stereo", NULL }, { "audio-effect", "reverb", "stereo", NULL }, { "audio-effect", "chorus", "stereo", NULL } };
static clap_desc DESC[NEFEITOS];
const clap_plugin *painel_cria(const char *id);
extern const clap_desc PAINEL;
static uint32_t f_count(const clap_factory *f) { (void)f; return NEFEITOS + 1; }
static const clap_desc *f_desc(const clap_factory *f, uint32_t i) { (void)f; return i < NEFEITOS ? &DESC[i] : i == NEFEITOS ? &PAINEL : NULL; }
static const clap_plugin *f_create(const clap_factory *f, const void *host, const char *id)
{
    (void)f; (void)host;
    for (int i = 0; i < NEFEITOS; i++) if (!strcmp(id, DESC[i].id)) {
        struct plug *s = calloc(1, sizeof *s); double a, b;
        if (!s) return NULL;
        s->e = &EFEITOS[i]; s->d = s->e->d; s->beat = 500;
        for (int k = 0; k < s->d->nparams; k++) { s->ids[s->np++] = k; if (s->d->params[k].flags & VFX_TEMPO_SYNCED) s->ids[s->np++] = ID_NOTA + k; }
        s->ids[s->np++] = ID_BYPASS;
        for (int k = 0; k < s->np; k++) faixa(s, s->ids[k], &a, &b, &s->v[s->ids[k]]);
        s->p = (clap_plugin){ &DESC[i], s, p_init, p_destroy, p_activate, p_nada, p_start, p_nada, p_reset, p_process, p_ext, p_nada };
        return &s->p;
    }
    return painel_cria(id);
}
static const clap_factory FACTORY = { f_count, f_desc, f_create };
static bool e_init(const char *path)
{
    (void)path;
    for (int i = 0; i < NEFEITOS; i++)
        DESC[i] = (clap_desc){ { 1, 2, 0 }, EFEITOS[i].id, EFEITOS[i].nome, "Ampero Slot", "", "", "", VERSAO, EFEITOS[i].clo,
                               FEAT[EFEITOS[i].d->block == VFX_DELAY ? 0 : EFEITOS[i].d->block == VFX_REVERB ? 1 : 2] };
    return true;
}
static void e_deinit(void) { }
static const void *e_factory(const char *id) { return strcmp(id, "clap.plugin-factory") ? NULL : &FACTORY; }
__declspec(dllexport) const clap_entry_t clap_entry = { { 1, 2, 0 }, e_init, e_deinit, e_factory };
