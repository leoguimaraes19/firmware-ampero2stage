/* Loader: stands in for the Sound Clone module's create/destroy/process. PROTOTYPE: simulator only.
 * A slot without the VFX magic goes to the factory module, whose instances are never touched. A container that fails any
 * check gives a block that passes the signal; nothing of the effect runs before every check has passed.
 * Size matters here: the audio section has about 1 KB to spare per core, so one copy in shared DDR serves both cores. The
 * factory's hook points go through small per-core stubs that add the core's `struct core` as third argument
 * (plataforma/slot.py builds the stubs and that data). */
#include <sysreg.h>

#include "slot.h"

struct window { process_fn process; destroy_fn destroy; void *inner; };     /* process == 0: free */
struct core {
    create_fn create; destroy_fn destroy; process_fn process;       /* factory Sound Clone */
    void *(*alloc)(unsigned int); void (*release)(void *);
    void (*poke)(uint32_t reg, uint32_t value);     /* factory routine in this core's L1: write a core register, wait 12 cycles */
    struct window *win;             /* zeroed at boot by a fill block; win + WINDOWS = instance of a refused container */
    uint32_t base;                  /* first window, byte address */
};
#define PASS (k->win + WINDOWS)

/* core registers of the L1 cache and the branch target buffer (word addresses) */
#define RR0_ON   3u                 /* range register pair 0: enabled, used for flushing */
#define R_CFG    0x3E000u
#define R_CFG2   0x3E002u
#define R_START0 0x3E010u
#define R_END0   0x3E011u
#define R_BTB    0x31400u
#define PEEK(name, var) asm volatile("%0 = DM(" name ");" : "=d" (var))

/* what flush_data_buffer + icache_invalidate + adi_code_cache_invalidate of the vendor's library do, for one range.
 * Interrupts are off for one 64-byte line at a time. */
static void publish(uint32_t line, uint32_t end, void (*poke)(uint32_t, uint32_t))
{
    uint32_t mode, cfg, cfg2, btb;
    mode = sysreg_read(sysreg_MODE1) & 0x1000;
    for (; line < end; line += 64) {
        sysreg_bit_clr(sysreg_MODE1, 0x1000);
        asm volatile("NOP; NOP;");
        PEEK("0x3E002", cfg2);
        poke(R_CFG2, cfg2 | RR0_ON);
        poke(R_START0, line);
        poke(R_END0, line + 64);
        asm volatile("FLUSH DM_CACHE, FLUSH PM_CACHE; NOP; NOP; NOP; NOP; NOP;");
        asm volatile("FLUSH DM_CACHE, FLUSH PM_CACHE; NOP; NOP; NOP; NOP; NOP;");
        poke(R_CFG2, cfg2);
        if (line + 64 >= end) {     /* last line: drop the old instructions and branch targets */
            PEEK("0x3E000", cfg);
            poke(R_CFG, cfg | 0x40);
            PEEK("0x31400", btb);
            poke(R_BTB, (btb | 0x80) & ~1u);
            poke(R_BTB, btb);
            asm volatile("FLUSH CACHE; NOP; NOP;");
        }
        if (mode) sysreg_bit_set(sysreg_MODE1, 0x1000);
    }
}

static struct window *load(const uint32_t *w, const void *config, const struct core *k)
{
    const struct slot_record *r = (const struct slot_record *)(w + 16);
    const uint32_t *src = (const uint32_t *)(r + 1);
    const uint16_t *rel;
    const uint8_t *f = (const uint8_t *)w;
    struct window *s = k->win;
    struct slot_host host;
    uint32_t c = 0xFFFFFFFFu, i, b, room, words, halves, base = k->base, code = 0x800000u + (k->base - 0x80A00000u) / 2;
    uint16_t *h;

    /* version 5 and header 64; ABI 1, flags 0 */
    if (w[1] != 0x00400005u || w[2] < 64 + sizeof *r || w[2] > SLOT_BYTES || w[2] & 3) return PASS;
    if (w[4] != 0x65706D61u || w[5] != 0x2D326F72u || w[6] != 0x67617473u || w[7] != 0x65u) return PASS;
    if ((w[8] & 0xFF00FFFFu) != SLOT_ABI || r->block > 8 || r->block != w[8] >> 16 || r->id != w[9]) return PASS;
    for (i = 0; i < w[2]; i++) {                                    /* zlib's CRC32, the field itself taken as zero */
        c ^= i - 12 < 4 ? 0u : f[i];
        for (b = 0; b < 8; b++) c = (c >> 1) ^ (c & 1 ? 0xEDB88320u : 0u);
    }
    if (~c != w[3]) return PASS;
    room = w[2] - 64 - sizeof *r;
    words = r->image_size / 4;
    halves = words * 2;
    if (r->image_size > room || r->image_size & 3 || r->nreloc > (room - r->image_size) / 2) return PASS;
    if (r->create >= halves || r->destroy >= halves || r->process >= halves) return PASS;

    for (i = WINDOWS; s->process; s++, base += WINDOW_BYTES, code += WINDOW_BYTES / 2)
        if (!--i) return PASS;
    h = (uint16_t *)base;
    for (i = 0; i < words; i++) ((uint32_t *)base)[i] = src[i];
    rel = (const uint16_t *)(src + words);
    for (i = 0; i < r->nreloc; i++) {
        uint32_t o = rel[i] & 0x9FFFu, x = rel[i] & REL_DATA ? 1 : 0, d = base - r->link_base, v;
        if (o + 1 >= halves) return PASS;                           /* the window is still free */
        if (!(rel[i] & REL_BYTE)) d = (uint32_t)((int32_t)d >> 1);
        v = (((uint32_t)h[o + x] << 16) | h[o + 1 - x]) + d;
        h[o + x] = (uint16_t)(v >> 16);
        h[o + 1 - x] = (uint16_t)v;
    }
    publish(base, base + r->image_size, k->poke);
    host.alloc = k->alloc;
    host.release = k->release;
    host.config = config;
    if (!((create_fn)(code + r->create))(&s->inner, &host)) return PASS;
    s->destroy = (destroy_fn)(code + r->destroy);
    s->process = (process_fn)(code + r->process);
    return s;
}

int slot_create_hook(void **out, const void *config, const struct core *k)
{
    /* config[8] points to the block at 0x25CE38 (core 1) or 0x2C1AE8 (core 2); its word 3 is the position's file */
    const uint32_t *w = (const uint32_t *)((const uint32_t *)((const uint32_t *)config)[8])[3] + SLOT_HEAD / 4;
    if (w[0] != 0x00584656u) return k->create(out, config);         /* "VFX\0" */
    *out = load(w, config, k);
    return 1;
}

#define MINE(s) ((uint32_t)(s) - (uint32_t)k->win <= WINDOWS * sizeof(struct window))

void slot_destroy_hook(struct window *s, int unused, const struct core *k)
{
    if (!MINE(s)) { k->destroy(s); return; }
    if (!s->process) return;
    s->destroy(s->inner);
    s->process = 0;
}

void slot_process_hook(struct window *s, void *const *desc, const struct core *k)
{
    process_fn f = k->process;
    void *instance = s;
    if (MINE(s)) {
        f = s->process;
        if (!f) return;
        instance = s->inner;
    }
    f(instance, desc);
}
