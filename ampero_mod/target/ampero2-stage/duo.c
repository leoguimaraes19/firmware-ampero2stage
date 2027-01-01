/* Um bloco que toca dois efeitos que ja estao no pedal: T1meL1ne (DLY 17) e, em seguida, B1gSky (RVB 12).
 * Os enderecos vem das tabelas da fabrica, lidos na hora; nada do codigo dos dois e copiado. Aplicado por patch/patch_duo.py. */
#ifndef NUCLEO2
#define NUCLEO2 0u              /* 0x07FEF928 no nucleo 2 */
#endif
#define TAB(base, i) (*(const unsigned int *)((base) + NUCLEO2 + 4u * (i)))
#define D_CREATE  TAB(0x8061F068u, 17)
#define D_DESTROY TAB(0x8061F0E8u, 17)
#define D_PROCESS TAB(0x8061F168u, 17)
#define R_CREATE  TAB(0x8061F1E8u, 12)
#define R_DESTROY TAB(0x8061F220u, 12)
#define R_PROCESS TAB(0x8061F258u, 12)
typedef int (*create_t)(void **, const void *);
typedef void (*destroy_t)(void *);
typedef void (*process_t)(void *, void *const *);
#define MALLOC ((void *(*)(unsigned int))AMPERO_MALLOC)
#define FREE   ((void (*)(void *))AMPERO_FREE)

struct duo { void *d, *r; };

int vfx_create(void **out, const void *config)
{
    struct duo *p = MALLOC(sizeof *p);
    if (!p) return 0;
    if (((create_t)D_CREATE)(&p->d, config)) {
        if (((create_t)R_CREATE)(&p->r, config)) {
            *out = p;
            return 1;
        }
        ((destroy_t)D_DESTROY)(p->d);
    }
    FREE(p);
    return 0;
}

void vfx_destroy(void *inst)
{
    struct duo *p = inst;
    ((destroy_t)R_DESTROY)(p->r);
    ((destroy_t)D_DESTROY)(p->d);
    FREE(p);
}

/* botoes do bloco: 0 Mix, 1 Time, 2 Feedback, 3 tipo do delay, 4 Tone do delay, 5 Mod (dos dois), 6 tipo do reverb,
 * 7 Mix do reverb, 8 Decay, 9 Tone do reverb, 10 Sync, 11 Trail */
void vfx_process(void *inst, void *const *desc)
{
    struct duo *p = inst;
    const float *k = desc[4];
    float b[8];
    void *d[7];
    int i;
    for (i = 0; i < 7; i++) d[i] = desc[i];
    d[4] = b;
    b[0] = k[0]; b[1] = k[1]; b[2] = k[2]; b[3] = k[3]; b[4] = k[5]; b[5] = k[4]; b[6] = k[10]; b[7] = k[11];
    ((process_t)D_PROCESS)(p->d, d);
    b[0] = k[7]; b[1] = 20.0f; b[2] = k[8]; b[3] = k[6]; b[4] = k[9]; b[5] = k[5]; b[6] = k[11];
    ((process_t)R_PROCESS)(p->r, d);
}
