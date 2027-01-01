# Ampero II Stage: guia para criar efeitos e mods

Atualizado em 30/12/2026. Base: firmware oficial V1.7.0 mais o mod de roteamento **DIVISAO-v6**.
Detalhes e evidências: [firmware-map.md](firmware-map.md) (efeitos) e [../PLANO_MOD_ROTEAMENTO.md](../PLANO_MOD_ROTEAMENTO.md) (roteamento).
Todos os endereços valem **só** para a V1.7.0. Todos os comandos rodam na pasta `ampero_mod`.

## 1. Regras de segurança

1. Gravar substitui o firmware inteiro. Só grave no seu próprio pedal, pelo editor da Hotone, por USB, com backup dos presets.
2. **Recuperação oficial:** com o pedal desligado e o USB conectado, segurar **MODE + 6 + 7**, ligar, abrir o Ampero II Editor, Firmware Update e escolher o arquivo. Entrar no modo e regravar por ele funcionou num pedal em bom estado (31/12/2026). **Com um firmware que não liga, nunca foi testado.** Detalhes: `docs/firmware-map.md`, seção 2j.
3. Conferir os bytes originais antes de alterar e recusar se não baterem. Não reaproveitar endereços de outra versão.
4. Separar no relato: verificado no computador/simulador, verificado no pedal, não verificado.
5. Efeito é código nativo sem isolamento: não carregar arquivo de origem desconhecida.

## 2. Como ler este guia

- É o caderno de trabalho do projeto, em ordem de descoberta. Trechos antigos podem ter sido superados pelos mais novos.
- "O dono" é o dono do pedal usado nos testes. "Relato do dono" quer dizer testado no pedal, não só no simulador.
- Os nomes `...-TESTE.bin` são imagens de trabalho que não estão no repositório; as prontas saem de `deltas/`.
- Efeito novo deve aparecer **na categoria certa, com nome correto e parâmetros identificados**.

## 3. Ferramentas e pastas

| O quê | Onde |
|---|---|
| Especificação VFX (não apagar; o build usa) | `..\_vfx_spec\vfx-guitar-plugin-spec` |
| Compilador SHARC (CrossCore Embedded Studio 3.1.0, exige licença da Analog Devices) | `C:\analog\cces\3.1.0` |
| Zig 0.14.1 (testes no PC; variável `ZIG`) | `C:\Tools\zig-x86_64-windows-0.14.1\zig.exe` |
| Ghidra 12.1.4 com extensão SHARC (decodifica só parte do SHARC+) | `C:\Tools\ghidra_12.1.4_PUBLIC` |
| Firmware extraído do oficial | `extraido_v170\` |

## 4. O pedal por dentro

- MCU i.MX RT1052 (telas, presets, USB) + ADSP-21573 com **dois núcleos SHARC+** (áudio; chip deduzido do mapa de memória em 31/12/2026). Os dois núcleos executam efeitos: **alterar sempre os dois**.
- Container `HTFW`: imagem LZO1X a partir de 0x9C; 6 seções com CRC16/MODBUS. Seção MCU no offset 0; DSP em `0x5117C0`.
- MCU: **dois blocos de código**. Offsets `0x1C..0x4C388` rodam em `offset − 0x1C` (presets, gravação, Copy/Paste); o resto em `offset + 0x80DB3AD0` (telas). A tela chama o 1º bloco por atalhos `movw ip; movt ip; bx ip` (~`0x4CA90`).
- DSP: byte = `0x80A00000 + (SW − 0x800000) * 2`. No ELF o código está na ordem da instrução; na memória cada par de bytes é invertido. **Inverter código, nunca dados.**
- Fluxos LDR dentro da seção DSP: núcleo 1 `0x2928..0x5E5C78`, núcleo 2 `0x5E5C78..0xB14CDC`.

### Contrato de um módulo

- `int create(void **out, config)` (retorna 1), `destroy(inst)`, `process(inst, desc)`.
- `desc[0]` áudio: 32 quadros estéreo intercalados L R, no próprio buffer; `desc[3]` 44100; `desc[4]` floats dos botões, nas unidades da tela; metade baixa de `desc[5]` = ligado.
- **`process` é chamado mesmo com o bloco desligado**: o efeito precisa deixar o sinal passar.

### Memória

| | Núcleo 1 | Núcleo 2 |
|---|---|---|
| `malloc` / `free` | `0x8F70C0` / `0x8F6A2A` | `0xA83BF2` / `0xA83584` |
| Heap DDR (tabela) | 80,7 MB | 124,6 MB |
| Heap L2 | 81.912 bytes | 81.912 bytes |

Limite de trabalho: **700.000 bytes por instância**. Delays de fábrica usam 0,7 a 8,5 MB; reverbs, 0,19 a 0,51 MB. O consumo no boot (looper, IR, NAM) não foi medido.

## 5. Categorias e tabelas

Tabelas de `create` / `destroy` / `process` no núcleo 1. **Núcleo 2 = endereço + `0x07FEF928`.** O índice DSP é a posição na categoria.

| Cat. | Menu | Efeitos | Tabelas (núcleo 1) |
|---|---|---|---|
| 0 | DYN | 20 | `0x8061DC88` / `DCD8` / `DD28` |
| 1 | FREQ | 46 | `0x8061DD78` / `DE40` / `DF08` |
| 2 | WAH | 13 | `0x8061DFD0` / `E008` / `E040` |
| 3 | DRV | 39 | `0x8061E078` / `E118` / `E1B8` |
| 4 | AMP | 93 | `0x8061E258` / `E3D0` / `E548` |
| 5 | PREAMP | 73 | `0x8061E6C0` / `E848` / `E9D0` |
| 6 | CAB | 68 | `0x8061EB58` / `EC68` / `ED78` |
| 8 | EQ | 10 | `0x8061EE88` / `EEB0` / `EED8` |
| 9 | MOD | 30 | `0x8061EF00` / `EF78` / `EFF0` |
| 10 | DLY | 32 | `0x8061F068` / `F0E8` / `F168` |
| 11 | RVB | 14 | `0x8061F1E8` / `F220` / `F258` |

Nomes e índices de cada efeito: `categories_v170.json`.

## 6. Onde colocar o código

Não há espaço livre reservado: um efeito novo **ocupa o trecho de um efeito de fábrica** cujo código ninguém de fora chama.

```
python -I tools/analise/xrefs_regioes.py <image.bin> <categoria 3|9|11>
```

| Trecho sem referências de fora | Tamanho por núcleo | Núcleo 1 (SW) | Núcleo 2 (SW) |
|---|---|---|---|
| Tube Clipper (DRV, índice 8) | 3046 | `0x85C3A6..0x85C999` | `0x9F5056..0x9F5649` |
| Behemoth M (DRV, índice 36) | 5056 | `0x84321D..0x843BFD` | `0x9DBECD..0x9DC8AD` |

- Também sem referências: drives de índice 6, 21 e 31, e vários de MOD (ex.: Flanger, índice 6, 7310 bytes; repetir a análise antes de usar).
- **Não sobrescrever reverbs**: eles compartilham rotinas entre si.
- A análise não enxerga endereços calculados em execução.
- Tabelas sem folga: hoje não dá para **acrescentar** item no menu, só **substituir** um. Acrescentar exigiria mover as tabelas do DSP e ampliar as do MCU (nunca tentado).

## 7. Nome e botões (MCU)

- ID do efeito = `tipo << 24 | n`. O preset guarda o ID; o MCU manda ao DSP o índice.
- Matriz `[grupos][70]` por categoria (linha `0x118`): IDs; depois passo, mínimo, máximo, padrão e nomes dos botões. Matriz de passo = matriz de nomes − `4*0x118`.
- Reverb: IDs `0x80E8C6A4`, nomes `0x80E8CF20`. MOD: IDs `0x80E80894`, nomes `0x80E854F0`. Delay: IDs `0x80E6C590`.
- Cada efeito tem 4 vetores de floats (passo, mínimo, máximo, padrão, `n` cada), seguidos dos `n` ponteiros de nomes.
- Listar parâmetros: `python -I tools/analise/mcu_params.py <endereço hex da matriz de ID>`.
- Nome do efeito: o texto está na flash (o ponteiro fica em RAM comprimida). Trocar no lugar; cabe o tamanho original mais a sobra de alinhamento em 4 bytes (até 3 letras). Máximo por categoria: DRV/RVB 15, MOD/DLY 19. Nomes maiores exigiriam recomprimir os dados de boot (não feito, risco maior). Nome mais longo que o original ainda não testado no pedal.
- Nome de botão: apontar para um texto que já existe (`Type`, `Tone`, `Mix`, `Decay`...).
- Manter a **mesma quantidade de botões** do efeito substituído. Tudo isso muda a seção do MCU, o que aumenta o risco.
- O editor do computador não é alterado.

## 8. Receita para um efeito novo

1. Escrever o efeito portátil em C em `efeitos\` (`reverb.c` é o modelo; 44100 Hz; sem bibliotecas; conferir `traits` de cauda e Trail).
2. Testar no PC: `python -I ..\_vfx_spec\vfx-guitar-plugin-spec\tools\check.py efeitos\<efeito>.c`
3. Escolher categoria, efeito a substituir (nome e botões) e trecho de código (seções 6 e 7).
4. Gerar a base: `python -I tools/unpack.py "patch\Ampero II Stage Firmware V1.7.0 DIVISAO-v6-TESTE.bin" <pasta>\v6`
   (`image.bin` esperado: SHA-256 `2e46c1d641591c26a2c7e29667539d38963a82a80bd1c95008d7e384101b413d`).
5. Aplicar o patch (copiar `patch_vfx_rvb.py` como modelo para categoria própria, ou `patch_vfx_gain.py` para pôr num drive):
   `python -I patch\patch_vfx_rvb.py <pasta>\v6\image.bin <pasta>\novo.bin <pasta>\b`
6. Simular (precisa de `ZIG`): `python -I tools\sim\vfx_e2e.py <pasta>\novo.bin <pasta>\sim <efeito.c>`
   Variáveis: `RAW=1 CAT=11 IDX=12 BLOCOS=192`. Para outra categoria, acrescentar a tabela em `TAB` e o programa de botões em `botoes()`.
7. Empacotar: `python -I tools\repack.py "patch\...DIVISAO-v6-TESTE.bin" <pasta>\novo.bin "patch\<nome>.bin"`
8. Desempacotar o resultado e comparar com `novo.bin`; anotar o SHA-256 e quais seções mudaram.
9. Pedir autorização. No pedal: ligar em volume baixo; conferir preset comum, nome e botões, footswitch, cauda e vários blocos.

### Adaptador (`target\ampero2-stage\adapter.c`)

- Sem opção: botão 0..100 é mapeado para a faixa do parâmetro. Com `-DAMPERO_RAW`: o valor da tela passa direto (faixas próprias).
- `AMPERO_MALLOC` / `AMPERO_FREE` recebem os endereços de cada núcleo.
- Partir sempre da v6 significa que o arquivo novo só tem o que está na lista: para juntar efeitos, usar a plataforma.

### Plataforma local (o caminho normal)

`plataforma\iniciar.cmd` abre `http://127.0.0.1:8766`: editar ou importar o `.c` (salvo em `efeitos\`), testar, escolher categoria
(DRV, MOD, DLY, RVB) e efeito a substituir, nome e rótulos, juntar vários e gerar o arquivo (saída em `plataforma\saida\`).

- `construir.py`: parte sempre da v6, põe cada efeito no trecho de um drive (8 e 36 primeiro, já usados no pedal; depois 6, 21, 31),
  aponta o drive cedido para um drive intacto e troca nome e botões. Com só o reverb, a saída é idêntica ao VFX-REVERB-v2.
- `verificar.py`: simula cada efeito nos dois núcleos e reprova diferença relativa acima de 1e-4 (reprovou uma imagem sem patch).
- Telas: faixas próprias só quando todos os limites são inteiros e não negativos; senão 0 a 100.
- Testado no computador em 20/12/2026: reverb + tremolo (MOD/Flanger) + gain (DRV/Green Drive). **No pedal, só o reverb**:
  nome e botões em DRV, MOD e DLY, DLY em si e vários efeitos juntos ainda não foram confirmados.
- Efeito com delay: até 700.000 bytes. Não acrescenta posição nova no menu.

`gerador\` é a versão antiga (porta 8765), substituída pela plataforma.

## 9. Arquivos de firmware em `patch\`

| Arquivo (V1.7.0 ...) | Começo do SHA-256 | Situação |
|---|---|---|
| DIVISAO-v6-TESTE | `b75c76b1` | base de todos os efeitos |
| VFX-GAIN-TESTE | `819bd3eb` | **com defeito no bypass, não usar** |
| VFX-TREMOLO-TESTE | `a9f08942` | **com defeito no bypass, não usar** |
| VFX-TREMOLO-v2-TESTE | `796d78be` | funcionou no pedal |
| VFX-REVERB-TESTE (4 botões, no Behemoth M) | `404758cf` | funcionou no pedal |
| VFX-REVERB-v2-TESTE (REVERB "Seis Ambientes") | `5858b899` | **funcionou no pedal** (relato do dono, 20/12); confirma que trocar categoria, nome e botões no MCU funciona |
| FAV-COPY-v1-TESTE | `6daccd0a` | no pedal: **Paste não aparece após religar** (dono, 20/12) |
| FAV-COPY-v2-TESTE | `db359953` | **funcionou no pedal** (dono, 20/12: "tudo certo" após o roteiro de copiar, religar e colar); base atual para a etapa 2 |

### Efeitos prontos em `efeitos\`

- `reverb.c`: reverb de 6 modos (Room, Spring, Hall, Bloom, Cloud, Shimmer); no pedal como RVB "Seis Ambientes"/"B1gSky".
- `delay6.c`: delay de 6 modos (Digital, Tape, Analog, Reverse, Ducking, Dual), original, inspirado no estilo dos delays multimodo.
  Botões: Mix, Time (40 a 1200 ms), Feedback, Type, Mod, Tone, Sync (sem função no efeito), Trail. Mod = wow/chorus (Ducking: força do efeito). Buffer 524.288 bytes,
  código 4492 bytes por núcleo (só cabe nos trechos de 5056 bytes ou mais). Lugar: DLY índice 17 (Ambience 1). **Não usar o Vintage Rack (16)**: ver o erro do Type abaixo.
  Passou em `check.py` e no simulador (junto com o reverb); nome confirmado no pedal em 30/12/2026, som ainda sem relato. Amostras: `amostras_delay\`, gerador `tools/amostras_delay.py`.
  Em 30/12/2026 o dono ouviu as amostras e aprovou o som, inclusive o Reverse (trecho invertido = metade do Time).
  Frase longa para avaliar um modo: `tools/amostra_longa.py <pasta> <tipo>`.
  Em 30/12/2026 a plataforma gerou `plataforma\saida\20261230-114614\` com B1gSky (RVB) + Seis Ecos (DLY); SHA-256 29f79661...caf5577.
  Simulador, 190 blocos passando pelos seis modos: 12.159 de 12.160 amostras identicas em cada nucleo. Esta versao (nome Seis Ecos) foi substituida pela seguinte.
  No mesmo dia o dono trocou o nome no pedal para **T1meL1ne**: arquivo atual em `plataforma\saida\20261230-115550\`, SHA-256 0b9328a6...4b73a3a (so o nome mudou).
  **Gravado em 30/12/2026:** na tela do pedal apareceram T1meL1ne (DLY) e B1gSky (RVB), segundo o dono. Som, botoes, Type, Trail, CPU e os dois juntos: ainda sem relato.
  Copia com nome unico: `patch\Ampero II Stage Firmware V1.7.0 T1MEL1NE-B1GSKY-TESTE.bin`. Nao inclui os favoritos nem os visuais (a plataforma parte da v6).
  **Erro no pedal (dono, 30/12):** o Type mostrava "Error" em vez de 0 a 5. Causa: ele ocupava o botao Sync do Vintage Rack, que a tela mostra
  como lista Off/On; valor fora da lista vira "Error" (listas de texto na imagem a partir de 0xdebc0, codigo que as usa em torno de 0x35a00..0x36f00).
  Regra: parametro numerico so em botao de fabrica numerico; em botao de lista (0-1, 0-2, 1-12...) so valores que caibam; no lugar do Sync, so um "Sync".
  O `construir.py` agora recusa o contrario. Correcao: `patch\Ampero II Stage Firmware V1.7.0 T1MEL1NE-B1GSKY-v2-TESTE.bin`, SHA-256 352e43ca...6ee5bf5,
  delay no Ambience 1; passou no simulador nos dois nucleos; **gravado em 30/12/2026: o Type funcionou no pedal** (dono), o que confirma a regra acima.
  Ainda sem relato: Time sem estalos, Trail, delay e reverb juntos, uso prolongado. Sync ligado: o Time vira indice de figura e o efeito cai em 40 ms (ver v20).
  **Conferir nomes sempre na tela do pedal:** o editor do computador continuou mostrando "Silver Linings" com o firmware novo gravado.
  O `efeitos/B1gSky.c` foi encontrado cortado em 1024 bytes pela segunda vez (causa desconhecida); foi restaurado e a plataforma agora recusa salvar codigo incompleto.
  **Rodar um simulador por vez:** com dois ao mesmo tempo, o `cap.bin` de um deles saiu com 0 bytes (aconteceu 2 vezes; sozinho, funcionou). O `vfx_e2e.py` agora recusa captura incompleta.

## 10. Erros já cometidos (não repetir)

- Adaptador com `enabled = 1` fixo: o footswitch não desligava. Testar sempre com o bloco desligado.
- Teste de footswitch com ganho unitário não prova nada.
- `CCES_runner --timeout` é em **milissegundos**; o laço de áudio da fábrica não retorna (sair com `exit()` de dentro do efeito). Simulações longas: rodar em segundo plano.
- Endereço das tabelas do núcleo 2 calculado com `0x27FEF928` em vez de `0x07FEF928`: a simulação lia lixo e travava sem log.
- Patch só no núcleo 1 não teve efeito audível.

## Favoritos de efeito (pedido do dono em 20/12/2026)

O dono quer algo como os favoritos da Line 6: gravar os ajustes de um efeito e carregá-los num preset novo.

- De fábrica não há favorito de módulo (manual online V1.5.1; nada no release note até a V1.7.0). Verificado só em documento.
- **Copy/Paste Module** (manual, p. 42): copia efeito e parâmetros, vale entre patches, perde ao desligar. Contorno sem mod: patches guardados só como biblioteca.
- "Save Template / User Template" (5 posições, p. 40) guarda só o tipo de cadeia e os nós, **sem módulos**. "My Favorites" é da comunidade online (presets e Sound Clone).

### Análise do MCU (20/12/2026, só leitura no computador; offsets na seção MCU)

Ferramenta: `python -I tools/analise/mcu_dis.py dis|xref|lit ...` (objdump ARM do CCES).

- **Copy** `0xAAB8` (atalho `0x4CB2A`), **Paste** `0x262D8` (atalho `0x4CAD0`). Área de cópia na RAM `0x20010C20`, cerca de 540 bytes: ID do efeito (+4), 25 floats x 5 cenas (+8), estados (+508..538). Pela leitura, o Paste aplica os floats **só da 1ª cena** (não testado).
- **Gravação** (`FileSys.c`): ler `0x105BC`, gravar `0x10930` (tipo, índice, dados, tamanho), montar `0x10528`, formatar cabeçalho `0x103A8`, varrer `0x10648`.
- Tabela de configuração em `0xA9834`: base flash `0xD54000`, `0x2AB000` bytes, 227 setores de 12 KB; bytes(registro) em +10, quantidade em +26, até **8 tipos**.
- Tipos usados (7): 0 = 2048 B x 300 (patches); 1 = 2632 x 1; 2 = 8224 x 50; 3 = 168 x 5 (templates); 4 = 2048 x 5; 5 = 8864 x 30; 6 = 8004 x 30. Somam 179 setores + 10 de reserva: **sobram 38**. Há uma 8ª vaga de tipo; 100 favoritos de 544 B usariam 5 setores.
- Mudar a tabela faz o boot **reescrever o cabeçalho** do sistema de arquivos. Pela leitura, um tipo novo no fim preserva os setores existentes, mas **isso precisa ser simulado** antes de gravar (risco: perder patches). Voltar ao firmware oficial reescreve o cabeçalho de novo.
- Menu do módulo (Move/Swap/Copy/Paste/Delete): textos em tabela na RAM `0x20005490`; tratadores em ~`0x55532` e ~`0x95C00` (Copy em `0x5554E`/`0x95C22`, Paste em `0x55574`/`0x95C5A`; também `0x54E12` e `0x588FA`). Posição do módulo = `estado[1052] − 2068`. Como a tela **desenha** o menu e listas: ainda não analisado.

**Escolha do dono: lista como na Line 6.** Etapas: (0) simular no PC o primeiro boot com o 8º tipo de gravação (precisa de emulador ARM, ex. Unicorn, não instalado); (1) Copy permanente, prova a gravação no pedal; (2) várias posições e salvar/carregar; (3) tela de lista.

### Etapa 0 feita: simulação da flash (20/12/2026)

`python -I tools/sim/fs_sim.py [gravações] [semente]` (Unicorn 2.1.4) roda o `FileSys.c` original sobre uma flash NOR simulada.

- Contratos: ler `0x105BC`(tipo, índice, buf, tam) e gravar `0x10930`(tipo, índice, dados, tam) devolvem o **número de bytes**; ler registro nunca gravado devolve 0.
- 8º tipo (544 B x 100): basta mudar na tabela `0xA9834` o byte +8 (7→8), u16 +24 = 544 e u16 +40 = 100.
- Resultado (sementes 1 a 4, até 20.000 gravações): o primeiro boot altera só o cabeçalho; os 421 registros originais ficam intactos, inclusive voltando ao firmware oficial; os 100 favoritos sobrevivem à ida e volta.
- **Não coberto:** a flash simulada foi criada pelo próprio código, não é dump do pedal; queda de energia; resto do boot; nada no pedal.

### Etapa 1: Copy permanente (`patch/patch_fav1.py`)

- Parte da imagem da VFX-REVERB-v2. Muda só o MCU (102 bytes): tabela com o 8º tipo e atalhos de Copy `0x4CB2A` / Paste `0x4CAD0` apontando para código novo em `0x80E5A324` (88 bytes; sobra do trecho sem referências usado pela v6; restam ~266).
- Copy grava o registro (7, 0), 539 bytes; Paste lê antes de colar. Sem cópia gravada, o comportamento é o original.
- Teste: `python -I tools/sim/fav1_e2e.py <novo.bin> <rvb2/image.bin>` (Copy, reinício, Paste; com controle sem patch). Passou.
- Não coberto: tela/DSP (puladas no simulador); pilha da tarefa da tela durante a gravação; após religar, o indicador de tipo copiado (`estado+660`) fica zerado, o que pode deixar a tela desatualizada ao colar IR/Sound Clone.

**Erro da v1:** o Paste só aparece se `GetPresetCopyState` (`0x19B38`, atalho `0x4C6E8`; byte `0x20010988+646`) for 1. O Copy liga por `SetPresetCopyState` (`0x2E9AC`), e o simulador pulava essa função. A v2 intercepta a leitura: indicador 0 e área de cópia zerada -> lê a flash e liga. **Ao simular, não pular chamadas sem saber o que fazem.**

### Etapa 2: desenho do menu (20/12, análise; nada gerado)

- Os botões do menu do módulo são desenhados um a um por ~`0x8E100..0x8E5A8` (índice do botão em r5; 3 = Paste, cinza se o indicador != 1; posição vem do widget). Textos em tabela na RAM (`0x20005490..A0`), copiada para a pilha.
- O campo `estado+860` é a página de botões de parâmetro, não o tipo de menu. `tools/analise/mcu_campo.py` acha acessos a um campo.
- Proposta ao dono: **sem botão novo**, escolher o número do favorito pelo knob com o menu aberto; textos "Copy N" / "Paste N: efeito". A confirmar: se o giro do knob chega ao menu aberto. Tela de lista completa exigiria criar widgets (tabela de layout não localizada).

**Dono escolheu a tela de lista (20/12).** Mapeado (offsets MCU, não confirmado em execução):
- GUI própria (`Drivers\GUI\GUI_Display`); desenho: texto em (x,y) `0x80E0159A`, linha `0x80E014E6`, cor `0x80E00186`, fonte `0x80E00BB8`.
- Toque/eventos: tabela {chave, tratador} em ~`0x1FD31C` (menu do módulo: `0x54830`, `0x54DBC`).
- Telas: tabela em `0xA9670`, registros de 16 B {3 funções, id}, ~29; logo depois vem a tabela de gravação, então **não dá para acrescentar no lugar**.
- Espaço: restam ~170 B no trecho da v6; a lista deve precisar de 1 a 2 KB (estimativa). Ainda falta achar onde pôr.
- Plano: (A) achar espaço e copiar o modelo de uma lista existente (escolha de efeito); (B) build de teste que só abre e desenha a lista, renderizado no PC antes; (C) salvar/carregar.

### Etapa A concluída (20/12, só análise)

- **Espaço:** 2 GIFs (`0x1046b4`, `0x205874`) têm metadados XMP de 1057 B cada (`tools/analise/mcu_gif.py`). Retirando a extensão e subindo os blocos seguintes, sobram 1057 B contíguos no fim de cada GIF; com os ~166 B da v6 dá ~2,2 KB. MPU: `0x80000000`+32 MB executável (XN=0, config em `0x66D4`), então o código pode rodar ali. **Não testado.**
- **Telas:** tabela em `0xA9644`, 31 registros {id, cria, sai, atualiza}, registrados no boot (laço em `0x20A50`, função `0x3ABEC`, limite 32): **o id 31 está livre**. Trocar de tela: `0x3AC18(id, arg)`. Dá para registrar o 31 só na hora de abrir, sem mexer no boot.
- **Modelo:** tela id 6 (`0x6656C` cria, `0x6661C` sai, `0x66638` atualiza): cria janela com imagem de fundo e um tratador de eventos, guardada em `ctx+672`.
- **Falta (etapa B):** assinatura da criação de janela e do tratador (toque e knob).

### Etapa B: tela de teste (20/12; **não testada no pedal**)

- Arquivo `patch\Ampero II Stage Firmware V1.7.0 FAV-TELA-v1-TESTE.bin` (`patch/patch_fav2.py` sobre a FAV-COPY-v2). Depois do Copy abre janela com "Fav 1".."Fav 5" e "Sair"; soltar o toque em qualquer lugar fecha. Não salva nada novo; GIFs intocados.
- Receita (emWin): `CreateDialogBox` (atalho `0x4C7CE`; tabela, n, tratador, pai, x, y) com o registro WINDOW de `0x80FB2300`; fecha com `0x4C800`; padrão `0x4DB06`; fundo `0x4DB10`; mensagens 29/15/12 (init/desenho/toque, dado = {x, y, pressionado}).
- Verificado no PC: `tools/sim/tela_sim.py` (chamadas, pilha, toque) e `fav1_e2e.py` (copiar/colar igual). **Não verificado:** aparência, fonte/cores, se o menu do pedal cobre a janela, footswitch com ela aberta.
- Espaço: código com 164 B; restam 2 B no trecho da v6. A etapa C precisa dos ~2 KB dos GIFs.

**Resultado no pedal da FAV-TELA-v1 (dono, 20/12):** a tela abriu (fundo, posições e Copy ok, sem travar), mas as letras saíram como ícones e o toque não fechou; só fechou ao trocar de preset com o pé. Lições:
- **Toque = mensagem 576 (0x240), não 12** (`WM_TOUCH` padrão não é usado; botões do fabricante tratam 576; dado = {x, y, pressionado em +8}; 17 = mudança de estado).
- `0x811493B0` é fonte de **ícones** (só dígitos e A, P, S, U…). Texto: `GetFont(1)` (atalho `0x4C670`), ASCII completo, 30 px.
- Simulação com premissa minha passa mesmo com a premissa errada: conferir constantes no firmware.
- Trocar de preset com o pé destrói a janela (saída de emergência).

`FAV-TELA-v2-TESTE.bin` corrige os dois; **não testada no pedal**. Ponto a observar: se a tela piscar e fechar sozinha, o soltar do toque no Copy está chegando nela.

**FAV-TELA-v2 funcionou no pedal (dono, 20/12).** Base atual. Dúvida do dono: como abrir a lista para pegar um favorito. Proposta para a etapa C (aguardando ok): Copy → lista → toque na linha salva; Paste → lista → toque na linha carrega; "Sair" cancela. A resolver: redesenhar a cadeia depois de colar pela janela. Espaço: tentar primeiro só o GIF pequeno (`0x205874`, 1057 B).

**Dono quer igual à Line 6 (20/12):** categoria "Favorites" dentro da lista de escolha de efeito, itens pelo nome; escolher carrega o efeito com os ajustes (imagem do Helix). Visto até agora: nomes das categorias em `0x812675E4` (18 entradas, índice 0..17), leitura em `0x79CA4` (assert `AlgorType < 18`, 16 chamadas na tela); em `0x8126762C` há 18 matrizes de ID paralelas. Uma categoria nova exige achar e ampliar todas as tabelas por categoria. A tela de escolha de efeito foi rastreada em 30/12/2026: `docs/ui/TELA-SELETOR.md` (id 13).

**Veredito sobre a 19ª categoria (20/12, só análise):** há **16 consultas** com tabela por categoria presa em 18 (`tools/analise/mcu_cat_getters.py`; assert `AlgorType < 18`), com chamadores em vários trechos do código de tela (se alguma roda na carga do preset **não foi verificado**), além das matrizes de ID. A tela seletora **não foi confirmada**. Categoria nova = muita mudança em código que roda no uso normal, sem recuperação garantida: **não recomendado**. Alternativa: tela própria "Favorites" com nomes dos efeitos, aberta pelo Paste.

### Etapa C: tela Favorites (20/12; **não testada no pedal**)

- `patch\Ampero II Stage Firmware V1.7.0 FAV-LISTA-v1-TESTE.bin` (`patch/favoritos.c` + `patch/patch_fav3.py` sobre FAV-COPY-v2). Copy: "SALVAR EM" Fav 1..5. Paste: "CARREGAR" último copiado + Fav 1..5. Registros (7,1..5).
- Código C (gcc de `C:\analog\cces\3.1.0`), sem globais (slot/modo no Id da janela), 726 B no espaço do XMP do GIF `0x205874` (sobram ~330 B).
- Nome do efeito: `0x6CADC(cat,id)`→posição; `0x6E040(cat,pos,&g,&i)`; `0x70B2C(cat,g,i)`; categoria `0x79CA4`.
- `tools/sim/fav3_sim.py` passou (salvar, listar, carregar, linha vazia, 421 registros, nomes de 518 efeitos). Não verificado: aparência, toque nas linhas, cadeia redesenhar após colar, nomes de IR próprio.

## 11. Ainda não se sabe

- Qual das duas linhas da porta 3 vai para o XLR e qual vai para o fone (o resto do mapa das saídas está no fim deste guia).
- Uso de CPU dos efeitos novos, comportamento com várias instâncias e uso prolongado.
- Se o MCU manda ao DSP o valor da tela sem conversão em todos os parâmetros.
- Formato de armazenamento do preset; recuperação além de regravar pelo editor.

## Protótipo de interface no PC (20/12)

- `prototipo_ui/index.html` (abre no navegador): telas 800x480 no estilo do waveod (MIT, créditos em `CREDITOS.txt`); dados de efeitos via `gerar_dados.py`. **Não altera o pedal**; nada disso foi levado à firmware. Aguardando o dono aprovar o visual.
- Manual oficial (V1.5.1): tela 800x480; 2 cadeias de 6 posições; banco de 5 patches, 60 bancos; FS 1-5 patch, 6/7 banco, 6+7 afinador, segurar 6+7 looper.

## Imagens e cores das telas (20/12, só análise no PC)

- 117 bitmaps emWin 32 bpp na seção MCU (método `0x8125547C`), 862 KB comprimidos. RLE: byte n>0 repete n vezes o pixel BGRA seguinte; n=0, byte m, m pixels literais. A=0 opaco, FF transparente. Todos decodificam com o tamanho exato. São molduras, painéis e ícones: trocar é mudança só de dados (ainda não testado no pedal).
- Cor de destaque `#EBB325`: palavra `0x00EBB325`, 44 ocorrências alinhadas na seção MCU.
- Não localizados: ícones e cores das categorias na tela da cadeia. Posições dos elementos ficam no código.

### VISUAL-CARTOES-v1 (20/12; **não testada no pedal**)

- `patch\Ampero II Stage Firmware V1.7.0 VISUAL-CARTOES-v1-TESTE.bin` = FAV-TELA-v2 + `patch/patch_molduras.py`: 31 molduras preenchidas com #1C1C1E, só dados de imagem, cada fluxo RLE cabe no espaço original. CRC s0 05b5. Conferido no PC: reempacotado reabre idêntico. Não verificado: aparência real (widgets com fundo próprio podem aparecer como retângulos escuros sobre o cartão).
- Correção: `#EBB325`/`0x00EBB325` anotado antes como destaque é o azul `#25B3EB`; o laranja de fábrica é `#F4B755`, quase igual ao do waveod, por isso não foi trocado.

### Diagnóstico de cores (DIAG-CORES, 20/12, **testado no pedal pelo dono**)

- Verde (painéis opacos `#080808`: 678x357, 593x230, 148x100, 618x171) e azul (fundos pretos, incl. 800x480 `0x395904`) aparecem em Patch, Stomp e Cadeia. Vermelho (molduras de interior transparente) aparece mais no EQ global. Conclusão: as imagens são desenhadas; layout (posições, fontes) fica no código.
- `VISUAL-ESTILO-v2-TESTE.bin` = FAV-TELA-v2 + `patch/patch_visual_estilo.py`: painéis `#1C1C1E` (borda 333333→2C2C2E), botões 262626→`#2C2C2E`, fundo preto→`#0A0A09`, molduras preenchidas. Reabre idêntico no PC; **não testada no pedal**.

### VISUAL-LARANJA-v3 (20/12; **não testada no pedal**)

- Fotos do dono (v2): o pedal ficou igual ao de fábrica a olho; o destaque é azul (contornos, setas, valores, barras) e há molduras angulares de enfeite. Atenção: no DIAG-CORES os bytes estavam em ordem R,G,B; o "vermelho" do script saiu azul e vice-versa.
- Paleta de destaque em `0x1A518`: #25B3EB, #3B4EFF, #A25AEA, #FF4848, #3DB943, #F4B755 (palavras 0x00BBGGRR). Lida por funções `LDR r0,[pc]; BX LR` próximas (não rastreado quais telas usam).
- v3 = v2 + `patch/patch_visual_laranja.py`: #25B3EB, #3B4EFF (paleta e pools 0x89700, 0x917BC, 0x5F3C8, 0x876A0) e #0083FD (8 pools) → #F2AF48; mais 4 imagens com pixels azuis. Reabre idêntico no PC.

### Temas de cor (20/12)

- v3 **testada no pedal pelo dono: continuou azul**. A cor da interface vem de `0x1AA8C`: `tabela[tema*16 + n*4]`, tabela em `0x80FAE7D4` (sec0 `0x1FAD04`), índice do tema em RAM `0x20004854`. 7 temas × 4 cores (destaque, escuro, médio, escuro): 0 laranja F4B755, 1 vermelho, 2 azul 385AFF, 3 roxo, 4 azul-claro 38ACFF, 5 verde, 6 laranja FF842C. Fontes por tema via `0x1F240`.
- `VISUAL-TEMAS-v4-TESTE.bin` = v3 + `patch/patch_visual_temas.py`: tema 0 → Escuro do protótipo (F2AF48), 2 → Carbono (branco), 4 → Meia-noite (6FB8FF). **Não testada no pedal.** Onde se escolhe o tema no pedal: não verificado.
- Confirmado pelo dono: o tema é escolhido em **Global → Display → Color** (estava num dos azuis).

### Espaço para código novo (20/12, só análise; ver `docs/ui/ESPACO-LIVRE.md`)

- **Correção importante:** o trecho "sem referências" usado pela v6 e pela FAV (`0x80E5A1D8`, off `0xA6708`) é o **tratador nº 14 de uma tabela RW** (`0x81267790`), registrada no boot por `0xA3ED0` (texto `retyCnt >= %d taskId...`). Funcionou no pedal até agora, mas se esse tratador for chamado o pedal executa nosso código: **mover o código da v6/FAV para outro lugar e restaurar o original**. 29 das 272 "mortas" de `tools/mcu_dead_candidatas.txt` têm ponteiro nos dados RW (comprimidos; `__scatterload` tabela `0x4C4B0`, descompressão `0x4C3E8`, destino `0x812666E4`).
- Os 121 bitmaps têm referência (via tabelas RW). A imagem 800x480 `0x395904` é a tela **FIRMWARE UPDATE/RESTORE MODE**, não o fundo de Patch (anotação anterior errada).
- Carga: offsets `0x4C530..0x4B2C14` → `0x80E00000..0x812666E4`; MPU executável, cache WT. Livre recomendado: trocar o QR A (220x220, tela Sobre) por cor sólida → **61.496 B em off `0x34FD10` (exec `0x811037E0`)**; QR B mais 61.580 B em `0x35F118` (exec `0x81112BE8`).

### Tela Patch (só análise; ver `docs/ui/TELA-PATCH.md`)

- Tela **id 2** (cria `0x80E17934`, atualiza `0x80E17B4C`, tratador `0x80E4D974`, diálogo `0x80EB74C0`, 53 widgets), serve Patch e Stomp (`ctx+0x2C0`). Não é recriada ao trocar de preset. Gancho proposto: ponteiros do tratador em off `0x64040`/`0x6448C` e `bl GUI_Exec` em `0x64942`. Getters: preset `0x1F590`, nome `0x19C34`, BPM `0x3542C`, volume `0x19A04`, cena `0x19FB8` (5 cenas), modo `0x1AA70`. Não testado.

### UI-PATCH-v1 (20/12; **gerada, NÃO simulada, NÃO testada no pedal**)

- `patch/patch_ui_patch.py` sobre VISUAL-TEMAS-v4: código C (`patch/ui/pedal.c`, `tela_comum.c`, `tela_patch.c`, 4568 B) no lugar do QR A (exec `0x811037E8`); ganchos da tela 2 (literais `0x64040`/`0x6448C` → `meu_cb`, `bl` em `0x64942` → `meu_exec`). Modo Stomp continua de fábrica. Reabre idêntico no PC.
- **Antes de gravar:** rodar no simulador Unicorn (tela 2 é aberta logo após o boot; se travar, o pedal pode não ligar). Pendentes: toque com widgets escondidos; ordem de `0x1A158`; mover o código v6/FAV para fora do tratador nº 14.

### Emulador ampero2-emu (30/12) — roda a firmware inteira no PC
- Projeto de terceiros (github weertyixa/ampero2-emu, sem licença, 3 commits), baixado em `..\externos\ampero2-emu`.
  Usamos **só a parte Python/Unicorn** (`emu/mcu`); as DLLs prontas não são executadas.
- O `sec_00.bin` dele é idêntico ao nosso `extraido_v170\s0_tipo00_mcu_rt1052.bin`.
- `python -I tools/sim/emu_tela.py ..\externos\ampero2-emu <s0 ou primeiros 4939776 B do image.bin> <saida> [x,y ...]`:
  boot a frio (sem snapshot, para o nosso código ser copiado), ~100 s, foto da tela e toques. O toque é lido a cada
  ~16 M instruções: segurar 40 M.
- Mostra a **biblioteca gráfica real**; pegou erros que o simulador antigo (`tools/sim/ui_patch_sim.py`) não pega.
- Não é o pedal: o DSP é reimplementado, periféricos são imitações. Passar no emulador ≠ funcionar no pedal.

### Fontes (conferido no emulador, build `-DTESTE_FONTES`)
- `FONT_ASCII_35` e `FONT_ASCII_55` são **fontes de ícones** (letras viram desenhos). `NUM_26/40` e `ICONES_60` são estilizadas.
- Texto: finas 21, 23, 30; negrito 16B, 20B, 25, 32B, 46, 61, 80. Mapa em `patch/ui/pedal.c` (`fonte()`).
- `GUI_AA_FillRoundedRect` com raio = metade da altura **não desenha nada**: usar raio ≤ h/2 − 2.

### Dados da tela Patch (conferido no emulador)
- `SlotInfo` (atalho 0x4C59E) devolve em `id` a **posição na lista da categoria** (AMP 0x39 = "Fryman B"), não o ID
  completo: ir direto a `Separa(cat, pos)` sem `PosDoId`. O ID completo tem um prefixo por categoria
  (DYN 0x00, FREQ 0x01, WAH 0x05, DRV 0x03, AMP 0x07, PRE 0x08, CAB 0x09, IR 0x0A…), não o índice da categoria.
- Widgets escondidos **não recebem toque** (confirmado no emulador). `meu_cb` trata a msg 576 e chama a ação de
  fábrica `0x357A8(id)` (atalho 0x4DB38): setas 0x807/0x808, modo 0x80B, BPM 0x80E, volume 0x80F, bateria 0x811,
  ajustes 0x812, salvar 0x813, número 0x816, cartões 0x801..0x803. Patches do banco: `0x80E3C5B8(n)` pré-seleciona
  (no emulador não carregou o patch em 100 M instruções; a fábrica carrega depois de um tempo ou pelo footswitch).

### UI-PATCH-v2-TESTE (30/12) — NÃO TESTADA NO PEDAL
- Base `FAV-TELA-v2` + temas v4 + tela Patch em C (`patch/patch_ui_patch.py`). Arquivo
  `patch\Ampero II Stage Firmware V1.7.0 UI-PATCH-v2-TESTE.bin`, sha256 72cec08e…
- Emulador: liga, mostra a tela nova com dados reais, setas, patches do banco e Patch→Stomp→Patch funcionam, sem falhas.
- Ainda pendente: o código v6/FAV continua dentro do tratador nº 14 (`0x80E5A1D8`), como já está no pedal hoje.
- A v1 (sem toque e com fontes erradas) foi apagada.

### Emulador com painel clicável (30/12, verificado só no emulador)
`python -I tools/sim/emu_janela.py ../externos/ampero2-emu "patch/<firmware>.bin" emulador_saida` — tela + footswitches, knobs e trava, nas posições da figura "Front" do manual V1.5.1. Teclas 1 a 8 = footswitches, F = foto. Ao fechar, esperar o fio do Unicorn (senão o Python cai com código 139).

Eventos do painel (`UI_PostEvent`, ITCM `0x3AB3C`; varredura `0x1B6A4`, tradução `0x1BA6C`):
- Botão `(2, id, estado)`: 1 apertou, 2 firme, 4 segurou, 3 soltou, 6 soltou depois de segurar. FS1..FS8 = 0..7, trava 12, MENU 13, VOLUME 14 (troca de saída não conferida), **par 6+7 = 30** (curto: afinador; segurar: looper). Segurar o 8 = bypass.
- Knob `(3, id, 1 direita / 0 esquerda, passos)`: volume 0, K1..K3 = 1..3, MENU 4.
- No modo Patch: 1 a 5 carregam o patch do banco, 6/7 trocam de banco, 8 alterna Patch/Stomp.
- LED de modo: byte `0x200042D3`, `ea` = Patch, `e6` = Stomp. Patch atual: int16 em `0x2000657C`.
- Os eventos entram direto na fila da firmware: isso **não** testa os contatos elétricos nem o debounce. Pelos pinos simulados (GPIO/74HC165) nada respondeu.

### UI-CADEIA-v3-TESTE (30/12) — tela Stomp/Cadeia em C — NÃO TESTADA NO PEDAL
- Arquivo `patch\Ampero II Stage Firmware V1.7.0 UI-CADEIA-v3-TESTE.bin`, sha256 d292a3a3… Contém tudo da UI-PATCH-v2 mais a tela 3. Fonte: `patch/ui/pedal_cadeia.c` (incluído por `pedal.c`); montagem `patch/patch_ui_patch.py` (9336 B de 61487).
- Ganchos novos: literal do tratador da tela 3 em off `0x547D4` → `meu_cb3`; `bl GUI_Exec` em off `0x5814A` → `meu_exec3`. As caves da v6 não mudaram.
- Técnica: os widgets de fábrica ficam no lugar (toque, arrastar, foco) e recebem a nossa **skin** (`SetSkin` 0x80E00136; ponteiro atual em objeto+0x58, `0x1420C`/`0x142C4` = trava/solta). Conferida a cada volta, pois a fábrica repõe a dela.
- Dados: preset em `0x20008570` (Split `+0x954`, Mixer `+0x955`); `ctx` da tela 3 em `*(0x81268010)`. Na 0x82C, o campo +6 com `0x8000 + x` indica Dupla (v6) e x é a descida da Cadeia A.
- Só a barra de cima mudou de lugar (movida no INIT_DIALOG, antes de a fábrica posicionar o cursor). A tela abre com os parâmetros à mostra (`AcaoWidget(0x822)`).
- Categorias extras: 12 FX SND, 13 FX RTN, 14 FX LOOP, 15 VOL, 16 CLONE, 17 NAM.
- **Verificado no emulador:** boot do zero; série, 2+5+5, 6+3+3, arrastar o Split para 4+4+4, Split→Mix, A/B→Y, paralelo; ligar/desligar, páginas, K1, trocar blocos arrastando, menu longo, OUT, cena 2, BPM, volume, salvar/cena/modelo (abrem), ida e volta ao Patch e à tela FS. Sem falhas. Pilha: 284 B a mais que a fábrica.
- **Pendências:** medidores de nível e indicador 48V escondidos nas telas novas; ícone de fábrica fora do lugar nos pop-ups; telas de escolher efeito, FS, afinador, looper e Global ainda de fábrica; cor de destaque fixa (não segue Global → Display → Color); código v6/FAV ainda no tratador nº 14.
- Teste rápido sem boot: abrir o snapshot com a tela 3 aberta, copiar a imagem nova para a RAM (`off + 0x80DB3AD0`) e reabrir as telas.

## Item "Favorites" abaixo do None (30/12/2026; **não testado no pedal**)

- `patch/fav_aba.c` + `patch/patch_fav_aba.py <base> <saida> <original> <pasta>`; mapa em `docs/ui/TELA-SELETOR.md`. Aplica sobre a base do pedal
  (T1MEL1NE-B1GSKY-v2) e também sobre a UI-PATCH-v2. Código no lugar do **QR B** (tela Sobre), então os dois QR não podem ser usados por outra coisa.
- Uso: Favorites → Open / Save current / Delete / Rename; à direita, a lista (até 30). Não inclui o Copy permanente do FAV-COPY.
- **Rename (v2, 30/12):** toca em Rename e no favorito; abre o teclado do próprio pedal (tela 16, a do SAVE) num modo novo (4), até 16 letras.
  Vazio = volta ao nome do efeito. Arquivo `patch\Ampero II Stage Firmware V1.7.0 FAVORITES-v2-TESTE.bin`, SHA-256 29ec6f7b...fca54bd. **Rename aprovado pelo dono no emulador em 30/12/2026; ainda não testado no pedal.**
  Testes: `tools/sim/fav_aba/ren.py` (partes 1 a 6). O dono aprovou a v1 no emulador; a v2 **não foi testada no pedal**.
- **Armadilha:** ponteiro de função gravado em tabela precisa do bit Thumb (+1); o `nm` devolve sem ele e o pedal travaria ao abrir a tela.
- **Emulador `ampero2-emu`, duas falhas a contornar nos testes de gravação:** o snapshot não guarda a flash, e a leitura de página
  `0x4A76C`(ctrl, endereço, destino, tamanho), usada antes de cada regravação de 256 B, não é emulada (o resto da página vira zero).
  Sem corrigir as duas, registros vizinhos parecem corrompidos. O firmware está certo.

### UI-ESCOLHA-v4-TESTE (30/12) — tela "Escolher efeito" (id 0xD) — NÃO TESTADA NO PEDAL
- Arquivo `patch\Ampero II Stage Firmware V1.7.0 UI-ESCOLHA-v4-TESTE.bin`, sha256 ca9cedff… Tem tudo da UI-CADEIA-v3 (que o dono aprovou no emulador) mais a tela 0xD. Fonte: `patch/ui/pedal_escolha.c`; 11568 B de 61487.
- Funções de fábrica: cria `0x80E05E80`, sai `0x80E05F74`, atualiza `0x80E062E8`, tratador `0x80E4784C`; `ctx` em `*(0x812684E8)`. Ganchos: literais em off `0x52494` e `0x52BA8`, e o `bl` do fim da atualiza em off `0x52B98` (chama `0x80E0032A`, não o GUI_Exec das telas 2 e 3).
- Campos do ctx: +0x2A8 cursor dentro da lista, +0x2AA área, +0x2AC slot, +0x2AD categoria, +0x2AE efeito, +0x2AF grupo, +0x2B0 item, +0x35C página, +0x35E total de páginas, +0x360 nº de parâmetros, +0x362 nº na página.
- Listas 0x810 (categoria), 0x811 (grupo), 0x812 (efeito): LISTBOX com função de desenho por linha em objeto+0x7C (fábrica `0x80E43C2D` / `0x80E45A71`). Trocamos só essa função; toque, rolagem e knob são de fábrica.
- **Desempenho (medido):** `GUI_AA_FillRoundedRect` custa ~45 instruções por pixel, e uma janela é pintada em até 6 faixas. `ui_round` agora usa o suavizado só nos cantos. Não invalidar a janela toda sem precisar: a troca de categoria caiu de 75 para 15 milhões de instruções (fábrica: 10).
- **Verificado no emulador:** boot do zero; escolher categoria, grupo e efeito por toque e pelo knob; rolar; "Nenhum" (remove); bloco vazio → "+ Adicionar efeito"; K1/K2; páginas; voltar; Patch, Cadeia série e 2+5+5; Copy → tela dos Favoritos. Sem falhas.
- **Armadilha de teste:** trocar o código na RAM com o emulador ligado quebra quando as funções mudam de endereço (a tela Patch guarda ponteiros). Fazer boot do zero (~2 min) e testar a partir do snapshot. Toque simulado longo demais vira toque longo (menu Move/Swap/Copy).
- Decompilar: `tools/ghidra/Dec.java` no Ghidra headless (binário da SDRAM em 0x80E00000, ITCM em 0).
- **Pendências:** as da UI-CADEIA-v3, mais a tela dos Favoritos (azul, visual antigo). Próximas: FS, afinador, looper, Global.
- Arquivo: `patch\Ampero II Stage Firmware V1.7.0 FAVORITES-v1-TESTE.bin`, SHA-256 763b027b...1f5c7d, sobre a T1MEL1NE-B1GSKY-v2.
- Testes no emulador: `tools/sim/fav_aba/` (salvar, abrir, apagar, lista cheia, None, knob e toque, limite de DSP); as 18 categorias e o None
  carregam o mesmo efeito do firmware anterior.
- Ao escolher uma categoria de baixo (DRV em diante) a lista rola, como no original; None e Favorites voltam rolando para cima.

### Emulador rápido (30/12) — `tools/sim/emu_rapido.py`, usado pela janela `emu_janela.py`
- O processador emulado quase não pesa; o freio era a volta dele: `count` no `emu_start` (gancho por instrução), ganchos de memória (tiram todos os acessos do caminho rápido) e a conversão da imagem a cada troca de quadro.
- A classe `Rapido` usa `timeout` + `mmio_map` e só converte a imagem ao mostrar. Medido na tela Cadeia: 8–10 → 64–79 voltas do laço por segundo; boot do zero 140 → 35 s; tempo a 60–70% do real.
- Não é repetível (depende do relógio do PC). Para testes automáticos e contagem de instruções, usar o `RT1052Emulator` original. O projeto baixado não foi alterado.
- Na janela, o toque é segurado por 4 leituras do painel (`gt911_read_count`), não mais por instruções.

### UI-FAVORITOS-v5-TESTE (30/12) — telas novas + item Favoritos + T1MEL1NE/B1GSKY — NÃO TESTADA NO PEDAL
- Arquivo `patch\Ampero II Stage Firmware V1.7.0 UI-FAVORITOS-v5-TESTE.bin`, sha256 2c19479d… Primeira que junta tudo: T1MEL1NE-B1GSKY-v2 + `patch_fav_aba.py` + `patch_ui_patch.py`.
- **Ordem obrigatória:** primeiro `patch_fav_aba.py`, depois `patch_ui_patch.py` (o do Favorites recusa a tela 13 já alterada). QR A = telas; QR B = Favorites.
- Usa o `fav_aba.c` de sha256 2293a341… (com Renomear). Se ele mudar, refazer a montagem.
- `pedal_escolha.c` reconhece a lista de 20 linhas e o modo em ctx+0x35F, e traduz os textos (Abrir, Salvar atual, Apagar, Renomear). Funciona também sem o Favorites.
- A tela azul antiga (FAV-TELA/FAV-COPY) não existe nesta linha: Copy/Paste do menu longo voltam a ser os de fábrica.
- **Verificado no emulador:** boot do zero; salvar 2, abrir (efeito e 25 parâmetros idênticos), renomear, apagar, "Nenhum", knob Menu, favorito renomeado presente após religar; Patch e Cadeia. Sem falhas. Som e pedal: não verificados.
- `emu_rapido.py` agora corrige a gravação na flash e guarda `.flash` junto do snapshot. `emu_janela_fav.py` mantém os favoritos ao fechar a janela.
- Pendente: o teclado (tela 16) ainda tem o visual de fábrica.

### UI-FS-v6 (30/12/2026, **so emulador, nao gravada**)
- `UI-FS-v6-TESTE.bin` (sha256 609f915f…) = UI-FAVORITOS-v5 + cartoes de footswitch (tela 2, modo Stomp) + tela 5 "Ajustes dos footswitches". Detalhes: `docs/ui/TELA-FS.md`.
- Emulador: ligar, toque curto/longo nos cartoes, FS 1/3/4, knob 1, arrastar cartao de knob, EXP 1/2, mudar a funcao do FS, blocos, abrir/fechar MIDI, 8 trocas Patch/Stomp, Patch, Cadeia e Favoritos: sem falhas. Reabre identico.
- Ainda de fabrica: MIDI do FS (28), Patch Settings (4), janela de volume, tela de bancos (9), teclado (16), afinador, looper, Global.
- Teste no emulador com o PC carregado pode perder toques: dar 2 s depois de cada troca de tela antes de concluir que e defeito.

### UI-AFINADOR-v7 (30/12/2026, **so emulador, nao gravada**)
- UI-FS-v6 aprovada pelo dono no emulador. `UI-AFINADOR-v7-TESTE.bin` (sha256 b4f89ec8…) = v6 + tela 10 (afinador) nova. Detalhes: `docs/ui/TELA-AFINADOR.md`.
- Emulador: notas simuladas na RAM (normal e Hi-Prec), referencia, 4 modos, Link VOL, knobs, voltar, par 6+7, abrir a partir da Cadeia; telas anteriores (7+8+2+9+3+4 verificacoes e Favoritos 5/5) sem falhas. Reabre identico. Deteccao de nota real, som e pedal: nao verificados.
- Ainda de fabrica: looper (tela 22), Global, MIDI do FS (28), Patch Settings (4), janela de volume, bancos (9), teclado (16).
- Janela do emulador: tecla **N** simula notas no afinador (nao vale no Hi-Prec).

### UI-LOOPER-v8 (30/12/2026, **so emulador, nao gravada**)
- UI-AFINADOR-v7 aprovada pelo dono no emulador. `UI-LOOPER-v8-TESTE.bin` (sha256 fdb2c398…) = v7 + telas 22 (looper) e 27 (botoes do looper). Detalhes: `docs/ui/TELA-LOOPER.md`.
- Emulador: 1/2, reverso, bateria, niveis, Pre/Post, cadeia, paginas, troca de patch, mudar a funcao dos botoes, sair; telas anteriores sem falhas. Reabre identico. Gravar/tocar loop de verdade, som e pedal: nao verificados.
- Sem DSP, o emulador diz sempre "gravando 0.0s" no looper: e limitacao dele. Janela: tecla **L** simula os estados do loop.
- Ainda de fabrica: Global (e menus de ajustes), MIDI do FS (28), Patch Settings (4), janela de volume, bancos (9), teclado (16), bateria.

### Texto dos botoes: tabela de formatadores (30/12/2026)
- Cada botao de cada efeito tem um ponteiro de funcao que escreve o valor na tela: r0 = destino, s0 = valor. 31 ponteiros por efeito (linha de 0x7C),
  logo depois da lista de IDs da categoria: DLY lista 0xe81a0 (55 IDs), RVB 0xfd320 (26). Outras categorias: procurar a segunda ocorrencia do ID.
- De fabrica: 0x35D81 numero, 0x35C59 Off/On, 0x35E41 tempo do delay; os de lista terminam em "Error". E daqui que vinha o "Error" do Type sobre o Sync.
- `patch/tipo_nomes.c` + `patch/patch_tipo_nomes.py <base> <saida> <pasta>`: Type do T1meL1ne (Digital, Tape, Analog, Reverse, Ducking, Dual) e do
  B1gSky (Room, Spring, Hall, Bloom, Cloud, Shimmer) com nomes. 182 B no fim do QR B (0x36dfa0); aplicar **por ultimo**, depois do `patch_fav_aba.py`.
  Tambem aplica sobre a UI-AFINADOR-v7 (so montado, nao testado). Quem refizer uma UI a partir da base precisa aplicar este passo de novo.
- `UI-FS-v6-TIPOS-TESTE.bin` = UI-FS-v6 + isso. Emulador: 6 valores x 2 efeitos na tela Cadeia, valor guardado continua 0..5, outros botoes iguais, sem falhas.
  **Aprovado no emulador e gravado no pedal: em 30/12/2026 o dono relatou "tudo funcionou" depois do roteiro presets, telas, footswitches, nomes no Type, favoritos com Renomear apos religar e uns 10 min com T1meL1ne e B1gSky juntos (relato geral, sem detalhe item a item).** Passa a ser a versao boa conhecida do pedal (sha256 9aadbda6...). A plataforma (`construir.py`) ainda nao gera nomes sozinha.

### UI-GLOBAL-v9 (30/12/2026, **so emulador, nao gravada**)
- UI-LOOPER-v8 aprovada pelo dono no emulador. `UI-GLOBAL-v9-TESTE.bin` (sha256 17f45a57…) = v8 + telas 14 (Global), 19 (EQ global) e 17 (Sistema). Detalhes: `docs/ui/TELA-GLOBAL.md`.
- Testes automaticos no emulador: esperar por **numero de passos**, nao por tempo de relogio; com o PC carregado, os toques se perdiam e apareciam erros falsos.
- Ainda de fabrica: Sound Clone (30), calibrar EXP (8), busca Bluetooth (21), MIDI do FS (28), Patch Settings (4), volume, bancos (9), teclado (16), bateria (15), BPM (11).

### UI-QUAD-v10 (30/12/2026, **so emulador, nao gravada**)
- Global v9 aprovada pelo dono, que pediu o visual **inspirado na Quad Cortex** (este substitui o do prototipo index.html). `UI-QUAD-v10-TESTE.bin`, sha256 592b11b1…. Inclui a tela 16 (salvar/renomear): `docs/ui/TELA-SALVAR.md`.
- Estilo todo na base comum: cores em `ui.h` (preto, cinzas multiplos de 8 por causa do RGB565, verde = ativo, amarelo = cena), cantos de no maximo `UI_RAIO`, `ui_knob` (arco AA 0x80E01540, 225 a -45 graus), `ui_bloco`, `ui_icone` (fonte de icones da fabrica 0x81058A20, textos em 0x812684F4 + 1). Icones e logotipo da Neural DSP nao foram copiados.
- Barra de cima: posicoes `TB_*` em `ui.h`, iguais na Patch, FS e Cadeia; o toque em `pedal.c` usa as mesmas.
- O simulador antigo `patch/ui/pc/` nao tem ui_knob/ui_bloco/ui_icone/ui_largura: use o emulador.
- Cuidado nos testes: instantaneo do emulador guarda tambem o codigo; refazer todos a cada montagem.
- Ainda de fabrica: tela 11 (janelas de BPM, volume, cena, modelo e salvar da Cadeia, com um icone solto fora do lugar), 30, 8, 21, 28, 4, 9, 15, 25, 7, 6.
- **v11** (`UI-QUAD-v11-TESTE.bin`, sha256 478ecab7…, so emulador): na tela Patch, tocar no ladrilho **carrega** o patch (evento do footswitch, 0x3AB3C). Na v10 so pre-selecionava e a escolha se desfazia.
- **Emulador congelava** depois de 15 a 20 min em qualquer firmware: o codigo traduzido pelo Unicorn enchia 1 GB. Corrigido em `emu_rapido.py` (limpeza a cada 20 s) e a janela avisa se o motor parar. "Janela aberta e respondendo" nao prova que a firmware roda: ver o consumo de CPU ou a saida do programa.

### Efeitos por USB sem regravar o firmware: investigacao (30/12/2026, **so no computador**)
- **Viavel pela analise.** Um slot de Sound Clone aceita qualquer conteudo pelo comando USB de fabrica (0x07000000), e os 8840 bytes chegam sem alteracao aos dois nucleos do DSP antes do preset. Detalhes: `docs/firmware-map.md`, secao 2h. Prova da parte do MCU: `python -I tools/sim/slot_usb_sim.py`.
- Etapa A (muda so o DSP): modulo do Sound Clone passa a reconhecer `VFX\0`, conferir CRC, copiar o codigo para a DDR livre e executar. Sem a marca, segue o Sound Clone normal.
- Etapa B (muda o MCU): nome e botoes proprios na tela, comandos 0x1000..0x1003.
- Limites da etapa A: 8704 bytes por efeito (8840 menos o cabecalho do `.clo`), 30 slots divididos com as capturas, categoria Sound Clone, botoes Gain/Volume/Bass/Middle/Treble.
- Falta provar: cache de instrucoes e DDR livre (so no pedal), importacao do `.clo` no editor. Risco: DSP que nao inicia faz o MCU parar no boot; recuperacao: MODE + 6 + 7 ao ligar (entrada confirmada no pedal).
- **v12** (`UI-QUAD-v12-TESTE.bin`, sha256 cd9c4c8e…, so emulador): janelas de BPM, volume, cena, salvar, modelo e toque longo no visual novo (`docs/ui/TELA-JANELAS.md`). Ainda de fabrica: volume de saida (knob Volume), 30, 8, 21, 28, 4, 9, 15, 25, 7, 6.

### Carregador de efeitos por slot: prototipo (30/12/2026, **so no simulador**, nenhum firmware gerado)
- Funciona nos dois nucleos simulados: efeito empacotado (`python -I plataforma/slot.py <efeito.c> <saida.vfx> <pasta>`) lido da area do Sound Clone, conferido, copiado e executado. Som identico ao do computador; Sound Clone comum intacto; 20 arquivos ruins recusados com o sinal passando.
- Teste: `python -I tools/sim/slot_e2e.py <image.bin> <pasta> <1|2>` (uns 40 s por nucleo, um simulador por vez). Detalhes: `docs/firmware-map.md`, secao 2i.
- Tamanhos no slot (limite 8704): gain 1792, tremolo 2172, T1meL1ne 5368. So os 5 primeiros parametros tem botao; os outros ficam no padrao.
- **Espaco e cache resolvidos no computador:** carregador com 1980 bytes, uma copia para os dois nucleos, sobram 624 bytes e nenhum outro efeito de fabrica se perde; a limpeza do cache usa uma rotina que o firmware ja tem na L1. Imagem de simulador: `python -I patch/patch_slot.py <image.bin> <saida.bin> <pasta>`; e nela que o teste roda. Efeito novo por slot: `plataforma/slot.py` (.c para .vfx), `plataforma/clo.py` (.vfx para .clo) e `tools/sim/slot_um_efeito.py` (grava no slot simulado e compara o som). `efeitos/clo/B1gSky.clo` passou nos seis modos, nos dois nucleos, em 31/12/2026, so no simulador. Primeiro arquivo empacotado: `UI-FS-v6-TIPOS-SLOT-v1-TESTE.bin` (sha256 e77e129e…; so a secao de audio muda em relacao a UI-FS-v6-TIPOS). **Gravado em 31/12/2026: ligou e executou o VFX Gain.** Roteiro do teste no pedal, passo a passo: `<repo>\ampero2-dsp\docs\roteiro-carregador.md` (31/12/2026, concluido). Regravacao pelo MODE + 6 + 7 provada em 31/12/2026.
- **No pedal, 31/12/2026 (relato do dono), etapas 0 a 2 do roteiro:** a UI-FS-v6-TIPOS foi regravada pelo MODE + 6 + 7 e tudo ficou normal; `VFX Gain.clo` e `B1gSky.clo` continuam nos slots apos religar; bloco com VFX Gain: ligado mudo, desligado passa, como no simulador. 
- **No pedal, 31/12/2026 (relato do dono), etapas 3 e 4:** a UI-FS-v6-TIPOS-SLOT-v1 ligou normalmente e o VFX Gain, pelo slot de Sound Clone, mudou o volume como previsto: **o carregador executa um efeito no pedal**. Sem relato ainda: demais efeitos com essa imagem, troca repetida (cache), dois nucleos, uso prolongado. Para voltar: a v29.
- **T1meL1ne para com Sync ligado na UI-FS-v6-TIPOS-SLOT-v1 (relato do dono, 31/12/2026):** nao e o carregador. A base v6-TIPOS tem o erro antigo do Sync (corrigido na v21): 1/16 sai identico ao efeito em 40 ms, amostra por amostra, no simulador.
- **`UI-QUAD-v29-SLOT-v1-TESTE.bin`** (sha256 d22b357e…, imagem 5ef4920b…, **gravada em 31/12/2026: ligou normalmente e o Sync do T1meL1ne funcionou, relato do dono; VFX Gain nos dois nucleos, 10 trocas de efeito sem erro e os seis tipos do B1gSky pelo slot tambem funcionaram; 10 minutos de uso, trocas de preset, religar, B1gSky da RVB, presets e Sync seguindo o BPM tambem: teste do carregador concluido no pedal. Sem relato: Sound Clone comum; sem medida: carga real e memoria com looper/IR/NAM**. Substituida no pedal pela SLOT-v2-BOTOES em 31/12/2026) = v29 + `patch/patch_slot.py`, sem mudar o gerador. So a secao de audio muda; sobram 624 bytes no nucleo 2. `slot_e2e` conferiu tudo nos dois nucleos; T1meL1ne com Sync em 1/16: 10240 de 10240 amostras iguais as do computador em 125 ms, em cada nucleo. Envio do `.clo` por USB e entrega ao DSP conferidos tambem com o MCU da v29 (emulador). **Usar sempre a v29 ou mais nova como base do carregador, nao a v6-TIPOS.**
- **Limite no pedal (relato do dono, 31/12/2026):** ele nao aceitou tres blocos Sound Clone, por falta de DSP. Pelo alocador, tres sozinhos caberiam (75%); nao havia outros efeitos no preset, entao a recusa deve vir da regra da tela (`0x80E21C50`), nao apurada. Com dois blocos a tela mostrou 59%, igual ao alocador com a parcela de 25 ligada (274/460).
- **Quem escolhe o nucleo (MCU `0x4BE0C` -> `0x4A0A0`; so emulador):** a cadeia e cortada num unico ponto; um lado vai para o nucleo 1 (ate 460) e o outro para o 2 (ate 660), no corte que deixa o nucleo mais cheio com menos carga. Um Sound Clone sozinho fica no nucleo 2; dois sozinhos, um em cada (660 casos). Ferramenta: `python -I tools/sim/corte_nucleos.py <image.bin> 0:249 1:249`.
- **`efeitos/clo/T1meL1ne.clo`** (sha256 419eaa73…, 31/12/2026, **funcionou no pedal em 31/12/2026, igual ao da DLY, relato do dono; o tap tempo nao atua nele**): `plataforma/slot.py efeitos/delay6.c` + `plataforma/clo.py`. Botoes no slot: Gain = Mix, Volume = Time (40 + 11,6 x valor, em ms), Bass = Feedback, Middle = Type (0, 20, 40, 60, 80, 100), Treble = Mod; fixos Tone 60, Sync desligado, Trail ligado. Seis tipos iguais ao computador nos dois nucleos (maior diferenca 1.5e-8); com 620 ms, 58880 de 58880 amostras iguais no nucleo 1. Todos os botoes nascem em 50: Type 50 = Reverse.
- **Pedido do dono (31/12/2026): botoes proprios de cada `.clo` e tap tempo no slot. Viavel pela analise.**
  - **Tap tempo feito: `efeitos/clo/T1meL1ne Tap.clo`** (sha256 82d0596d…, 5564 bytes, **funcionou no pedal em 31/12/2026, relato do dono**). `python -I plataforma/slot.py efeitos/delay6.c <saida.vfx> <pasta> tap`: o botao Volume (0 a 100) escolhe a figura, de 10 em 10: 1/16, 1/8T, 1/8, 1/4T, 1/8D, 1/4, 1/2T, 1/4D, 1/2, 1/2D, 1/1; o tempo sai da palavra 6 do descritor. Acima de 1200 ms cai pela metade. As 11 figuras e a troca de BPM no meio conferem com o computador (cada figura em pelo menos um nucleo). Teste: `TAP=500,350` no ambiente de `slot_um_efeito.py`; deixar a duracao passar do primeiro eco, senao da falha a toa. Sem `tap`, os `.clo` saem identicos aos de antes.
  - **Botoes proprios feitos: `UI-QUAD-v29-SLOT-v2-BOTOES-TESTE.bin`** (sha256 e7b60c74…, imagem 5078ec32…, **gravada em 31/12/2026: ligou, botoes certos no T1meL1ne e no B1gSky, slot antigo com os de fabrica, Sync com figura e tap, valores mantidos apos salvar e religar, nada estranho; relato do dono**. **Firmware no pedal agora: UI-QUAD-v29-SLOT-v2-BOTOES**; para voltar: v29-SLOT-v1) = v29-SLOT-v1 + `patch/patch_slot_botoes.py`. So o MCU muda; a parte de audio e a mesma da SLOT-v1. O `.clo` leva a descricao dos botoes (`KNB1`) depois do container VFX, feita por `plataforma/botoes.py` a partir de `efeitos/<nome>.botoes.json`. Gerar: `python -I plataforma/slot.py <efeito.c> <saida.vfx> <pasta> botoes` e depois `plataforma/clo.py`.
  - Arquivos: `efeitos/clo/T1meL1ne Botoes.clo` (sha256 430ee971…: Mix, Time, Feedback, Type, Mod, Tone, Sync, Trail) e `efeitos/clo/B1gSky Botoes.clo` (sha256 ff0ffa40…: Mix, Pre Delay, Decay, Type, Tone, Mod, Trail). **So usar com a SLOT-v2:** no firmware antigo os botoes continuam Gain/Volume/... de 0 a 100 e chegam ao efeito como valores reais.
  - Conferido: nomes, faixas, textos e padroes na grade, em Escolher efeito e em Parametro dos knobs; Sync ligado troca Time por figura e desligado volta aos ms; 8 valores salvos no preset, de volta apos trocar de preset e religar, e enviados ao DSP; slot antigo e slot vazio com botoes de fabrica; som igual ao computador (T1meL1ne: 8 ajustes; B1gSky: seis tipos; divididos entre os nucleos). Testes: `tools/sim/slot_botoes_sim.py`, `BOTOES=1` em `slot_um_efeito.py`, telas em `tools/sim/testes/slot_botoes`.
  - **Bloco antigo com `.clo` novo no mesmo slot:** guarda 50 nos cinco botoes; Time vira 50 ms e Type mostra "Error" ate girar. Refazer o bloco. Editor do PC continua com os cinco nomes de fabrica (nao testado com esses arquivos).
  - **Efeito novo: `efeitos/chorus.c` -> `efeitos/clo/Chorus.clo`** (sha256 be829a7f…, 5832 bytes, opcao `botoes`, **ainda nao testado no pedal**). Tipos: Chorus, Ensemble, Vibrato, Flanger. Botoes: Mix, Rate (0,1 a 10 Hz), Depth, Type, Tone, Feedback, Sync, Width. Medidas: `tools/sim/mede_chorus.py`; som igual ao computador (diferenca ate 6e-8), quatro tipos em cada nucleo.
  - **Delay + reverb num arquivo: `efeitos/timesky.c` -> `efeitos/clo/T1me+Sky.clo`** (sha256 34b0256b…, 8656 de 8704 bytes, opcao `botoes`, 01/01/2027, **ainda nao testado no pedal**). Copia das contas de `delay6.c` e `B1gSky.c` em serie, 6 + 6 tipos, mesmos 12 botoes e ordem da v30 (Dly Mix, Time, Feedback, Dly Type, Dly Tone, Mod dos dois, Rev Type, Rev Mix, Decay, Rev Tone, Sync, Trail; Pre Delay fixo em 20 ms). Nao precisa da v30 nem ocupa efeito de fabrica. Mudar `delay6.c`/`B1gSky.c` **nao** muda este arquivo.
    - Computador: `tools/sim/mede_timesky.py`, as 36 combinacoes de tipos identicas aos dois efeitos em serie. Simulador: seis ajustes em cada nucleo, todas as amostras identicas. Emulador: 12 botoes numa pagina, Sync, salvar, trocar de preset, religar, 12 valores na mensagem ao DSP.
    - **Peso:** no simulador, 46 a 53 mil ciclos por bloco de 32 quadros (pico 52825, Reverse + Shimmer), como o bloco da v30 (custo 305, 27,2%). **A tela mostra 22,2%** (custo 249 de qualquer Sound Clone): o pedal conta uns 5 pontos a menos do que ele pesa e pode aceitar um preset pesado demais. Memoria: 884.736 bytes.
    - Sobram 48 bytes no slot. Quando o efeito nao cabe, `slot.py` recompila com `-DVFX_SEM_TEXTO` (os nomes ja vao na descricao); os `.clo` anteriores saem identicos.
    - Erro de teste corrigido: `slot_um_efeito.py` entregava so 8 botoes ao DSP; agora 12. `CICLOS=1` mostra os ciclos por bloco. Simuladores CCES em paralelo perdem blocos da captura: um por vez.
  - **Delay duplo: `efeitos/dual.c` -> `efeitos/clo/T1meL1ne Dual.clo`** (sha256 ff342114…, 6668 de 8704 bytes, opcao `botoes`, 01/01/2027, pedido do dono, **ainda nao testado no pedal**). Dois delays em paralelo, A e B, com as contas de `delay6.c` (Digital, Tape, Analog, Reverse, Ducking). Botoes: Type A, Time A, Sync A, Type B, Time B, Sync B, Mix A, Fbk A, Tone (dos dois), Mix B, Fbk B, Mod (dos dois); cauda sempre ligada. O modo Dual antigo (ping-pong 1x e 3/4) continua so nos outros arquivos.
    - **Dois tempos com Sync num efeito:** aceitos por `slot.py` (`AMPERO_SYNC2` no `adapter.c`), cada um com a sua chave, so em ms. O firmware SLOT-v2 ja aceitava. Ligar o Sync sempre poe 1/4; padrao de Sync ligado nao foi tentado. Os sete `.clo` anteriores refeitos saem identicos.
    - Computador: `tools/sim/mede_dual.py` (25 pares de tipos = dois T1meL1ne em paralelo; 14 itens). Simulador: dois ajustes em cada nucleo, com 1/4 Digital + 1/8D Tape e troca de BPM; diferenca ate 3e-8. Emulador: telas, salvar, trocar de preset, religar (`tools/sim/testes/slot_botoes/tdu1.py` a `tdu3.py`).
    - Peso: 35 a 39 mil ciclos por bloco, pico 42554 (menos que o T1me+Sky). Memoria: 884.736 bytes.
    - **Toque na tela, regra completa (emulador):** o toque nao troca de grupo quando o botao tocado tem o mesmo numero de knob do ultimo tocado, **tambem na mesma linha** (Time A -> Time B, Sync A -> Sync B); repetir o toque numa chave ja escolhida a alterna. Com numero de knob diferente, trocou em todos os casos.
  - **Vibrato/chorus inspirado no Julianna: `efeitos/julianna.c` -> `efeitos/clo/Jul1anna.clo`** (sha256 71a4ae10…, 8148 de 8704 bytes, opcao `botoes`, 01/01/2027, **testado no pedal em 01/01/2027: 12 botoes, ondas, Fast, Sync, salvar/religar ok, sem chiado nem travamento, som aprovado pelo dono**). Algoritmo proprio; do pedal so os controles publicos do manual (D-C-V, Lag, Drift, ondas, 2a velocidade): **nao foi comparado com um Julianna de verdade**. Botoes: D-C-V, Rate, Depth, Wave (Sine, Triangle, Random, Tape), Lag, Sync, Tone, Width, Warm, Drift, Rate 2, Fast.
    - **Leitura da linha:** sinc de 16 pontos, Kaiser beta 9, 256 fases interpoladas, linha gravada duas vezes para leitura continua. Residuo com vibrato a 1/5/10 kHz: -98/-98/-94 dB, contra -89/-48/-46 dB da leitura cubica do `chorus.c`. Serve para outros efeitos de modulacao. Beta 6 deixava -76 dB a 1 kHz.
    - Warm: compressor/expansor iguais antes e depois da linha + saturacao (100: 0,3 a 3,5 % de distorcao em 200 Hz). Depth e em afinacao (teto perto de 107 cents). Drift mexe na fase, entao nao sai do Sync.
    - Peso medido: cerca de 32,5 mil ciclos por bloco, pico perto de 33300. Memoria: 82 KB. Medidas: `tools/sim/mede_julianna.py` (40 itens); demo: `tools/sim/demo_julianna.py`; telas: `tools/sim/testes/slot_botoes/tju1.py` e `tju2.py`.
    - Emulador: o `tju1.py` parou de andar uma vez, ao ligar o Sync; repetido 3 vezes igual e com mais 4 sequencias, passou. Causa desconhecida (pode ser a falha rara do emulador de 31/12).
  - **Sync num botao em Hz:** parametro `VFX_TEMPO_SYNCED` com unidade `VFX_HZ` recebe um ciclo por figura (`AMPERO_SYNC_HZ` no `adapter.c`, posto sozinho por `slot.py` e `construir.py`). Os `.clo` anteriores saem identicos.
  - **Defeito da tela da v29 (emulador; tambem no Ping-Pong de fabrica):** com o 2o botao da 2a linha escolhido, tocar no botao logo acima nao o escolhe; se o da 2a linha for chave ligada, desliga. Tocar em outro da linha de cima funciona. Nos efeitos novos, por o Sync na 7a posicao. **Apurado em 01/01/2027 com 12 botoes (emulador):** os botoes sao escolhidos em grupos de tres (knobs 1, 2 e 3); o toque nao troca de grupo quando o botao tocado tem o mesmo numero de knob do ultimo tocado, na outra linha (9 de 9 casos testados). Saida: tocar em outro botao do grupo. Teste: `tools/sim/testes/slot_botoes/ttt.py`.
  - **Memoria no MCU:** codigo e variaveis em 0x360800 da imagem (0x811142D0). As variaveis do `fav_aba` sao zeros no arquivo e vao ate 0x360324: zeros nao querem dizer livre. O pedal parado faz milhares de consultas de botoes por segundo: nao ler a flash nelas.
- **Pendente:** entrar na recuperacao com um firmware que nao liga nunca foi testado; a base UI-FS-v6-TIPOS ja funcionou no pedal; so o pedal prova o cache, a DDR livre e a carga; o editor ja importou o nosso `.clo`.
- **Envio pelo computador (30/12/2026, so analise e emulador):** o efeito vai dentro de um arquivo `.clo` igual ao do Sound Clone: `python -I plataforma/clo.py <efeito.vfx> <saida.clo>`. O carregador ja le esse formato (conferido nos dois nucleos). As mensagens USB do editor tambem estao mapeadas e passaram pelo receptor original do pedal no emulador (`tools/sim/clo_usb_sim.py`). Arquivo de teste de importacao: `efeitos/clo/VFX Gain.clo` (sha256 dd568619…); com o firmware atual, sem carregador, o bloco fica mudo ligado e passa o som desligado (simulador, dois nucleos). **O editor importou o arquivo no pedal (relato do usuario, 30/12/2026)**; nome na tela, bloco mudo e permanencia apos religar ainda sem relato. **Nunca mandar essa mensagem sem compactar em LZO: o pedal escreve fora da memoria.** Detalhes: `docs/firmware-map.md`, secao 2k.
- O simulador usa o modelo ADSP-21573, o chip do firmware (ate 31/12/2026 usava o 21569 como substituto).
- **v13** (`UI-QUAD-v13-TESTE.bin`, sha256 3113bc9b…, so emulador): volume de saida e lista de patches no visual novo (`docs/ui/TELA-LISTA.md`). Ainda de fabrica: 30, 8, 21, 28, 4, 9, 15, 7, 6.
- **v14** (`UI-QUAD-v14-TESTE.bin`, sha256 8810bcdd…, so emulador): bateria e troca de banco no visual novo (`docs/ui/TELA-BATERIA.md`). Ainda de fabrica: 30, 8, 21, 28, 4, 7, 6.
- **v15** (`UI-QUAD-v15-TESTE.bin`, sha256 5bbf2ebf…, so emulador): ajustes do patch, parametro dos knobs e pedal de expressao no visual novo (`docs/ui/TELA-AJUSTES.md`); segurar um knob na tela Patch volta a abrir o ajuste dele (perdido nas versoes UI anteriores). Ainda de fabrica: 30, 8, 21, 28, 29.
- **v16** (`UI-QUAD-v16-TESTE.bin`, sha256 7538ba91…, so emulador): corrige a tela antiga que aparecia por um instante ao abrir Controles (nossa pintura entrava depois do 1o desenho). A Cadeia abre ja com os cartoes: ligamos `ctx3+0x3FE` direto em vez de acionar o botao EDIT, e pulamos um desenho. Conferido quadro a quadro na abertura das telas principais. Teste `ta A` falhou 1 vez (4 de 7) com 3 emuladores juntos e passou nas 34 repeticoes seguintes; o emulador rapido depende do relogio do PC (causa provavel, nao provada).
- **v17** (`UI-QUAD-v17-TESTE.bin`, sha256 4c4fb8a7…, so emulador): MIDI do patch e MIDI do footswitch no visual novo (`docs/ui/TELA-MIDI.md`). v16 aprovada pelo dono no emulador. Ainda de fabrica: 8 (calibrar EXP), 21 (busca Bluetooth), 30 (Sound Clone).
- **v18** (`UI-QUAD-v18-TESTE.bin`, sha256 21555ec5…, so emulador): calibrar pedal de expressao e busca Bluetooth no visual novo (`docs/ui/TELA-CALIBRA.md`), testados com leitura e aparelhos falsos. v17 aprovada pelo dono no emulador. Na bateria de testes, `lad` e `salva` nao terminaram em 110 s e `soak` ficou lento; repetidos (4, 4 e 3 vezes) passaram em tempo normal, causa nao provada (PC ocupado e provavel). Ainda de fabrica: 30 (Sound Clone).
- **v19** (`UI-QUAD-v19-TESTE.bin`, sha256 8d006ac9…, so emulador): Sound Clone e seus avisos no visual novo (`docs/ui/TELA-CLONE.md`); sequencia de toques e valores identica a da fabrica; 26 testes passaram. v18 aprovada pelo dono no emulador. Nao resta tela de fabrica conhecida.
- **v20, candidata para gravar** (`UI-QUAD-v20-TESTE.bin`, sha256 12a6a2e4…, **gravada no pedal em 30/12/2026: o dono relatou "Funcionou porem o efeito T1meL1ne nao funcionou"; sintoma ainda sem detalhe**):
  - `patch/patch_muda_v6.py` tirou o codigo da tela v6 do tratador 14 (0x80E5A1D8, agora igual ao de fabrica) e o pos em 0x81112610 (fim do QR A). **Resolve a pendencia antiga do tratador 14.**
  - `patch_tipo_nomes.py` aplicado de novo: as v7 a v19 tinham perdido os nomes do Type, que ja estavam no pedal.
  - Ordem: base T1MEL1NE-B1GSKY-v2 + FAV -> `patch_ui_patch.py` -> `patch_muda_v6.py` -> `patch_tipo_nomes.py` -> `repack.py`.
  - Fora da secao do MCU, identica a UI-FS-v6-TIPOS que roda no pedal: o audio (DSP) nao muda.
  - Emulador: boot do zero, 29 testes de tela, codigo movido executado, nomes do Type, Mover e Trocar com resultado igual ao da fabrica. Pilha unica de 16 KB (0x20000000..0x20004000), uso maximo medido 1956 B.
  - Blocos mudam de lugar pelo toque longo -> Mover/Trocar; arrastar direto nao troca, nem na fabrica. `EST+0xb8d` nao mostra essa troca (os testes `cad y` e `cad2` antigos falham por isso, na v19 tambem).
  - Voltar atras: gravar `UI-FS-v6-TIPOS-TESTE.bin` (9aadbda6…).
  - **T1meL1ne na v20:** mesmo audio e mesmas mensagens MCU->DSP da UI-FS-v6-TIPOS (11 de 11 iguais no emulador: escolher o efeito e girar Mix, Time, Feedback, Type, Mod, Tone, Sync). A tela nova nao parece ser a causa.
    **Achado:** com Sync ligado, o MCU troca o Time pelo indice da figura (ex.: 4 = "1/4") e manda 4.0 ao DSP. `delay6.c` ignora o Sync e le 4 ms, preso no minimo de 40 ms: quase nao se ouve eco. **Confirmado no pedal (30/12/2026): com Sync Off o dono ouviu o eco.** Correcao possivel: o efeito converter figura + BPM (falta achar o BPM no DSP) .
- **v22** (`UI-QUAD-v22-TESTE.bin`, sha256 f943e76a…, **emulador, ainda nao gravada**) = v21 (Sync do T1meL1ne) + grade de parametros na Cadeia (`patch/ui/pedal_grade.c`, incluido por `pedal_cadeia.c`).
- UI-QUAD-v23-TESTE (sha256 f10f5f24...): v22 + footswitches em ladrilhos cheios (6/7 em cima, 1-5 embaixo), nome do efeito no lugar de "B2 DLY", cor da categoria. Som identico ao da v22. Testado so no emulador; **nao gravado no pedal**. Dono aprovou a grade da v22 no emulador.
- **v24** (`UI-QUAD-v24-TESTE.bin`, sha256 0b9d78eb…, **emulador, ainda nao gravada**) = v23 + Cadeia em duas linhas apos o Split (A em cima, B embaixo, trecho comum no meio), pedido do dono com imagem. Fonte `patch/ui/pedal_linhas.c`; detalhes em `docs/ui/TELA-STOMP.md`. Som identico ao da v23. Pilha max 2260 B de 16 KB.
- **v25** (`UI-QUAD-v25-TESTE.bin`, sha256 a9dd6ccf…, **emulador e simulador SHARC; tela aprovada pelo dono no emulador; ainda nao gravada**) = v24 + Split depois do 7o ao 10o bloco (7+3+2, 8+2+2, 9+2+1, 10+1+1), pedido do dono.
  - `patch/patch_split_baixo.py <imagem> <MCU original> <saida>`: ultimo passo, depois de `patch_tipo_nomes.py` e antes do `repack.py`. Valor do Split 7..10 = blocos comuns (0 continua 6+3+3; 6 = serie).
  - **O caminho do audio mudou** (418 bytes, nos 2 nucleos). Simulador SHARC: percurso e niveis certos em todas as divisoes, nos 2 nucleos.
  - Defeitos antigos corrigidos: FX LOOP nao era reconhecido desde a v5 (o "6" trocado era o tipo do modulo, nao uma posicao); LEVEL TO B agia no bloco errado; no 6+3+3 o LEVEL TO A agia nas duas cadeias.
  - MCU: 2 validacoes do Split (0x26F96, 0x2FEEE), marcas da mensagem ao DSP (0x4BE70) e a lista de 12 bytes de 0x10C40, que passaria do fim com Split 7..10 (provado antes/depois; os testes de tela NAO acusavam).
  - Patch salvo com Split 7..10 perde o Split em firmware anterior (validacao de fabrica). Editor do PC: nao verificado.
  - Tela Patch: blocos das categorias 12..17 (VOL etc.) nao apareciam na faixa de cima; corrigido.
  - Nao verificado: Split em Mode II com Split >= 1 pode entregar a B o sinal ja filtrado (e assim desde antes).
  - Os testes `ta A` e `tg H` falham de vez em quando, na v24 e na v25; repetidos, passam. Causa nao identificada (o emulador depende do relogio do PC).
- **v26** (`UI-QUAD-v26-TESTE.bin`, sha256 f5621778…, **tela aprovada pelo dono no emulador; ainda nao gravada**) = v25 + uso do DSP (barra e %) sob o nome do patch, nas telas Patch, Cadeia e FS. Audio identico ao da v25.
  - Valor = funcao de fabrica `0x4A268` (ITCM, sem argumentos, 0..100): maior entre custo/460 no nucleo 1 e custo/660 no nucleo 2; le a mensagem do patch em 0x20009C48 (custo do bloco p em +24+124p, nucleo em +130+124p).
  - E a estimativa pelos custos de tabela, nao uma medicao. Bloco desligado continua contando. Cores: amarelo a partir de 70, vermelho de 90.
  - Segundo toque curto num bloco ja escolhido liga/desliga. Arrastar o Split para depois do 6o bloco = 6+3+3 (antes era preciso ir ao inicio da linha); mais a direita = serie.
  - Ao criar o Split no emulador, a OUT B nasce com OUTPUT TO = None (na v23 tambem): a tela mostra "Nenhuma".
  - Ate 12 parametros por vez (3 grandes, 6 altos ou 2 linhas de 6); o trio dos knobs tem numero 1-2-3 e a cor do efeito. Tocar numa celula fora do trio troca `ctx+0x360` (pagina) e o foco `ctx+0x2E0`. Com mais de 12 (max. 23 na V1.7.0), as setas passam para a janela seguinte. IN/OUT/Split seguem com 3 cartoes.
  - Os widgets 0x825..0x827 e as setas so mudam de lugar (`WM_SetWindowPos`). **Armadilha:** a faixa do arraste vem de tabela fixa; o valor vivo fica em 0x20026FCC +0x40C (widget), +0x411 (0 = horizontal), +0x412/+0x414 (x inicial/final) e a tela o corrige a cada volta.
  - `0x80E2DD54` = maximo, `0x80E2DED0` = minimo (confirmado). Float vai e volta em s0: ver `chama_s0`.
  - Testes: `cad y` (troca, STOMP->Patch) e `loop B` (cadeia A/B) falham igual na v21: sao do teste. Pilha max. 1976 B de 16 KB.
- **v27** (`UI-QUAD-v27-TESTE.bin`, sha256 7dcfbc34…, **só emulador; ainda não gravada**) = v26 + tela Escolher efeito refeita (`patch/ui/pedal_escolha.c`). Áudio idêntico ao da v26.
  - Esquerda com ícone + sigla da categoria (158 px), grupos (206 px), efeitos mais largos (392 px); uso do DSP no alto (`ui_medidor_dsp`, comum às outras telas). Colunas em `COL13`.
  - O contorno de foco (widget 0x802) é reposicionado pela fábrica nas colunas dela; `meu_exec13` o põe nas nossas. As listas têm 3 px de folga dos lados para não cobri-lo.
  - Verificado no emulador: toque nas três colunas e nas bordas, rolagem, knob, Nenhum, bloco vazio, Favoritos (salvar, abrir, apagar), abertura quadro a quadro; testes das outras telas sem erro.
  - Cuidado: se `liga.py` estourar o tempo, `a.snap` fica da montagem anterior e os testes passam sem testar nada novo. Conferir "boot NN True".
- **v28** (`UI-QUAD-v28-TESTE.bin`, sha256 cfb8b4eb…, **tela aprovada pelo dono no emulador; ainda não gravada**) = v27 + consumo de DSP de cada efeito: na lista de Escolher efeito, nos Favoritos e no botão do nome do bloco (Cadeia). Áudio idêntico ao da v27.
  - Custo de um efeito: `0x80E269E4`(categoria, grupo, item), float em s0; `0x80E22270`(categoria, posição) dá o mesmo. É a mesma escala somada por `0x4A268` (conferido bloco a bloco no patch 1).
  - Mostrado como custo/1120 (460 + 660, os dois núcleos juntos), com uma casa. A soma dos blocos fica perto do medidor do patch, mas não é igual: o medidor é o núcleo mais carregado, e Split/Mixer e a parcela fixa também contam.
  - Exemplos: Volume 0.5, Green Drive 7.5, IR 7.1, Concert 13.0, Sound Clone 22.2, NAM 46.4 (520 de custo: só cabe no núcleo de 660). `0x80E21C50`(slot) = custo livre para aquele bloco; acima dele a fábrica deixa a linha cinza.
  - T1meL1ne (110) e B1gSky (166) usam o valor da tabela; consumo real não medido. Favoritos: `le_custo_fav` relê os registros (7, 1..30) na mesma ordem de `fav_aba.c`; se a ordem mudar lá, mudar aqui.
- **v29** (`UI-QUAD-v29-TESTE.bin`, sha256 8c10c46b…, **gravada e FUNCIONOU no pedal**: relato do dono em 31/12/2026, só "Funcionou", sem detalhe por passo; passa a ser a versão para voltar) = v28 + afinador com linha, alvo no centro, bolinha e notas vizinhas (`patch/ui/pedal_afinador.c`). Áudio idêntico ao da v28. Código 60268 de 61487 B.
  - Verificado no emulador com notas simuladas: cores, posição, varredura sem rastro, referência, modo, Link VOL, sair pelo toque e pelo 6+7. Sem número de cents: a unidade do desvio não foi confirmada.
  - **Falha rara sem causa conhecida (31/12):** um teste (`ef V`) parou uma vez com "Invalid instruction" nas interrupções de fábrica 150 e 152 (0x31A40 e 0x31A98; elas percorrem as listas de tarefas em 0x200042E0 e 0x20004318, pela tabela 0x2000400C).
    Não se repetiu em cerca de 400 tentativas (325 cargas e umas 80 sequências, com a mesma combinação de testes e com limpezas forçadas do Unicorn). Nos percursos vigiados, a tabela nunca foi escrita e o código da ITCM ficou igual ao arquivo. Descartado: estado IT sobrando.
    Pode ser do emulador ou da firmware: não se sabe. Se voltar a aparecer, o teste agora imprime CAPTURA com o endereço exato.
- **v21** (`UI-QUAD-v21-TESTE.bin`, sha256 4b46cc3d…, **simulador e emulador, ainda nao gravada**): Sync do T1meL1ne segue o BPM. Telas (MCU) identicas a v20; no DSP so mudam o trecho do T1meL1ne (drive 36) e os ponteiros dele, nos 2 nucleos.
  - **Descritor do process, palavra 6 = ponteiro para os ms por tempo** (inteiro; nucleo 1: 0x25C71C, vem da mensagem 0x30010002, bytes 4..7). Achado marcando a memoria no laco de fabrica; o Ping-Pong de fabrica le o mesmo campo nos 2 nucleos. Palavra 2 = quadros (32).
  - Com Sync ligado o Time chega como indice: 0 = 1/1, 1/2, 1/2D, 1/2T, 1/4, 1/4D, 1/4T, 1/8, 1/8D, 1/8T, 10 = 1/16. A seminima = 1 tempo.
  - `adapter.c` (`-DAMPERO_SYNC=<indice do Time> -DAMPERO_SYNC_SWITCH=<indice do Sync>`) entrega o Time em ms. `construir.py` liga isso sozinho quando o parametro tem `VFX_TEMPO_SYNCED`. Figura maior que o maximo do Time (1200 ms) cai pela metade: 1/1 a 120 BPM soa como 1/2.
  - Tamanho: 5014 de 5056 bytes; por isso `-DVFX_SEM_TEXTO` tira nomes que so o computador usa.
  - Simulador: 11 figuras certas nos 2 nucleos; Sync desligado identico bit a bit ao do computador (12160 amostras por nucleo).

### Plugins para ouvir os efeitos no REAPER (01/01/2027, **conferido no computador**)
- `plataforma/reaper.py` compila os efeitos de slot num plugin CLAP (`plataforma/reaper/saida/AmperoSlot.clap`): mesma fonte do `.clo`, blocos de 32, botoes do `.botoes.json`, Sync pelo andamento do projeto (figura em parametro separado). Instalado em `%LOCALAPPDATA%\Programs\Common\CLAP`. Uso: `docs/reaper.md` da pasta ampero2-dsp.
- `tools/sim/reaper_confere.py`: 43 capturas do DSP simulado (os seis `.clo` com botoes) x plugin, diferenca maxima 1,2e-7. No REAPER 7.86 separado, os seis carregaram, renderizaram igual (6e-8) e o projeto reabriu com os valores.
- Nao cobre tela, peso no DSP, modulos de fabrica nem conversores. O firmware inteiro nao roda em tempo real: o simulador do DSP e lento demais. Efeito novo: uma linha em `EFEITOS` e recompilar com o REAPER fechado.
- **Painel dentro do REAPER: plugin "Ampero II Stage"** (`plataforma/reaper/painel.c`, mesmo `.clap`, sha256 eeac5c10…, instalado). Abre `tools/sim/emu_reaper.py` em outro processo e encaixa a janela dele; a cadeia vem por memoria compartilhada. Semente: `plataforma/reaper/pedal/` (v29-SLOT-v2 com os seis `.clo` nos slots 1 a 6).
  - Conferido: cinco efeitos escolhidos no painel, knob, Sync, 90 BPM = som igual ao do plugin individual (diferenca 0); duas vias com ganho 1,5e-8; trocas com som tocando; no REAPER 7.86 separado, clique real, fechar/reabrir e recarregar o projeto sem mudar o som. **Funcionou no REAPER do dono (relato de 01/01/2027, sem detalhes).** Nao testado: Split e Mixer montados na tela.
  - Modulos de fabrica passam direto (inclusive T1meL1ne/B1gSky de DLY/RVB). Volume do patch, Split e Mixer finos nao sao reproduzidos.
  - **Mensagem do preset ao DSP na RAM do MCU: 0x20009C48, 0x648 bytes.** +4 ms por tempo; 12 entradas em 12+124*p (+0 slot, +2 ligado, +4 categoria, +8 efeito, +16 floats dos botoes); 0x5E4 entrada B; 0x5EC saida A (1 = FX SND), 0x5F0 nivel dB, 0x5F4 PAN; 0x5F8 saida B; 0x604 Split; 0x620 Mixer.
  - **Tk dentro de outro programa cai no primeiro clique:** em WM_MOUSEACTIVATE ele le o GWLP_USERDATA da janela principal alheia. Solucao: interceptar a mensagem e devolver 1; e pegar a posicao do mouse com ScreenToClient.

### Chip do DSP e desmontador (31/12/2026, **só no computador**)
- **O firmware foi montado para o ADSP-21573**, não para o SC589: só ele, entre os 34 chips do CCES 3.1.0, casa com os endereços de carga da L2 e da DDR e com os fins dos 4 heaps. Não tem Cortex-A5. A inscrição no chip não foi lida.
- Os geradores (`plataforma/slot.py`, `patch/patch_vfx_gain.py`) continuam com `-proc ADSP-SC589`. Carregador e efeitos empacotados (T1meL1ne, B1gSky, gain, tremolo), com adaptador de slot e bibliotecas, saem **idênticos byte a byte** para o 21573. O caminho do `patch_vfx_gain.py` (`-Os`) não foi comparado.
- **Testes de áudio migrados para o ADSP-21573:** `vfx_e2e.py`, `slot_e2e.py`, `slot_um_efeito.py`, `clo_fabrica_sim.py` e `tools/analise/heap.py`. Chip, compilação e execução ficam só em `tools/sim/chip.py`; memória em `tools/sim/harness_21573.ldf`. Uso e comandos iguais.
  - Antes e depois (SC589/21569 contra 21573), nos dois núcleos: todas as capturas de som idênticas bit a bit; medida do heap idêntica (só núcleo 1). O firmware original, sem os efeitos, é reprovado, como deve ser.
  - O programa de teste fica onde o firmware não aponta: L2 `0x20000000..0x2000FFFF`, DDR `0x80FA0000..0x80FFFFFF` e `0x8A000000..0x8BFFFFFF`. Não usar abaixo de `0x80F88000`: são as janelas do carregador no núcleo 2.
  - Este chip tem menos L1 livre: capturas longas vão para a DDR (`USE_SDRAM` no LDF). Conferido com 192 blocos do T1meL1ne na v25, com ecos: 12.288 de 12.288 amostras idênticas em cada núcleo.
  - O `vfx_e2e.py` sozinho só informa o erro e termina com código 0; quem reprova é `plataforma/verificar.py` (limite 1e-4). Os 24 blocos dele são 17 ms: não chegam ao primeiro eco (40 ms). Para delay, usar um `PAINEL` de uns 190 blocos.
  - No `CCES_runner`, o primeiro SHARC é o núcleo 1; com 0 dá "Invalid proc id". A mensagem "Failed to find prerequisite RUN_AFTER_LOAD for core 0" aparece e não atrapalha.
  - Versões anteriores em `tools/sim/anterior_sc589_21569/`. `harness.ldf` e `harness_21569.ldf` ficaram no lugar; o primeiro ainda serve aos `probe_*.c` rodados à mão.
- Desmontador completo, com o `elfdump` da ADI: `python -I tools/sdis.py <núcleo> <SW início> [SW fim]` na pasta `<repo>\ampero2-dsp`. Zero falhas em 832 mil instruções; lê o que o Ghidra não lê.

### Qual núcleo alimenta as saídas (31/12/2026, **só leitura do firmware**)
- **O núcleo 1 transmite todas as saídas.** O núcleo 2 não acessa as portas de áudio (SPORT0..3).
- **A mistura final pode vir do núcleo 2.** Se o preset tem bloco no núcleo 2 (meia-palavra +0x76 = 2) e `0x25C722` não é 1, o núcleo 2 faz o roteamento e a mistura; o núcleo 1 recebe o resultado, termina e transmite. Sem bloco no núcleo 2, o núcleo 1 faz tudo. Outras duas condições mudam a escolha e não foram decifradas.
- Bate com o pedal: roteamento alterado só no núcleo 1 (v3) não fez efeito; nos dois (v4), funcionou.
- **Na prática:** mudança de roteamento ou mistura vai nos dois núcleos. Processo sobre a saída inteira vai só no núcleo 1, a partir de SW `0x8F39A0`, onde os dois casos se juntam.
- Endereços e detalhes: `docs/firmware-map.md`, seção 2l.

### Qual porta vai para cada saída (31/12/2026, **só leitura do firmware**)

| Saída | Código no menu | Barramento (núcleo 1) | Porta |
|---|---|---|---|
| Unbal. | 4 | `0x2C5298` | SPORT0, linha 0 |
| FX SND | 1 | `0x2C5498` | SPORT0, linha 1 |
| Bal.&Phones | 5 | `0x2C5398` | SPORT3, linhas 0 e 1 (mesmo som nas duas) |
| USB 1/2 e 3/4 (deduzido) | - | `0x2C5798` e `0x2C5898` | SPORT1, linhas 0 e 1 |
| USB 5/6 e 7/8 (deduzido) | - | `0x2C5998` e `0x2C5A98` | SPORT2, linhas 0 e 1 |

- Código 0 (All Outputs) escreve em Unbal. e Bal.&Phones, **não** no FX SND.
- Para processar uma saída só, basta mexer no barramento dela, no núcleo 1, a partir de SW `0x8F39A0`.
- XLR e fone recebem o mesmo sinal, mas por linhas separadas. Separar os dois exige barramento novo e mudar a conversão (SW `0x8F3DC7`).
- Não verificado: qual linha da SPORT3 é o XLR e qual é o fone; o caminho na placa depois dos pinos; nada disto foi testado no pedal. Pinos e endereços: seção 2m do mapa.
- Plano do efeito 2 em 1 (delay + reverb em um bloco): `docs/PLANO-2EM1.md` (aprovado em 31/12 e construído na v30).

### v30: bloco 2 em 1 "T1me+Sky" (31/12/2026, **só emulador e simulador; ainda não gravada**)
- `UI-QUAD-v30-TESTE.bin`, sha256 cb277d14…, = v29 + `patch/patch_duo.py`. Ocupa o **Tape Delay S** (DLY 8, ID 0x0B000021). Nenhum drive foi cedido.
- **Não copia os efeitos:** `target/ampero2-stage/duo.c` cria e chama T1meL1ne e B1gSky pelas tabelas da fábrica, em sequência; por isso tem os 6 + 6 tipos. 706 de 2744 bytes por núcleo.
  Mexer em T1meL1ne/B1gSky (ordem dos botões, posição) muda também este bloco. Juntar os dois num código só exigiria 6172 bytes, com 4768 livres no maior trecho.
- Só o miolo do Tape Delay S foi usado (0x83A4F4..0x83AA50 / 0x9D31A4..0x9D3700): a função 0x83AAC2 / 0x9D3772 é chamada pelo Tremolo Delay.
- Botões: Dly Mix, Time, Feedback, Dly Type, Dly Tone, Mod (dos dois), Rev Type, Rev Mix, Decay, Rev Tone, Sync, Trail. Pre Delay fixo em 20 ms.
- Texto dos valores: tabela de formatadores (31 ponteiros por efeito após a lista de IDs); colunas 3 e 6 apontam para `tipo_delay` / `tipo_reverb`.
- Som: `tools/sim/duo_e2e.py <imagem> <pasta> <1|2> [sync]`: 12288 de 12288 amostras idênticas a T1meL1ne -> B1gSky do computador em cada núcleo; Sync conferido no núcleo 2.
- Memória: cerca de 885 mil bytes; o Tape Delay S original pedia 1.427.896.
- **Ciclos no simulador** (por bloco de 32 quadros, núcleo 1; não inclui a espera real da memória externa): Digital Delay S 6473 (custo 64), Studio 19194 (134), Combo Spring 40797 (243): quase uma reta.
  T1meL1ne 14725 (custo de tabela 110, coerente); **B1gSky 32002 (tabela 166; pela reta seria uns 197, está subestimado)**; T1me+Sky média 46933, pico 52445 -> custo gravado 305 (27,2%).
- Custos dos delays: 32 floats em 0xB8DC4 da imagem, por posição.
- Patches que usavam o Tape Delay S passam a tocar este bloco, com os valores antigos nos botões novos. O editor do PC não foi alterado.
- Amostras: `tools/amostras_duo.py`, em `amostras_duo\`.
- Correção: a regravação por MODE + 6 + 7 **já funcionou** neste pedal em 31/12 (relato do dono, etapas do carregador de slots, com a UI-FS-v6-TIPOS).

## Split At + Parallel (v31, 31/12/2026)
- `UI-QUAD-v31-TESTE.bin`, sha256 831ac533…, = v30 + `patch/patch_paralelo.py` + telas novas. **Só emulador e simulador SHARC; tela aprovada pelo dono no emulador; ainda não gravada.** Pedido do dono (2 fotos: 0/6 e 4/1): s blocos em série, p na A em paralelo com p na B, junção, resto em série, uma saída. Limite: s + 2p <= 12, s de 0 a 10.
- **No patch:** Split (+0x954) = s, com s=6 gravado como **11** (6 continua sendo a série); Mixer (+0x955) = **16 + p**. O editor do PC e as firmwares anteriores (v30 para trás) não conhecem esses valores.
- **Mensagem ao DSP:** o campo Split (msg+0x604) leva `(b | src<<4 | out<<8) - 0x5F7` (b = 1a posição da B, src = buffer copiado para a B, out = buffer final da A); -1 segue sendo "sem Split". Mixer (msg+0x620) = 5 junta no meio, 6 junta na saída. Rotina MCU 0x4BE0C reescrita em `patch/paralelo.c`; caves nos dois núcleos em `patch_paralelo.py`.
- **Tipo 6 do nó = JUNÇÃO (Mixer)**, não FX LOOP (corrige a nota da v25).
- **Defeito antigo corrigido:** da v4 à v30, patches com Mixer de fábrica ou com duas entradas (Split -1) tinham a cadeia B começando na posição errada no DSP.
- 0xA170 grava Mixer = -1 sempre que o Split muda: regravar o Mixer depois. 0x26780, ao ler o patch, volta à série se 2 de 3 forem verdade: Split = 6, IN B = 5, OUT A = Chain B. Testes devem mudar o Split pelos ajustes, não direto na RAM.
- **Tela:** `patch/ui/pedal_paralelo.c`; com o Split escolhido, células 1-3 = Split At, Parallel, Saidas (Uma / A e B) e 4-6 = cartões de fábrica. Knobs: `bl` em 0x80E084E4 e 0x80E08752.
- **Espaço:** tabelas e textos das telas (.rodata) foram para o meio do QR B, off 0x362000..0x36D000. Não usar essa faixa em outro mod.
- **Ordem da montagem:** patch_ui_patch, patch_muda_v6, patch_tipo_nomes, patch_split_baixo, **patch_paralelo, patch_duo**.
- Prova de áudio: `tools/sim/paralelo_rota.py <imagem> <pasta> <1|2>` (1204 de 1204 em cada núcleo). Testes de tela: `tools/sim/testes/`.
- **Falha rara do emulador (31/12):** capturada na IRQ 150. O ampero2-emu não limpava o ITSTATE ao entregar interrupções, então o `push` inicial podia ser pulado; com ITSTATE sujo de propósito a queda se repete, e com a correção em `emu_rapido.py` não. Causa muito provável, e só do emulador (o processador real limpa sozinho).
