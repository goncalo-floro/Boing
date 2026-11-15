# ProjetoTPJ

Protótipo inicial de um plataformer feito com Pygame. Controla a bola
com as setas ou com A/D: ela salta automaticamente ao aterrar e destrói a
plataforma atingida.

## Executar

Instala as dependências e inicia o jogo:

```bash
python -m pip install -r requirements.txt
python main.py
```

Ao arrancar, escolhe **Modo online** para ligar ao servidor e jogar no mapa
predefinido, ou **Modo local** para selecionar um ficheiro CSV do computador e
abrir esse nível sem ligação ao servidor. Depois do nível local, o ecrã de
resultado permite tentar novamente ou voltar ao lobby. No scoreboard online,
podes escolher jogar novamente ou voltar ao lobby principal. Durante a ligação
ao servidor, **Back to lobby** ou `Esc` regressa ao lobby principal; ao escolher
Online novamente, é criada uma nova ligação.

Para iniciar o servidor multijogador, abre outro terminal na pasta do projeto
e executa:

```bash
python server.py
```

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
