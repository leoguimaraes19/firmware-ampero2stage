/* VFX effect in a Sound Clone slot (Ampero II Stage V1.7.0). PROTOTYPE: simulator only.
 * The slot's 8840 data bytes are a .clo file: a 0x88-byte header (plataforma/clo.py) and a VFX container v5 whose record is:
 *   struct slot_record, image[image_size] (as it sits in memory), uint16_t reloc[nreloc] (padded to 4). */
#ifndef SLOT_H
#define SLOT_H
#include <stdint.h>
#define SLOT_HEAD    0x88u          /* .clo header; its coefficient counts are zero, so without the loader the factory module is silent while on */
#define SLOT_BYTES   (8840u - SLOT_HEAD)
#define SLOT_ABI     1u
#define SLOT_KNOBS   5              /* Gain, Volume, Bass, Middle, Treble */
#define WINDOW_BYTES 0x4000u
#define WINDOWS      24             /* twice the 12 positions */

struct slot_record {
    uint32_t id, block;             /* must equal the header's */
    uint32_t link_base;             /* byte address the image was linked at */
    uint32_t image_size, nreloc;
    uint32_t create, destroy, process;  /* offsets in 16-bit words from the start of the image */
};
/* reloc: bits 0-12 = offset in 16-bit words; bit 13 = 32-bit data word (else instruction, high half first);
   bit 14 = byte address (else code address, in 16-bit words) */
#define REL_DATA 0x2000u
#define REL_BYTE 0x4000u

struct slot_host { void *(*alloc)(unsigned int); void (*release)(void *); const void *config; };
typedef int  (*create_fn)(void **, const void *);
typedef void (*destroy_fn)(void *);
typedef void (*process_fn)(void *, void *const *);
#endif
