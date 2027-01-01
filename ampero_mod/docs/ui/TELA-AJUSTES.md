# Ajustes do patch (tela 4), parametro dos knobs (tela 6) e pedal de expressao (tela 7) - V1.7.0
Codigo nosso: `patch/ui/pedal_ajustes.c`. Visto so no emulador.
- Tela 4: tratador `0x80E4E30C` (0x654B4, 0x65668), atualiza `0x80E190D0`, entrada 5. 0x802 footswitches (5), 0x803 knobs (6), 0x80A MIDI do patch (29), 0x804..0x806 EXP 1..3 (7), 0x807 foco. ctx +0x2A4 patch.
- Tela 6: tratador `0x80E4E8C8` (0x6660C, 0x66854), atualiza `0x80E1A108`, entrada 16. ctx +0x2C4 knob, +0x2A8 editando, +0x2CD/+0x2CE linhas. Abre segurando o knob na tela Patch.
- Tela 7: tratador `0x80E49DC4` (0x597A8, 0x59F18), atualiza `0x80E0D5D8`, entrada 17. ctx +0x2C4 EXP, +0x2C5 alvo, +0x2FA pagina, +0x2FB paginas (1 para volume/BPM do patch). 0x804..0x806 cartoes, 0x813/0x814 setas.
- Listas iguais nas duas: 0x810, 0x811 (LISTVIEW com 0x13C bytes: +0x20 cores, +0x64 icones, +0xA8 rotulos, +0xEC posicao: -1 nenhum, 0..11 bloco, 12 volume, 13 BPM, 14/15 nivel de entrada), 0x812.
- Toque longo: `AcaoWidget(id)` (0x357A8) tem de ser chamada quando o dedo DESCE; a fabrica acompanha o resto. Chamar ao soltar so da toque curto (era o defeito da tela Patch ate a v14).
- Pisca ao abrir (v15): a atualiza de fabrica da tela 4 ja desenha no fim; as nossas skins tem de entrar ANTES de chamar `AT4_FABRICA`. Vale para toda tela nova.
