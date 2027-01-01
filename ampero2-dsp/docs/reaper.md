# Ouvir os efeitos no REAPER antes do pedal

O arquivo `AmperoSlot.clap` traz os seis efeitos de slot como plugins. É o mesmo código-fonte dos `.clo`, com os mesmos botões.

Instalado em `%LOCALAPPDATA%\Programs\Common\CLAP\AmperoSlot.clap`.

## Painel do pedal dentro do REAPER

Funcionou no REAPER do dono em 01/01/2027.

O plugin **Ampero II Stage** abre a janela do simulador (tela, knobs e footswitches) e toca a cadeia montada nela.

1. Na trilha, **FX** > procure **Ampero II Stage**. O painel abre em cerca de 1 segundo, num preset vazio.
2. Toque no **+** > role a lista até **CLONE** > escolha o efeito. Os seis efeitos já estão nos slots 1 a 6.
3. Gire os knobs com a roda do mouse, com - / + ou arrastando.

- **Firmware do painel:** o do seu pedal (`UI-QUAD-v29-SLOT-v2-BOTOES`), porque a v31 ainda não carrega `.clo`.
- **Com som:** só os seis efeitos de slot, em série ou nas duas cadeias. Ligar e desligar, Sync, BPM, saída, nível e PAN valem (o PAN é aproximado).
- **Sem som próprio:** amps, IRs, EQ, efeitos de fábrica, e o T1meL1ne e o B1gSky das categorias DLY e RVB. O sinal passa direto por eles. Volume do patch e ajustes finos do Split e do Mixer também não valem.
- **BPM:** vem do pedal da tela. No parâmetro "BPM" do plugin, escolha **Projeto** para seguir o REAPER.
- **Salvar:** o projeto guarda o som. O pedal simulado (presets, slots) fica em `ampero_mod\plataforma\reaper\instancias`, uma pasta de cerca de 20 MB por trilha.
- **Depende deste computador:** do Python e da pasta do projeto no D:. Sem eles, o som salvo toca, mas o painel não abre.
- **Automação:** os knobs do painel não são automatizáveis. Para isso, use os plugins individuais abaixo.

## Usar os efeitos separados

1. Salve o projeto, feche e abra o REAPER.
2. Na trilha, clique em **FX** e procure por **Ampero Slot**.
3. Use o projeto em 44,1 kHz, a taxa do pedal. Em 48 kHz também funciona; acima disso o plugin não liga.
4. Para tocar ao vivo, arme a trilha e ligue o monitoramento.

| No REAPER | Arquivo para o pedal |
|---|---|
| T1meL1ne | `T1meL1ne Botoes.clo` |
| T1meL1ne Dual | `T1meL1ne Dual.clo` |
| B1gSky | `B1gSky Botoes.clo` |
| T1me+Sky | `T1me+Sky.clo` |
| Chorus | `Chorus.clo` |
| Jul1anna | `Jul1anna.clo` |

## Diferenças de uso

- **Sync:** a figura fica num botão à parte, como "Time (Sync)" ou "Rate (Sync)". O andamento vem do projeto.
- **Bypass do plugin:** equivale a desligar o bloco no pedal; com Trail ligado, a cauda continua.
- **Valores:** anote os ajustes e repita no pedal. Eles não passam sozinhos.

## O que isto não mostra

- Se o pedal de verdade aguenta o preset. O painel mostra a conta de DSP do firmware, não a carga real.
- Amps, IRs e efeitos de fábrica da Ampero.
- Os conversores e o nível de entrada do pedal.

## Efeito novo ou alterado

Feche o REAPER (ele trava o arquivo em uso). No projeto do D:, rode `python -I plataforma/reaper.py` e copie `plataforma\reaper\saida\AmperoSlot.clap` para a pasta acima. Um efeito novo precisa de uma linha em `EFEITOS`, em `plataforma/reaper.py`.

Conferência do painel: `tools/sim/reaper_painel_confere.py` (funções para abrir, clicar e comparar o som).

Conferência dos seis: `python -I tools/sim/reaper_confere.py <plugin.clap> <pasta das capturas do slot_um_efeito.py>`.
