/* "Ampero II Stage": the simulated pedal's own panel (tools/sim/emu_reaper.py, another process) inside the plugin window, and the
 * slot effects of its chain as sound. The panel publishes the chain it would send to the DSP in shared memory; a worker thread turns
 * it into a `conf` and hands it to the audio thread through one atomic pointer. Factory blocks pass the signal. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <math.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <xmmintrin.h>
#include "vfx_effect.h"
#include "clap_abi.h"
#include "tabela.h"
#include "caminhos.h"

#define BLOCO 32
#define POS 12
#define MAGICO 0x414D5032u
enum { ID_BYPASS = 0, ID_TEMPO = 1, NPAR = 2, CHEIO = 0x56585032 };

struct bloco { int32_t ef, origem; uint32_t on; float k[12]; };
struct cena { uint32_t ms; int32_t sai[2]; float g[4]; struct bloco b[POS]; };
struct quadro { volatile uint32_t magico, seq, hwnd, larg, alt, fim, vivo, reserva; struct cena c; };     /* CAB and CENA in emu_reaper.py */

struct mod { const struct vfx_effect *d; void *state, *buffer; int ok, usos; };
struct conf { struct cena c; struct mod *m[POS]; int novo; };

struct painel {
    clap_plugin p;
    _Atomic(struct conf *) prox, velho;      /* worker -> audio; audio -> worker, to be freed */
    struct conf *cur, *espera;                      /* audio thread only */
    struct conf *ult;                               /* worker only: the last one published; alive until a newer one replaces it */
    CRITICAL_SECTION cs; HANDLE fio; atomic_int sair; struct cena c; double taxa; int ativo;
    double bypass, tempo; int ms_projeto;
    float in[2 * BLOCO], out[2 * BLOCO]; int pos, sobe;
    char id[40]; HANDLE mapa, proc; struct quadro *q; HWND caixa, tela; uint32_t larg, alt;
};
static struct painel *S(const clap_plugin *p) { return p->data; }
static const char *const FEAT[] = { "audio-effect", "multi-effects", "stereo", NULL };
const clap_desc PAINEL = { { 1, 2, 0 }, "ampero-slot.painel", "Ampero II Stage", "Ampero Slot", "", "", "", VERSAO, "Painel do simulador, com os efeitos de slot", FEAT };
static const unsigned char note12[16] = { 48, 24, 36, 16, 12, 18, 8, 6, 9, 4, 3, 3, 3, 3, 3, 3 };

/* ---- chain: everything here runs with cs held, never on the audio thread ---- */
static void mod_solta(struct mod *m) { if (m && --m->usos == 0) { _aligned_free(m->state); _aligned_free(m->buffer); free(m); } }
static void conf_solta(struct conf *c) { if (!c) return; for (int i = 0; i < POS; i++) mod_solta(c->m[i]); free(c); }
static void mod_liga(struct mod *m, double taxa)
{
    struct vfx_env env = { VFX_API, (float)taxa, BLOCO, m->d->buffer_size }; float k[VFX_MAX_PARAMS];
    for (int i = 0; i < m->d->nparams; i++) k[i] = m->d->params[i].def;
    m->ok = m->state && (m->buffer || !m->d->buffer_size) && m->d->init(m->state, m->buffer, &env, k) == 0;
}
static struct mod *mod_novo(const struct vfx_effect *d, double taxa)
{
    struct mod *m = calloc(1, sizeof *m); if (!m) return NULL;
    m->d = d; m->state = _aligned_malloc(d->state_size, 16); m->buffer = d->buffer_size ? _aligned_malloc(d->buffer_size, 16) : NULL;
    mod_liga(m, taxa); return m;
}
static bool cena_boa(const struct cena *c)
{
    for (int i = 0; i < 4; i++) if (!(c->g[i] >= 0 && c->g[i] <= 8)) return false;
    for (int i = 0; i < 2; i++) if (c->sai[i] < -1 || c->sai[i] >= POS) return false;
    for (int i = 0; i < POS; i++) {
        if (c->b[i].ef >= NEFEITOS || c->b[i].origem < -2 || c->b[i].origem >= i) return false;
        for (int k = 0; k < 12; k++) if (!isfinite(c->b[i].k[k])) return false;
    }
    return true;
}
/* the effects running in the last configuration are kept */
static void monta(struct painel *s)
{
    struct conf *n = calloc(1, sizeof *n), *v, *base = s->ult; if (!n) return;
    n->c = s->c;
    for (int i = 0; i < POS; i++) {
        int e = s->c.b[i].ef; const struct vfx_effect *d = e >= 0 ? EFEITOS[e].d : NULL;
        if (d && base && base->m[i] && base->m[i]->d == d) { n->m[i] = base->m[i]; n->m[i]->usos++; }
        else if (d) { n->m[i] = mod_novo(d, s->taxa); if (n->m[i]) n->m[i]->usos = 1; }
        if (base && (base->c.b[i].origem != n->c.b[i].origem || n->m[i] != base->m[i])) n->novo = 1;
    }
    if (base && memcmp(base->c.sai, n->c.sai, sizeof n->c.sai)) n->novo = 1;
    v = atomic_exchange(&s->prox, NULL);
    if (v) n->novo |= v->novo;
    atomic_store(&s->prox, n);
    s->ult = n;
    if (v) conf_solta(v);                                  /* the audio thread had not taken it */
}
static bool le_quadro(struct painel *s, struct cena *c)
{
    struct quadro *q = s->q; if (!q) return false;
    for (int i = 0; i < 50; i++) {
        uint32_t a = q->seq; if (!a) return false;
        if (a & 1) { Sleep(0); continue; }
        MemoryBarrier(); memcpy(c, (const void *)&q->c, sizeof *c); MemoryBarrier();
        if (q->seq == a) return cena_boa(c);
    }
    return false;
}
static DWORD WINAPI trabalho(void *x)
{
    struct painel *s = x; struct cena c;
    while (!atomic_load(&s->sair)) {
        EnterCriticalSection(&s->cs);
        conf_solta(atomic_exchange(&s->velho, NULL));
        if (le_quadro(s, &c) && memcmp(&c, &s->c, sizeof c)) {
            s->c = c;
            if (s->ativo) monta(s);
        }
        LeaveCriticalSection(&s->cs);
        Sleep(8);
    }
    return 0;
}

/* ---- audio ---- */
static void toca(struct painel *s, struct conf *f, const float *in, float *out)
{
    float b[POS][2 * BLOCO]; static const float mudo[2 * BLOCO];
    int ms = s->tempo >= 0.5 ? s->ms_projeto : (int)f->c.ms;
    if (ms < 100 || ms > 3000) ms = 500;
    for (int i = 0; i < POS; i++) {
        const struct bloco *q = &f->c.b[i]; struct mod *m = f->m[i];
        memcpy(b[i], q->origem == -1 ? in : q->origem < 0 ? mudo : b[q->origem], sizeof b[i]);
        if (!m || !m->ok) continue;
        float k[VFX_MAX_PARAMS];
        for (int n = 0; n < m->d->nparams; n++) {          /* as AMPERO_RAW and AMPERO_SYNC in adapter.c */
            const struct vfx_param *a = &m->d->params[n]; float v = q->k[n];
            k[n] = v < a->min ? a->min : v > a->max ? a->max : v;
            if ((a->flags & VFX_TEMPO_SYNCED) && q->k[a->sync_param] >= 0.5f) {
                float t = (float)(note12[(int)v & 15] * ms) * (1.0f / 12.0f);
                if (a->unit == VFX_HZ) t = 1000.0f / t;
                while (t > a->max) t *= 0.5f;
                k[n] = t;
            }
        }
        struct vfx_io io = { b[i], NULL, k, 500, BLOCO, q->on != 0 };
        m->d->process(m->state, &io);
    }
    memset(out, 0, 2 * BLOCO * sizeof *out);
    for (int o = 0; o < 2; o++) if (f->c.sai[o] >= 0) for (int i = 0; i < 2 * BLOCO; i++) out[i] += f->c.g[2 * o + (i & 1)] * b[f->c.sai[o]][i];
}
static void bloco(struct painel *s)
{
    int desce = 0;
    if (!s->espera) s->espera = atomic_exchange(&s->prox, NULL);
    if (s->espera && !atomic_load(&s->velho)) {
        if (s->espera->novo && s->cur && !s->sobe) desce = 1;      /* effects change: this block fades out on the old chain, the next fades in */
        else { atomic_store(&s->velho, s->cur); s->cur = s->espera; s->espera = NULL; }
    }
    if (s->cur) toca(s, s->cur, s->in, s->out); else memcpy(s->out, s->in, sizeof s->out);
    if (desce || s->sobe) for (int i = 0; i < 2 * BLOCO; i++) { float r = (float)(i / 2 + 1) / BLOCO; s->out[i] *= desce ? 1 - r : r; }
    s->sobe = desce;       /* velho was empty and only this thread fills it, so the next block does change */
    if (s->bypass >= 0.5) memcpy(s->out, s->in, sizeof s->out);
}
static void evento(struct painel *s, const clap_event *e)
{
    if (e->space || e->type != EV_PARAM) return;
    const clap_event_param *q = (const void *)e;
    if (q->param_id == ID_BYPASS) s->bypass = q->value; else if (q->param_id == ID_TEMPO) s->tempo = q->value;
}
static int32_t p_process(const clap_plugin *p, const clap_proc *c)
{
    struct painel *s = S(p); uint32_t ne = c->ein ? c->ein->size(c->ein) : 0, ie = 0; unsigned csr = _mm_getcsr();
    const float *l = NULL, *r = NULL; float *ol = NULL, *or_ = NULL;
    if (c->nin && c->in[0].channels && c->in[0].data32) { l = c->in[0].data32[0]; r = c->in[0].channels > 1 ? c->in[0].data32[1] : l; }
    if (c->nout && c->out[0].channels && c->out[0].data32) { ol = c->out[0].data32[0]; or_ = c->out[0].channels > 1 ? c->out[0].data32[1] : ol; }
    if (c->transport && (c->transport->flags & HAS_TEMPO) && c->transport->tempo > 0) s->ms_projeto = (int)lround(60000.0 / c->transport->tempo);
    _mm_setcsr(csr | 0x8040);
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

/* ---- life ---- */
static void limpa(struct painel *s) { conf_solta(atomic_exchange(&s->prox, NULL)); conf_solta(atomic_exchange(&s->velho, NULL)); conf_solta(s->espera); conf_solta(s->cur); s->cur = s->espera = s->ult = NULL; }
static bool p_init(const clap_plugin *p) { struct painel *s = S(p); s->fio = CreateThread(NULL, 0, trabalho, s, 0, NULL); return s->fio != NULL; }
static bool p_activate(const clap_plugin *p, double taxa, uint32_t a, uint32_t b)
{
    struct painel *s = S(p); (void)a; (void)b;
    if (taxa < VFX_MIN_RATE || taxa > VFX_MAX_RATE) return false;
    EnterCriticalSection(&s->cs);
    limpa(s); s->taxa = taxa; s->ativo = 1; s->pos = s->sobe = 0; memset(s->in, 0, sizeof s->in); memset(s->out, 0, sizeof s->out);
    monta(s); s->cur = atomic_exchange(&s->prox, NULL);
    LeaveCriticalSection(&s->cs);
    return true;
}
static void p_deactivate(const clap_plugin *p) { struct painel *s = S(p); EnterCriticalSection(&s->cs); s->ativo = 0; limpa(s); LeaveCriticalSection(&s->cs); }
static bool p_start(const clap_plugin *p) { (void)p; return true; }
static void p_nada(const clap_plugin *p) { (void)p; }
static void p_reset(const clap_plugin *p)
{
    struct painel *s = S(p); 
    if (!s->espera) s->espera = atomic_exchange(&s->prox, NULL);
    if (s->espera && !atomic_load(&s->velho)) { atomic_store(&s->velho, s->cur); s->cur = s->espera; s->espera = NULL; }
    if (s->cur) for (int i = 0; i < POS; i++) if (s->cur->m[i]) mod_liga(s->cur->m[i], s->taxa);
    memset(s->in, 0, sizeof s->in); memset(s->out, 0, sizeof s->out); s->pos = s->sobe = 0;
}

/* ---- the panel's process ---- */
static void novo_id(struct painel *s)
{
    FILETIME t; LARGE_INTEGER c; static LONG n; GetSystemTimeAsFileTime(&t); QueryPerformanceCounter(&c);
    snprintf(s->id, sizeof s->id, "%08lx%08lx%04lx%02lx", t.dwHighDateTime, t.dwLowDateTime, (unsigned long)c.LowPart & 0xffff, InterlockedIncrement(&n) & 0xff);
}
static void sobe_painel(struct painel *s)
{
    wchar_t cmd[1400], nome[80]; STARTUPINFOW si = { .cb = sizeof si }; PROCESS_INFORMATION pi; int dpi = 1;
    if (s->proc) { if (WaitForSingleObject(s->proc, 0) != WAIT_OBJECT_0) return; CloseHandle(s->proc); s->proc = NULL; }
    if (!s->mapa) for (int i = 0; i < 2; i++) {             /* the name also keeps two tracks with a copied project state apart */
        if (!*s->id) novo_id(s);
        swprintf(nome, 80, L"AmperoPainel_%hs", s->id);
        s->mapa = CreateFileMappingW(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE, 0, sizeof(struct quadro), nome);
        if (s->mapa && GetLastError() == ERROR_ALREADY_EXISTS) {
            char velho[40]; wchar_t de[700], para[700], a[900], b[900]; WIN32_FIND_DATAW f; HANDLE h;
            CloseHandle(s->mapa); s->mapa = NULL; strcpy(velho, s->id); novo_id(s);
            swprintf(de, 700, INSTANCIAS L"\\%hs", velho); swprintf(para, 700, INSTANCIAS L"\\%hs", s->id); CreateDirectoryW(INSTANCIAS, NULL); CreateDirectoryW(para, NULL);
            swprintf(a, 900, L"%ls\\snap_*", de); h = FindFirstFileW(a, &f);
            if (h != INVALID_HANDLE_VALUE) { do { swprintf(a, 900, L"%ls\\%ls", de, f.cFileName); swprintf(b, 900, L"%ls\\%ls", para, f.cFileName); CopyFileW(a, b, TRUE); } while (FindNextFileW(h, &f)); FindClose(h); }
            continue;
        }
        break;
    }
    if (!s->mapa) return;
    if (!s->q) s->q = MapViewOfFile(s->mapa, FILE_MAP_ALL_ACCESS, 0, 0, 0);
    if (!s->q) return;
    EnterCriticalSection(&s->cs); memset((void *)s->q, 0, sizeof *s->q); s->q->magico = MAGICO; LeaveCriticalSection(&s->cs);
    s->tela = NULL;
    HMODULE u = GetModuleHandleW(L"user32"); DPI_AWARENESS_CONTEXT (WINAPI *ctx)(HWND) = (void *)GetProcAddress(u, "GetWindowDpiAwarenessContext"); int (WINAPI *niv)(DPI_AWARENESS_CONTEXT) = (void *)GetProcAddress(u, "GetAwarenessFromDpiAwarenessContext");
    if (ctx && niv && s->caixa) dpi = niv(ctx(s->caixa));
    CreateDirectoryW(INSTANCIAS, NULL);
    swprintf(cmd, 1400, L"\"" PYTHONW L"\" -I \"" EMULADOR L"\" AmperoPainel_%hs \"" INSTANCIAS L"\\%hs\" %lu %d", s->id, s->id, GetCurrentProcessId(), dpi < 0 ? 1 : dpi);
    if (CreateProcessW(PYTHONW, cmd, NULL, NULL, FALSE, CREATE_NO_WINDOW, NULL, NULL, &si, &pi)) { CloseHandle(pi.hThread); s->proc = pi.hProcess; }
}
static void encaixa(struct painel *s)
{
    HWND h = s->q ? (HWND)(uintptr_t)s->q->hwnd : NULL;
    if (!h || !s->caixa || s->tela || !IsWindow(h)) return;
    SetWindowLongPtrW(h, GWL_STYLE, (GetWindowLongPtrW(h, GWL_STYLE) & ~(LONG_PTR)WS_POPUP) | WS_CHILD);
    if (!SetParent(h, s->caixa)) return;
    s->tela = h; SetWindowPos(h, HWND_TOP, 0, 0, (int)s->larg, (int)s->alt, SWP_SHOWWINDOW | SWP_ASYNCWINDOWPOS | SWP_FRAMECHANGED);
}
static void desencaixa(struct painel *s)
{
    if (s->tela && IsWindow(s->tela)) {
        ShowWindowAsync(s->tela, SW_HIDE); SetParent(s->tela, NULL);
        SetWindowLongPtrW(s->tela, GWL_STYLE, (GetWindowLongPtrW(s->tela, GWL_STYLE) & ~(LONG_PTR)WS_CHILD) | WS_POPUP);
    }
    s->tela = NULL;
}
static LRESULT CALLBACK caixa_proc(HWND h, UINT m, WPARAM w, LPARAM l)
{
    struct painel *s = (void *)GetWindowLongPtrW(h, GWLP_USERDATA);
    if (m == WM_TIMER && s) {
        int morto = s->proc && WaitForSingleObject(s->proc, 0) == WAIT_OBJECT_0;
        if (morto && s->tela) { s->tela = NULL; InvalidateRect(h, NULL, TRUE); }
        encaixa(s); return 0;
    }
    if (m == WM_LBUTTONDOWN && s && !s->tela) { sobe_painel(s); InvalidateRect(h, NULL, TRUE); return 0; }
    if (m == WM_PAINT) {
        PAINTSTRUCT ps; HDC d = BeginPaint(h, &ps); RECT r; GetClientRect(h, &r); SetBkMode(d, TRANSPARENT); SetTextColor(d, RGB(74, 77, 85));
        int parado = s && (!s->proc || WaitForSingleObject(s->proc, 0) == WAIT_OBJECT_0);
        DrawTextW(d, parado ? L"O simulador parou. Clique aqui para abrir de novo." : L"Abrindo o simulador...", -1, &r, DT_CENTER | DT_VCENTER | DT_SINGLELINE); EndPaint(h, &ps); return 0;
    }
    return DefWindowProcW(h, m, w, l);
}
static HINSTANCE modulo(void) { HMODULE m = NULL; GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCWSTR)(void *)&PAINEL, &m); return m; }
static bool g_supported(const clap_plugin *p, const char *api, bool solta) { (void)p; return !solta && !strcmp(api, "win32"); }
static bool g_preferred(const clap_plugin *p, const char **api, bool *solta) { (void)p; *api = "win32"; *solta = false; return true; }
static void tamanho(struct painel *s)       /* the rule of emu_janela.py: 1320 x 730 and a line of text, reduced on small screens */
{
    double z = 1, a = (GetSystemMetrics(SM_CXSCREEN) - 20) / 1320.0, b = (GetSystemMetrics(SM_CYSCREEN) - 130) / 730.0;
    if (a < z) z = a;
    if (b < z) z = b;
    s->larg = (uint32_t)lround(1320 * z); s->alt = (uint32_t)lround(730 * z) + 26;
}
static bool g_create(const clap_plugin *p, const char *api, bool solta) { if (!g_supported(p, api, solta)) return false; tamanho(S(p)); return true; }
static void g_destroy(const clap_plugin *p)
{
    struct painel *s = S(p); desencaixa(s);
    if (s->caixa) { KillTimer(s->caixa, 1); SetWindowLongPtrW(s->caixa, GWLP_USERDATA, 0); DestroyWindow(s->caixa); s->caixa = NULL; }
}
static bool g_scale(const clap_plugin *p, double x) { (void)p; (void)x; return false; }
static bool g_size(const clap_plugin *p, uint32_t *a, uint32_t *b) { if (!S(p)->larg) tamanho(S(p)); *a = S(p)->larg; *b = S(p)->alt; return true; }
static bool g_nao(const clap_plugin *p) { (void)p; return false; }
static bool g_hints(const clap_plugin *p, void *h) { (void)p; (void)h; return false; }
static bool g_set_size(const clap_plugin *p, uint32_t a, uint32_t b) { return a == S(p)->larg && b == S(p)->alt; }
static bool g_parent(const clap_plugin *p, const clap_window *w)
{
    struct painel *s = S(p); static ATOM classe;
    if (!classe) { WNDCLASSW c = { .lpfnWndProc = caixa_proc, .hInstance = modulo(), .hCursor = LoadCursorW(NULL, (LPCWSTR)IDC_ARROW), .hbrBackground = CreateSolidBrush(RGB(228, 229, 231)), .lpszClassName = L"AmperoPainelCaixa" }; classe = RegisterClassW(&c); }
    s->caixa = CreateWindowExW(0, L"AmperoPainelCaixa", L"", WS_CHILD | WS_VISIBLE | WS_CLIPCHILDREN, 0, 0, (int)s->larg, (int)s->alt, w->win32, NULL, modulo(), NULL);
    if (!s->caixa) return false;
    SetWindowLongPtrW(s->caixa, GWLP_USERDATA, (LONG_PTR)s); sobe_painel(s); SetTimer(s->caixa, 1, 100, NULL);
    return true;
}
static bool g_transient(const clap_plugin *p, const clap_window *w) { (void)p; (void)w; return false; }
static void g_title(const clap_plugin *p, const char *t) { (void)p; (void)t; }
static bool g_show(const clap_plugin *p) { if (S(p)->caixa) ShowWindow(S(p)->caixa, SW_SHOW); return true; }
static bool g_hide(const clap_plugin *p) { if (S(p)->caixa) ShowWindow(S(p)->caixa, SW_HIDE); return true; }
static const clap_gui GUI = { g_supported, g_preferred, g_create, g_destroy, g_scale, g_size, g_nao, g_hints, g_size, g_set_size, g_parent, g_transient, g_title, g_show, g_hide };

static void p_destroy(const clap_plugin *p)
{
    struct painel *s = S(p);
    g_destroy(p);
    if (s->q) s->q->fim = 1;                                /* the panel saves the pedal and leaves by itself */
    atomic_store(&s->sair, 1); WaitForSingleObject(s->fio, INFINITE); CloseHandle(s->fio);
    limpa(s);
    if (s->q) UnmapViewOfFile((void *)s->q);
    if (s->mapa) CloseHandle(s->mapa);
    if (s->proc) CloseHandle(s->proc);
    DeleteCriticalSection(&s->cs); free(s);
}

/* ---- parameters, ports, state ---- */
static uint32_t a_count(const clap_plugin *p) { (void)p; return NPAR; }
static bool a_info(const clap_plugin *p, uint32_t i, clap_param_info *o)
{
    (void)p; if (i >= NPAR) return false;
    memset(o, 0, sizeof *o); o->id = i; o->flags = P_AUTO | P_STEPPED | (i == ID_BYPASS ? P_BYPASS : P_ENUM); o->max = 1; strcpy(o->name, i == ID_BYPASS ? "Bypass" : "BPM"); return true;
}
static bool a_get(const clap_plugin *p, uint32_t id, double *v) { if (id >= NPAR) return false; *v = id == ID_BYPASS ? S(p)->bypass : S(p)->tempo; return true; }
static const char *const TX[NPAR][2] = { { "Off", "On" }, { "Pedal", "Projeto" } };
static bool a_text(const clap_plugin *p, uint32_t id, double v, char *o, uint32_t n) { (void)p; if (id >= NPAR) return false; snprintf(o, n, "%s", TX[id][v >= 0.5]); return true; }
static bool a_from(const clap_plugin *p, uint32_t id, const char *t, double *v) { (void)p; if (id >= NPAR) return false; for (int i = 0; i < 2; i++) if (!_stricmp(t, TX[id][i])) { *v = i; return true; } return false; }
static void a_flush(const clap_plugin *p, const clap_in *e, const void *o) { (void)o; if (e) for (uint32_t i = 0, n = e->size(e); i < n; i++) evento(S(p), e->get(e, i)); }
static const clap_params PARAMS = { a_count, a_info, a_get, a_text, a_from, a_flush };
static uint32_t t_count(const clap_plugin *p, bool in) { (void)p; (void)in; return 1; }
static bool t_get(const clap_plugin *p, uint32_t i, bool in, clap_port_info *o)
{
    (void)p; if (i) return false;
    memset(o, 0, sizeof *o); o->id = in ? 0 : 1; strcpy(o->name, in ? "In" : "Out"); o->flags = 1; o->channels = 2; o->type = "stereo"; o->pair = 0xffffffffu; return true;
}
static const clap_ports PORTS = { t_count, t_get };
static uint32_t l_get(const clap_plugin *p) { (void)p; return BLOCO; }
static const clap_u32 LATENCY = { l_get };
static uint32_t c_get(const clap_plugin *p) { return (uint32_t)(S(p)->taxa * 20); }
static const clap_u32 TAIL = { c_get };
static bool tudo(const clap_stream *f, void *b, uint64_t n) { char *c = b; while (n) { int64_t k = f->io(f, c, n); if (k <= 0) return false; c += k; n -= (uint64_t)k; } return true; }
struct guardado { uint32_t marca, tam; char id[40]; double bypass, tempo; struct cena c; };
static bool s_save(const clap_plugin *p, const clap_stream *f)
{
    struct painel *s = S(p); struct guardado g = { .marca = CHEIO, .tam = sizeof g, .bypass = s->bypass, .tempo = s->tempo };
    if (!*s->id) novo_id(s);
    if (s->q) s->q->reserva++;                              /* asks the panel to keep the pedal as it is now */
    memcpy(g.id, s->id, sizeof g.id); EnterCriticalSection(&s->cs); g.c = s->c; LeaveCriticalSection(&s->cs);
    return tudo(f, &g, sizeof g);
}
static bool s_load(const clap_plugin *p, const clap_stream *f)
{
    struct painel *s = S(p); struct guardado g; int bom = 0;
    if (!tudo(f, &g, sizeof g) || g.marca != CHEIO || g.tam != sizeof g || !cena_boa(&g.c)) return false;
    for (int i = 0; i < 40 && !bom; i++) { char c = g.id[i]; if (!c) bom = i > 0; else if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) return false; }      /* it becomes a folder name */
    if (!bom) return false;
    s->bypass = g.bypass >= 0.5; s->tempo = g.tempo >= 0.5;
    if (s->q) return true;                                  /* the panel is already open: the pedal on the screen is what sounds */
    memcpy(s->id, g.id, sizeof s->id);
    EnterCriticalSection(&s->cs); s->c = g.c; 
    if (s->ativo) monta(s);
    LeaveCriticalSection(&s->cs);
    return true;
}
static const clap_state STATE = { s_save, s_load };
static const void *p_ext(const clap_plugin *p, const char *id)
{
    (void)p;
    return !strcmp(id, "clap.params") ? (const void *)&PARAMS : !strcmp(id, "clap.audio-ports") ? (const void *)&PORTS : !strcmp(id, "clap.latency") ? (const void *)&LATENCY
         : !strcmp(id, "clap.tail") ? (const void *)&TAIL : !strcmp(id, "clap.state") ? (const void *)&STATE : !strcmp(id, "clap.gui") ? (const void *)&GUI : NULL;
}
const clap_plugin *painel_cria(const char *id)
{
    if (strcmp(id, PAINEL.id)) return NULL;
    struct painel *s = calloc(1, sizeof *s); if (!s) return NULL;
    InitializeCriticalSection(&s->cs); s->taxa = 44100; s->ms_projeto = 500;
    s->c.ms = 500; s->c.sai[0] = 11; s->c.sai[1] = -1; s->c.g[0] = s->c.g[1] = 1;
    for (int i = 0; i < POS; i++) { s->c.b[i].ef = -1; s->c.b[i].origem = i - 1; }
    s->p = (clap_plugin){ &PAINEL, s, p_init, p_destroy, p_activate, p_deactivate, p_start, p_nada, p_reset, p_process, p_ext, p_nada };
    return &s->p;
}
