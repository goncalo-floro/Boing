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
linha do CSV é uma descrição e é ignorada pelo jogo. O mapa começa na segunda
linha; todas as linhas do mapa têm de ter o mesmo número de células:

- `0`: espaço vazio;
- `1`-`15`: plataforma, usando a máscara de bits dos jogadores;
- `16`: plataforma comum;
- `17`: plataforma de vitória;
- `18`: laser.

Por exemplo, `3` (binário `0011`) cria uma plataforma para os jogadores 1 e 2.
O jogo carrega o CSV predefinido por omissão; também é possível indicar outro
ficheiro ao criar o jogo com `Jogo(map_path="caminho/do/mapa.csv")`.
