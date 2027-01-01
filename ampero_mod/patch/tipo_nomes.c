/* Textos do botao Type do T1meL1ne e do B1gSky. Mesma assinatura dos formatadores de fabrica (ex. exec 0x35D81):
   r0 = destino do texto, s0 = valor do botao. Fora da faixa mostra "Error", como a fabrica. */
static void escreve(char *d, float v, const char *t)
{
    int n = (v >= 0.0f && v < 5.5f) ? (int)(v + 0.5f) : 6;
    while (n--) while (*t++) { }
    while ((*d++ = *t++)) { }
}
void tipo_delay(char *d, float v)  { escreve(d, v, "Digital\0Tape\0Analog\0Reverse\0Ducking\0Dual\0Error"); }
void tipo_reverb(char *d, float v) { escreve(d, v, "Room\0Spring\0Hall\0Bloom\0Cloud\0Shimmer\0Error"); }
