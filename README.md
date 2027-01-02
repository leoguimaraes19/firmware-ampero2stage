# firmware-ampero2stage

*Unofficial tools, emulator and patches for the Hotone Ampero II Stage, firmware V1.7.0 only. It adds a loader that runs native VFX effects from `.clo` files. No Hotone firmware is included. Most of the documentation is in Brazilian Portuguese.*

Ferramentas para analisar, modificar e simular o firmware **V1.7.0 da Hotone Ampero II Stage**, com suporte a efeitos VFX carregados por arquivo `.clo`, sem regravar o firmware a cada efeito.

> **Modelo:** tudo aqui foi feito e testado na Ampero II **Stage**. Não use na Ampero II Stomp nem em outra versão de firmware: os endereços só valem para a V1.7.0 da Stage.

> **Risco:** gravar firmware modificado pode inutilizar o pedal. A recuperação (MODE + 6 + 7 ao ligar, com USB) funcionou com o pedal em bom estado; **nunca foi testada com um firmware que não liga**.

O repositório **não contém firmware da Hotone**. Você fornece o arquivo oficial.

## Começar (Windows)

Precisa de Python 3.12 e Git.

```powershell
pip install -r requirements.txt
```
```powershell
python -I preparar.py "C:\caminho\Ampero II Stage Firmware V1.7.0.bin"
```

O preparador confere o sha256 do firmware, baixa o emulador e a especificação VFX e extrai o que as ferramentas usam. Não fala com o pedal.

| Para | Também precisa de |
|---|---|
| Compilar efeitos e rodar o simulador do DSP | CrossCore Embedded Studio 3.1.0 (Analog Devices), em `C:\analog\cces\3.1.0` |
| Testes no computador e plugins do REAPER | Zig 0.14.1, em `C:\Tools\zig-x86_64-windows-0.14.1` ou na variável `ZIG` |
| Scripts do Ghidra | Ghidra 12.1 e Java 21 |

## Gerar o firmware

```powershell
python -I gerar_firmware.py "C:\caminho\Ampero II Stage Firmware V1.7.0.bin" UI-QUAD-v29-SLOT-v2-BOTOES saida.bin
```

| Delta | O que traz | Situação |
|---|---|---|
| `UI-QUAD-v29-SLOT-v2-BOTOES` | Interface nova, carregador de `.clo` e botões próprios por efeito | Gravado e testado num pedal |
| `UI-QUAD-v29-SLOT-v2-VFX-SHARC` | O `UI-QUAD-v29-SLOT-v2-BOTOES`, com efeitos `.vfx` nos próprios blocos (MOD, DLY, RVB...), conforme a especificação VFX, instalados por USB ou Bluetooth | **Só no emulador, nunca gravado num pedal** |
| `UI-QUAD-v29-SLOT-v2-VFX-USB-BT` | Versão anterior da de cima: só aceita efeitos com o nome antigo do alvo, `ampero2-stage` | **Só no emulador, nunca gravado num pedal** |
| `UI-QUAD-v29-SLOT-v2-VFX` | Mais antiga: além disso, só aceita a instalação por Bluetooth | **Só no emulador, nunca gravado num pedal** |
| `UI-QUAD-v31` | Interface mais nova, sem o carregador de `.clo` | Só no emulador |

O primeiro gera o arquivo de sha256 `e7b60c740ab714649fecc5640bcb888d6e0cd60ee0d6bc8a46b5ad350f40e853`. Antes de gravar, leia [GRAVAR.md](GRAVAR.md).

## Efeitos `.vfx` (especificação)

Com o firmware `UI-QUAD-v29-SLOT-v2-VFX-SHARC`, o efeito é um `.vfx` da [especificação VFX](https://github.com/tonefx-hub/vfx-guitar-plugin-spec), enviado por USB ou Bluetooth e listado no bloco dele, no grupo "VFX". O slot de Sound Clone é só o lugar onde ele fica guardado. O SDK compila com o alvo `ampero-sharc`, sem o CCES (até 01/01/2027 ele se chamava `ampero2-stage`; este firmware aceita os dois nomes, então os `.clo` da pasta continuam valendo):

```sh
vfx-sdk build meu-efeito
vfx-sdk install meu-efeito --target ampero-sharc --slot 30
```

O patch é `ampero_mod/patch/patch_vfx_spec.py`; os testes, `ampero_mod/tools/sim/vfx_spec_sim.py` e `ampero_mod/tools/sim/vfx_dsp`.

## Efeitos em arquivo `.clo` (formato anterior)

As fontes ficam em `ampero_mod/efeitos` e os arquivos prontos em `ampero_mod/efeitos/clo`. Importe o `.clo` pelo editor da Hotone, num slot vazio de Sound Clone.

| Arquivo | Efeito | No pedal |
|---|---|---|
| `T1meL1ne Botoes.clo` | Delay, seis tipos, com Sync | testado |
| `B1gSky Botoes.clo` | Reverb, seis tipos | testado |
| `Jul1anna.clo` | Vibrato e chorus | testado |
| `T1meL1ne Dual.clo` | Dois delays independentes | falta testar |
| `T1me+Sky.clo` | Delay e reverb no mesmo bloco | falta testar |
| `Chorus.clo` | Chorus, ensemble, vibrato, flanger | falta testar |

Para montar um efeito, dentro de `ampero_mod` (precisa do CCES e do Zig):

```powershell
python -I plataforma\slot.py efeitos\chorus.c chorus.vfx obra botoes
```
```powershell
python -I plataforma\clo.py chorus.vfx Chorus.clo
```

Os arquivos sem "Botoes" que também estão na pasta (`T1meL1ne`, `T1meL1ne Tap`, `B1gSky`, `VFX Gain`) são anteriores aos botões próprios.

## Emulador e REAPER

```powershell
.\abrir_emulador.cmd "C:\caminho\saida.bin"
```

Mostra a tela, os knobs e os footswitches do pedal. Roda a interface, sem som.

```powershell
python -I ampero_mod\plataforma\reaper.py
```

Gera `AmperoSlot.clap`, com os seis efeitos como plugins. O plugin **Ampero II Stage**, que abre o painel do pedal dentro do REAPER, também é compilado, mas precisa de `plataforma/reaper/pedal/`, um estado do pedal simulado que contém firmware e por isso não vem aqui. **Ainda não há script que o recrie.** Ver [reaper.md](ampero2-dsp/docs/reaper.md).

## Onde está cada coisa

| Pasta | Conteúdo |
|---|---|
| `ampero_mod/tools` | Descompactar e remontar (`unpack`, `repack`, `delta`), LZO, extração do DSP, mapas do MCU, scripts do Ghidra |
| `ampero_mod/tools/analise` | Desmontagem e buscas no MCU |
| `ampero_mod/tools/sim` | Emulador da interface, simulador do DSP e testes |
| `ampero2-dsp/tools/sdis.py` | Desmontador SHARC+ (usa o `elfdump` do CCES; rode antes `ampero2-dsp\probe\probe.bat`) |
| `ampero_mod/patch` | Fontes dos patches e da interface |
| `ampero_mod/target` | Carregador e adaptador do DSP |
| `ampero_mod/plataforma` | Montagem de efeitos, `.clo` e plugins |
| `ampero_mod/deltas` | Diferenças sobre o firmware oficial |

Documentos: [guia](ampero_mod/docs/GUIA-AMPERO2.md), [mapa do firmware](ampero_mod/docs/firmware-map.md), [mapa do DSP](ampero2-dsp/docs/firmware-map.md) e [checklist do carregador](ampero2-dsp/docs/checklist-carregador-vfx.md).

## Limites

- Os patches de `ampero_mod/patch` foram aplicados em sequência, sobre imagens intermediárias. Os deltas são o caminho pronto do firmware oficial ao resultado.
- Alguns testes de `tools/sim/testes` usam capturas e estados do pedal simulado que não estão aqui.
- Os documentos citam pastas de trabalho (`<temp>`) que não fazem parte do repositório.

## Segurança

Um `.clo` é código nativo: roda no DSP sem isolamento. Só importe arquivos de quem você confia, ou monte os seus a partir das fontes.

## Licença

Código, patches, efeitos e documentos deste projeto: [MIT](LICENSE), sem garantia de nenhum tipo. A licença não cobre o firmware da Hotone nem os itens de [TERCEIROS.md](TERCEIROS.md).

Projeto independente, sem ligação com a Hotone. Gravar firmware modificado pode afetar a garantia do pedal.
