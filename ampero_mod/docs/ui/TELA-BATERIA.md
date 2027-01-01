# Bateria (tela 15) e troca de banco no modo Stomp (tela 9) - V1.7.0
Codigo nosso: `patch/ui/pedal_bateria.c`. Visto so no emulador.
## Tela 15
- Tratador `0x80E47F00` (literais 0x53EC4, 0x542D4), atualiza `0x80E07C90`, entrada 12 da tabela, contexto `[0x81267E74]`.
- ctx: +0x2A0 janela, +0x2A9 editando, +0x2AB item em foco (0 voltar, 1 tocar, 2 lista, 3 BPM, 4 volume, 5 sincronia), +0x2AC BPM (40..300), +0x2AE tocando, +0x2AF sincronia, +0x2B0 volume (0..100), +0x2B1 ritmo.
- 0x801 BPM, 0x802 volume, 0x803 voltar, 0x804 tocar, 0x805 sincronia, 0x806 moldura de foco (muda de lugar), 0x808 lista de 100 ritmos.
- Knobs: Menu move o foco; 1 BPM, 2 volume, 3 sincronia, Volume abre a tela 12.
## Tela 9
- Tratador `0x80E4E62C` (literais 0x659CC, 0x65B00), atualiza `0x80E1954C`, entrada 9. Abre com os footswitches 6/7 no modo Stomp.
- ctx: +0x2A0 janela, +0x2A8 patch atual, +0x2AA banco mostrado (0..59). 0x801 anterior, 0x802 proximo, 0x803..0x807 patches, 0x808 banco. Escolher um patch volta para a Cadeia.
