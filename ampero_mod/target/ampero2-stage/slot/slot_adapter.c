/* The adapter, without firmware addresses: one image serves both cores, the loader passes the allocator. */
#include "slot.h"
static void *(*host_alloc)(unsigned int) = (void *(*)(unsigned int))1;     /* not zero: keeps the image free of .bss */
static void (*host_release)(void *) = (void (*)(void *))1;
#define AMPERO_MALLOC host_alloc
#define AMPERO_FREE   host_release
#ifndef AMPERO_RAW              /* RAW: the .clo describes its own knobs and the MCU sends all of them in their own ranges */
#define AMPERO_KNOBS  SLOT_KNOBS
#endif
#include "../adapter.c"

int slot_create(void **out, const void *arg)
{
    const struct slot_host *h = arg;
    host_alloc = h->alloc;
    host_release = h->release;
    return vfx_create(out, h->config);
}
