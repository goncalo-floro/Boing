# ProjetoTPJ

Protótipo inicial de um plataformer feito com Pygame. Controla a bola
com A/D (S faz dive; as teclas mudam-se no menu **Controls**): ela salta
automaticamente ao aterrar e destrói a plataforma atingida.

## Executar

Instala as dependências e inicia o jogo:

```bash
python -m pip install -r requirements.txt
python main.py
```

Ao arrancar, escolhe **Modo online** para jogar com outros jogadores da mesma
rede, num dos mapas da pasta `maps/`, ou **Modo local** para selecionar um ficheiro CSV do
computador e abrir esse nível sozinho. Depois do nível local, o ecrã de
resultado permite tentar novamente ou voltar ao lobby. No scoreboard online,
podes escolher jogar novamente ou voltar ao lobby principal. No lobby de uma
sala, **Leave room** ou `Esc` sai da sala e volta à lista de salas.

## Multijogador

Não há servidor: os jogos falam diretamente uns com os outros por UDP
multicast (grupo `239.255.0.1`, porta `8081`). Basta que todos os jogadores
estejam na **mesma rede local** e corram `python main.py`. Também dá para abrir
vários jogos no mesmo computador para testar.

- Cada jogo gera um identificador aleatório; os ids/cores (1-4) saem da
  ordenação desses identificadores, por isso todos os jogos chegam aos mesmos.
- Só o **host** da sala pode carregar **START** (no lobby aparece `host` por
  baixo da sua cor; os outros veem "Waiting for the host to start..."). Quem
  cria a sala é o host. Se o host sair (ou deixar de responder durante 5 s),
  o novo host é escolhido por todos com a mesma regra (o menor identificador
  de quem ficou), por isso todos chegam ao mesmo sem precisar de servidor.
- Quem chegar depois de uma partida começar fica a ver "Lobby is full" até
  essa partida acabar.
- Se os outros jogadores não aparecerem, confirma que a firewall deixa passar
  UDP na porta `8081` (o Windows costuma perguntar na primeira vez) e que a
  rede não bloqueia multicast (algumas redes de universidade/hotspots
  bloqueiam).

### Salas

Ao escolher **Modo online** aparece a lista das salas que existem na rede.
Cada sala tem até 4 jogadores e joga-se independentemente das outras.

- **Create room** (`C`): pede o nome da sala, o **mapa** (setas
  esquerda/direita ou clique, entre os `.csv` válidos da pasta `maps/`) e um
  código opcional. Sem código a sala é **pública**; com código é **privada**.
- Todos os jogadores da sala têm de ter o mapa na sua pasta `maps/`, com o
  mesmo nome e o mesmo conteúdo (a sala anuncia o nome e um hash do mapa).
  Salas cujo mapa não tens aparecem a cinzento com `no map: <nome>`.
- A lista não muda a cada frame: é pedida de 3 em 3 segundos (como se fosse a
  um servidor) ou quando carregas **Refresh** / `R`; o topo mostra há quanto
  tempo foi atualizada. Ao entrar, o estado atual da sala é confirmado; se já
  não der para entrar, a lista é atualizada.
- Para entrar, clica na sala ou carrega `1`-`5`. Numa sala pública entra-se
  logo; numa privada (marcada com `private`) é pedido o código.
- Ao lado do nome aparece o id da sala (ex.: `#K7QF`), que distingue salas com
  o mesmo nome. Salas cheias ou a jogar aparecem a cinzento.
- O código nunca é enviado pela rede, só um hash dele. Como não há servidor,
  isto evita que o código ande à vista, mas não é segurança a sério.

## Editor de mapas

No menu principal, **Map Editor** (`E` ou `3`) abre a lista dos projetos de
mapas deste computador. Cada projeto fica em `map_projects/<nome>.csv` (pasta
fora do git), no mesmo formato dos mapas, e só passa para `maps/` quando é
exportado. **New project** (`N`) pede o nome e o modo (competitivo ou coop).

No editor:

- **Vistas P1-P4** (no topo, ou teclas `1`-`4`): o mapa como cada jogador o
  vê. Só as plataformas de jogador mudam entre vistas; as de outros jogadores
  aparecem só com o contorno. Os quadradinhos por baixo de cada plataforma de
  jogador mostram a que jogadores pertence.
- **Mode** (ou `M`): alterna entre competitivo e coop.
- **Platforms**: o que se pinta. Na **Player platform** escolhem-se os
  jogadores em **Players** (P1-P4); todas as outras são automaticamente de
  todos os jogadores. **Start** e **Victory** só podem existir uma de cada:
  pôr outra tira a antiga.
- Dois modos (no topo, ou `Tab` para trocar):
  - **Place**: o botão esquerdo pinta (dá para arrastar), o direito apaga e o
    do meio copia a casa para a ferramenta;
  - **Move**: arrastar com o rato move a vista. Manter `Espaço` premido faz o
    mesmo sem sair do modo Place.
- **Zoom** (botões `-`/`+` no topo, `Ctrl` + roda ou teclas `-`/`+`): de 25% a
  140%, para ver e chegar a todo o mapa, mesmo nos grandes. Roda do rato /
  setas também fazem scroll (`Shift` + roda na horizontal).
- **Columns**/**Rows** mudam o tamanho (as linhas entram e saem no topo).
  `Ctrl` + `Z` desfaz e `Ctrl` + `Y` (ou `Ctrl` + `Shift` + `Z`) refaz.
- A barra de baixo mostra se o mapa cumpre as regras: as mesmas que o jogo
  verifica ao abrir um mapa (caminhos móveis retos com 2+ casas, no máximo
  uma plataforma inicial) e ainda ter exatamente uma plataforma inicial
  (**Start**) e uma de vitória (**Victory**). Caminhos inválidos ficam a vermelho.
- **Save** (`Ctrl` + `S`) guarda o projeto; nada é guardado sozinho (o `*` ao
  lado do nome indica alterações por guardar). Sair (**Back**/`Esc`) com
  alterações por guardar avisa primeiro; carregar outra vez sai sem guardar.
  Exportar também não guarda o projeto. **Export** (`Ctrl` + `E`) só funciona com as regras cumpridas e
  escreve `maps/<nome>.csv`: daí em diante joga-se no **Modo local** ou numa
  sala online. Se já existir um mapa diferente com esse nome, pede para
  carregar Export outra vez antes de o substituir.

## Dev tools

No **Modo local**, durante a partida, carrega em `Ctrl` + `Shift` + `G` para mostrar ou esconder
as ferramentas de desenvolvimento:

- **Caixas de colisão** das plataformas: contorno verde, com a aresta que
  colide a amarelo (a de cima nas normais, a de baixo na inversa). O laser
  aparece a vermelho e as plataformas de outros jogadores, que a tua bola
  ignora, a cinzento;
- **Plataformas móveis**: o caminho e a área percorrida no frame, a azul;
- **Bola**: o círculo de colisão a magenta e a velocidade vertical a laranja;
- **Painel de informação**: FPS e tempo de frame, posição e velocidade da
  bola, estado da bola e da partida, câmara e plataformas ativas/partidas.

No modo online as dev tools estão desativadas.

## Criar ou editar mapas

O mapa predefinido está em [`maps/default.csv`](maps/default.csv). A primeira
linha do CSV é a descrição do mapa. Se contiver `competition` (sem distinguir
maiúsculas de minúsculas), o modo é competitivo e o scoreboard online ordena
os jogadores pelo tempo. Caso contrário, o modo é cooperativo: todos os
jogadores ligados têm de chegar à saída para aparecer a vitória da equipa.
O mapa começa na segunda linha; todas as linhas têm de ter o mesmo número de
células. A largura do mapa define os limites horizontais; se for maior do que
o ecrã, a câmara acompanha o jogador ao longo do nível.

- `-1`: plataforma inicial indestrutível; a bola começa por cima dela;
- `0`: espaço vazio;
- `1`-`15`: plataforma, usando a máscara de bits dos jogadores;
- `16`: plataforma comum;
- `17`: plataforma de vitória;
- `18`: laser;
- `19`: plataforma saltitante; o salto automático ao tocar nela tem 1,5x a altura normal;
- `20`: caminho de uma plataforma móvel, os caminhos são só verticais ou horizontais, além disso entre plataformas é preciso sempre uma casa de distância.
- `21`: plataforma inversa; bloqueia e rebate a bola quando esta lhe bate por baixo, mas deixa-a passar pela parte de cima.

As casas `20` contíguas formam um caminho reto horizontal ou vertical, com pelo
menos duas casas. Cada caminho cria uma plataforma que começa numa casa
aleatória e percorre o caminho de um lado ao outro, repetidamente. Caminhos
separados criam plataformas móveis independentes.
O mapa pode ter no máximo uma casa `-1`; mapas antigos sem `-1` continuam a
usar a plataforma comum mais baixa como ponto de início.

Por exemplo, `3` (binário `0011`) cria uma plataforma para os jogadores 1 e 2(max 4 jogadores).
O jogo carrega o CSV predefinido por omissão; também é possível indicar outro
ficheiro ao criar o jogo com `Jogo(map_path="caminho/do/mapa.csv")`.
