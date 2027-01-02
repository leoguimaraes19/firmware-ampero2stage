# Gravar o firmware no pedal

Vale só para a **Ampero II Stage com firmware V1.7.0**. Gravar substitui o firmware inteiro.

**O risco que resta:** se o pedal não ligar depois, a saída é o modo de recuperação. Ele funcionou num pedal em bom estado, mas nunca foi testado com um firmware que não liga. Se não aceita esse risco, use só o emulador e os plugins do REAPER.

## Antes

1. Tenha à mão o firmware **oficial** V1.7.0, para voltar.
2. Faça backup dos presets pelo Ampero II Editor.
3. Gere o arquivo com `gerar_firmware.py` e confira:

```powershell
Get-FileHash saida.bin
```

Para `UI-QUAD-v29-SLOT-v2-BOTOES`, o resultado tem de ser `E7B60C740AB714649FECC5640BCB888D6E0CD60EE0D6BC8A46B5AD350F40E853`. Se for outro, não grave.

`UI-QUAD-v29-SLOT-v2-VFX-SHARC` **nunca foi gravado num pedal**. O gerador tem de imprimir, para a imagem descompactada, o sha256 `0f31c84390e5bdff31816984617afe7f36cc7eba619d133f9274dacd6446616c`.

Não use os anteriores: o `UI-QUAD-v29-SLOT-v2-VFX-USB-BT` só aceita o nome antigo do alvo (`ampero2-stage`), que o SDK deixou de usar, e o `UI-QUAD-v29-SLOT-v2-VFX`, além disso, só responde por Bluetooth.

## Gravar

1. Desligue o pedal, com o cabo USB conectado ao computador.
2. Segure **MODE + 6 + 7** e ligue.
3. No Ampero II Editor, abra **Firmware Update** e escolha o arquivo.
4. Não desligue nem solte o cabo até terminar.
5. Ligue normalmente e confira os presets e o som, com o volume baixo.

## Depois

- Importe os `.clo` com "Botoes" no nome, `Jul1anna`, `Chorus`, `T1me+Sky` e `T1meL1ne Dual` **só com este firmware**: em outro, os botões ficam errados.
- Importe em slots vazios. Trocar o arquivo de um slot já usado num preset deixa valores errados no bloco.
- Cabem até dois blocos Sound Clone por preset.
- Não passe o Feedback dos delays de 70: perto de 100, os ecos podem crescer.

## Primeiro teste do `UI-QUAD-v29-SLOT-v2-VFX-SHARC`

Com o volume baixo, parando no primeiro problema:

1. O pedal liga, os presets de fábrica tocam, e os `.clo` já instalados continuam nos presets que os usam.
2. `vfx-sdk install --target ampero-sharc --list` mostra os 30 slots, com o pedal ligado por USB.
3. Instale um efeito simples (modelo `gain`) num slot vazio. Ele aparece em FREQ, grupo "VFX", e não em Clone.
4. Use-o num preset vazio, mexa no botão, salve, troque de preset e religue.
5. Repita com `tremolo` e `delay`; depois vários efeitos no mesmo preset, anotando a carga que a tela mostra.
6. Anote estalos ao trocar de efeito e confira se o editor da Hotone ainda abre com um efeito VFX no preset.

## Voltar

Repita a gravação com o firmware oficial. Os blocos que usam esses arquivos deixam de funcionar como antes, porque o carregador sai junto.

## Não testado

Pedal de expressão e MIDI nos botões próprios; looper, IR e NAM junto com um efeito do slot; captura comum de Sound Clone com o carregador; carga real do processador.
