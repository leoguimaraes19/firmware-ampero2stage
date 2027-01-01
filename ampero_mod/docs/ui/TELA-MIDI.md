# MIDI do patch (tela 29) e MIDI do footswitch (tela 28) - V1.7.0
Codigo nosso: `patch/ui/pedal_midi.c`. Visto so no emulador; envio MIDI de verdade nao verificado.
- Tela 29: tratador `0x80E54298` (arq 0x65034, 0x65268), atualiza `0x80E18C3C`, entrada 28. 0x802 voltar, 0x803..0x808 mensagens 1..6, 0x809..0x80B canal/comando/valor, 0x80C escolhida, 0x80D foco. ctx +0x2A0 janela, +0x2A4 mensagem. Dados: `0x80E00E1A(i, u8[3])`.
- Tela 28 (por cima da FS): tratador `0x80E513C4` (0x5BB80, 0x5BC98), atualiza `0x80E0F67C`, entrada 27. ctx `[0x8126870C]`: +0x1F8 janela, +0x1FC footswitch, +0x1FD pagina (0..2). 0x802 titulo/fechar, 0x803/0x804 setas, 0x805..0x807 cartoes, 0x808 foco. Dados: `0x80E00820(fs, pagina, u8[3])`.
- Dados: canal com sinal (-1 desligado, 0..15 = 1..16, 16 = Omni); comando 0..127 = CC, 128 = PC; valor 0..127.
- Igual a fabrica: um salto do knob maior que o limite e ignorado inteiro.
