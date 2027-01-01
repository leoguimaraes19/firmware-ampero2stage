# Checklist: suporte para carregar efeitos VFX

Ampero II Stage, firmware V1.7.0. Situação em 31/12/2026.

- [x] = feito e conferido **no computador** (simulador ou emulador), salvo quando o item diz "no pedal"
- [ ] = falta fazer ou falta provar

**Resumo:** o carregador está aprovado no simulador e **executou o primeiro efeito (Gain) no pedal** em 31/12/2026. A troca repetida, os dois núcleos e 10 minutos de uso também passaram, na v29.

## 1. Formato do efeito

- [x] Efeito compilado do `.c` para um arquivo `.vfx` com identificação do aparelho, versão e CRC-32
- [x] O mesmo arquivo serve aos dois núcleos do DSP
- [x] Código relocável: roda em qualquer uma das janelas de memória
- [x] Limite de 8.704 bytes por efeito, conferido ao empacotar
- [x] `.vfx` embalado num `.clo`, o formato de arquivo do Sound Clone

## 2. Envio e armazenamento no pedal

- [x] Formato do `.clo` e do CRC dele decifrados
- [x] **No pedal:** o Ampero II Editor importou o `VFX Gain.clo` (seu relato, 30/12/2026)
- [x] O receptor USB original grava o arquivo sem alterar nenhum byte
- [x] O arquivo continua no slot depois de religar
- [x] Pedaço perdido é pedido de novo; arquivo com soma errada não é gravado
- [x] O MCU original manda os 8.840 bytes ao DSP sem alteração
- [x] **No pedal:** os dois arquivos continuam nos slots depois de religar (seu relato, 31/12/2026)

## 3. Carregador no DSP

- [x] Reconhece a marca `VFX` num slot de Sound Clone
- [x] Slot com captura comum segue para o módulo de fábrica, com som idêntico
- [x] Confere versão, tamanhos, aparelho, tipo, CRC e endereços antes de executar
- [x] Arquivo recusado: o bloco deixa o som passar
- [x] Copia o código para a memória DDR, ajusta os endereços e executa
- [x] 24 janelas de 16 KB por núcleo, o dobro das 12 posições da cadeia
- [x] Vários efeitos ao mesmo tempo
- [x] Devolve a memória ao trocar de efeito
- [x] Sequência de limpeza do cache escrita, na ordem certa
- [x] **No pedal:** 10 trocas de efeito, todas certas (31/12/2026); nenhum sinal de cache velho

## 4. Integração no firmware

- [x] Ligado à fábrica de módulos dos dois núcleos
- [x] Carregador com 1.980 bytes, uma cópia para os dois núcleos
- [x] Coube sem mudar o tamanho do firmware e sem tirar outro efeito de fábrica
- [x] Gerador recusa a imagem se os bytes originais não baterem
- [x] Arquivo pronto: `UI-FS-v6-TIPOS-SLOT-v1-TESTE.bin` (SHA-256 começa com `E77E129E`)
- [x] Carregador sobre a v29 (31/12/2026): `UI-QUAD-v29-SLOT-v1-TESTE.bin` (SHA-256 começa com `D22B357E`), com o Sync do T1meL1ne corrigido. Aprovado no simulador. **No pedal (31/12/2026):** ligou, o Sync funcionou e o VFX Gain também
- [x] Botões próprios de cada `.clo` (31/12/2026): `UI-QUAD-v29-SLOT-v2-BOTOES-TESTE.bin` (SHA-256 começa com `E7B60C74`). Aprovado no emulador, no simulador e **no pedal (31/12/2026)**
- [ ] Carregador sobre a v30 (bloco T1me+Sky)

## 5. Efeitos

| Efeito | Tamanho | Tocou pelo carregador | `.clo` pronto |
|---|---|---|---|
| Gain | 1.792 bytes | sim, dois núcleos | sim |
| B1gSky | 4.268 bytes | sim, dois núcleos | sim |
| T1meL1ne | 5.368 bytes | sim, dois núcleos | sim (31/12/2026), testado no pedal |
| Tremolo (exemplo) | 2.172 bytes | sim, dois núcleos | **não** |

- [x] Gerar o `.clo` do T1meL1ne: `T1meL1ne.clo` (SHA-256 começa com `419EAA73`), seis tipos nos dois núcleos, no simulador
- [x] T1meL1ne pelo slot no pedal: igual ao da categoria DLY (31/12/2026)
- [x] Tap tempo no slot: `T1meL1ne Tap.clo` (SHA-256 começa com `82D0596D`), 11 figuras, no simulador (31/12/2026)
- [x] `T1meL1ne Tap.clo` no pedal (31/12/2026)
- [x] `T1meL1ne Botoes.clo` (`430EE971`) e `B1gSky Botoes.clo` (`FF0FFA40`), só para o firmware SLOT-v2-BOTOES, no simulador e no pedal (31/12/2026)
- [x] Chorus novo, `Chorus.clo` (`BE829A7F`), com botões próprios e quatro tipos, no simulador (31/12/2026)
- [ ] `Chorus.clo` no pedal: ficha no fim do roteiro
- [x] T1meL1ne e B1gSky num só arquivo, `T1me+Sky.clo` (`34B0256B`), com 12 botões, no simulador e no emulador (01/01/2027)
- [ ] `T1me+Sky.clo` no pedal: ficha no fim do roteiro
- [x] Delay duplo, `T1meL1ne Dual.clo` (`FF342114`): tipo, tempo e Sync próprios para cada delay, no simulador e no emulador (01/01/2027)
- [x] Vibrato/chorus inspirado no Julianna, `Jul1anna.clo` (`71A4AE10`), no simulador e no emulador (01/01/2027)
- [x] `Jul1anna.clo` no pedal: todos os itens da ficha passaram e o som agradou (relato do dono, 01/01/2027)
- [ ] `T1meL1ne Dual.clo` no pedal: ficha no fim do roteiro
- [ ] Conferir as caudas completas do B1gSky (só o começo foi comparado)

## 6. Testes repetidos hoje

- [x] Carregador, núcleo 1: quatro efeitos juntos, amostras idênticas às do computador
- [x] Carregador, núcleo 2: o mesmo teste
- [x] 20 arquivos ruins, todos recusados
- [x] 30 trocas seguidas, com toda a memória devolvida
- [x] Envio USB e entrega ao DSP, com o código original do MCU
- [x] `B1gSky.clo` e a imagem do firmware refeitos a partir dos fontes: idênticos aos guardados

## 7. Falta provar no pedal

Passo a passo em [roteiro-carregador.md](roteiro-carregador.md).

- [x] O pedal entra no modo de recuperação (MODE + 6 + 7), com firmware que funcionava
- [x] Regravar por esse modo (31/12/2026)
- [x] Sem o carregador, o bloco fica mudo ligado e passa o som desligado (31/12/2026)
- [x] Ligar com o firmware do carregador (31/12/2026)
- [x] Gain muda o volume, como na tabela do roteiro (31/12/2026)
- [x] Presets e efeitos de sempre soam como antes, na v29 com carregador (31/12/2026)
- [ ] Sound Clone comum no pedal com o carregador: sem relato
- [x] Trocar de efeito 10 vezes sem erro (31/12/2026)
- [x] Efeitos nos dois núcleos, com dois blocos Sound Clone (31/12/2026). O pedal recusa o terceiro por falta de DSP
- [x] Uso de 10 minutos com outros efeitos, trocas de preset e religar (31/12/2026)
- [ ] Memória usada está mesmo livre: nenhum sinal de problema no uso, mas não foi medido (looper, IR e NAM juntos não foram testados)
- [ ] Carga real do processador: não medida
- [x] Firmware e `.clo` com botões próprios: todos os itens da ficha (31/12/2026)
- [ ] Pedal de expressão e MIDI nos botões próprios: não testados

## 8. Ainda não implementado

- [ ] Categoria própria: os efeitos aparecem em Sound Clone
- [x] Nome dos botões: feito no firmware SLOT-v2-BOTOES, aprovado no pedal. O editor do computador continua com Gain, Volume, Bass, Middle e Treble
- [x] Mais de cinco botões: até 12 por efeito, no firmware SLOT-v2-BOTOES, aprovado no pedal com oito e no emulador com doze
- [ ] Slots próprios: os 30 slots são divididos com as capturas
- [ ] Efeitos que usam o sinal seco ou processamento em segundo plano: o empacotador recusa
- [x] Ouvir os efeitos no REAPER antes do pedal: plugin `AmperoSlot.clap`, ver `docs/reaper.md` (01/01/2027)
- [x] Painel do simulador dentro do REAPER, tocando os efeitos de slot: plugin Ampero II Stage (01/01/2027, REAPER separado)
- [x] Painel aberto pelo dono no REAPER dele: funcionou (relato de 01/01/2027, sem detalhes)
- [ ] Gerar o `.clo` pela página da plataforma: hoje é por linha de comando
- [ ] Comandos VFX próprios por USB (0x1000 a 0x1003)

## Onde está cada parte

Pasta `<repo>\ampero_mod`:

| Parte | Arquivo |
|---|---|
| Carregador | `target\ampero2-stage\slot\loader.c`, `slot.h`, `slot_adapter.c` |
| `.c` para `.vfx` | `plataforma\slot.py` |
| `.vfx` para `.clo` | `plataforma\clo.py` |
| Gerador da imagem | `patch\patch_slot.py` |
| Testes do DSP | `tools\sim\slot_e2e.py`, `slot_um_efeito.py`, `clo_fabrica_sim.py` |
| Testes do MCU | `tools\sim\clo_usb_sim.py`, `slot_usb_sim.py` |
| Detalhes técnicos | `docs\firmware-map.md`, seções 2h a 2k |
