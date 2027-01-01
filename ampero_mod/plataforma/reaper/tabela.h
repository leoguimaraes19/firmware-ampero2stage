struct botao { const char *nome, *un; const char *const *op; };
struct efeito { const char *id, *nome, *clo; const struct vfx_effect *d; const struct botao *b; };
extern const struct efeito EFEITOS[NEFEITOS];
