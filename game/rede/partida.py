import time
from collections.abc import Callable
from enum import Enum, auto

from game.rede.fantasma import Fantasma, ModeloBola, Snapshot
from game.rede.mensagem import Mensagem


MIN_PLAYERS = 2
MAX_PLAYERS = 4
KEEPALIVE_INTERVAL = 0.5
TIMEOUT = 5.0  # segundos sem mensagens até um jogador ser esquecido
# Quanto tempo depois do último "start" alheio continuamos a ver o jogo como ocupado.
BUSY_TIME = 1.5
# Quanto tempo quem entra espera que lhe digam quem é o host antes de eleger um.
HOST_WAIT = 2.0
# A bola só é enviada quando muda (salto, dive, direção...); este snapshot
# periódico repara o fantasma dos outros se algum desses pacotes se perder.
BALL_HEARTBEAT = 0.3
# Um evento perdido (ex.: o salto) deixaria o fantasma a cair até ao próximo
# snapshot; por isso cada evento é reenviado (igual, com o mesmo seq) mais
# umas vezes, espaçadas para sobreviver a perdas em rajada.
EVENT_REPEATS = 3
EVENT_REPEAT_INTERVAL = 0.05


class Fase(Enum):
    LOBBY = auto()
    JOGO = auto()
    FIM = auto()  # toda a gente chegou: estamos no scoreboard


class Partida:
    """Estado de uma sala: lobby, ids, início, posições e resultados.

    O que o servidor decidia é calculado localmente da mesma forma em todos
    os jogos. Não conhece o socket: recebe as mensagens da sua sala em
    handle() e envia através da função send que lhe é dada.
    """

    def __init__(self, token: str, send: Callable[..., None]) -> None:
        self.token = token
        self._send = send
        self._handlers = {
            "hello": self._on_hello,
            "bye": self._on_bye,
            "start": self._on_start,
            "bola": self._on_bola,
            "fin": self._on_fin,
        }
        self._last_keepalive = 0.0
        # Envio da nossa bola: número do próximo snapshot, a bola e o x do
        # frame anterior (para medir vx), quando foi o último envio, o último
        # evento (para o reenviar) e a "sombra", ou seja, o que os outros
        # estão a prever da nossa bola.
        self._seq = 0
        self._ball = None
        self._ball_x = 0.0
        self._last_ball_sync = 0.0
        self._event: Snapshot | None = None
        self._repeats_left = 0
        self._shadow: ModeloBola | None = None
        self.reset()

    def reset(
        self,
        lock: str = "",
        name: str = "",
        map_name: str = "",
        map_signature: str = "",
        as_host: bool = False,
    ) -> None:
        """Volta ao estado de quem acabou de entrar numa sala.

        as_host: quem cria a sala começa como host; quem entra numa que já
        existe fica a saber quem é o host pelos "hello" dos outros.
        """
        # Anunciados no "hello" para a lista de salas: o cadeado (hash do
        # código, "" se a sala for pública), o nome e o mapa (nome + hash).
        self.lock = lock
        self.room_name = name
        self.map_name = map_name
        self.map_signature = map_signature
        # Token do host (o único que pode carregar START); None: ainda não sabemos.
        self.host: str | None = self.token if as_host else None
        # Se ninguém nos disser quem é o host até aqui, elegemos um nós próprios.
        self._host_deadline = time.perf_counter() + HOST_WAIT
        self.host_id: int | None = None
        self.player_id: int | None = None
        self.full = False
        self.lobby_players: list[int] = []
        # token -> (instante da última mensagem, tipo dessa mensagem)
        self.peers: dict[str, tuple[float, str]] = {}
        self._busy_until = 0.0
        self._back_to_lobby()

    @property
    def started(self) -> bool:
        return self.fase is not Fase.LOBBY

    @property
    def is_host(self) -> bool:
        return self.host == self.token

    @property
    def can_start(self) -> bool:
        return (
            self.fase is Fase.LOBBY
            and self.is_host
            and self.player_id is not None
            and MIN_PLAYERS <= len(self.lobby_players) <= MAX_PLAYERS
        )

    def update(self, now: float) -> None:
        for ghost in self.others.values():
            ghost.update(now)
        self._forget_silent_peers(now)
        if self.host is None and now >= self._host_deadline:
            # Ninguém anunciou um host (a sala esvaziou entretanto, ou só
            # há jogos antigos): escolhe-se um como quando o host sai.
            self._elect_host()
        if self.fase is Fase.LOBBY:
            self._refresh_lobby(now)
        elif self.fase is Fase.JOGO:
            self._check_end()
        self._send_keepalive(now)

    def handle(self, msg: Mensagem, now: float) -> None:
        self.peers[msg.token] = (now, msg.kind)
        handler = self._handlers.get(msg.kind)
        if handler is None:
            return
        try:
            handler(msg.token, list(msg.fields))
        except ValueError:
            pass  # mensagem mal formada: ignora-se

    def start(self) -> None:
        if not self.can_start:
            return
        players = self._lobby_tokens()[:MAX_PLAYERS]
        self._send("start", *players)
        self._begin(players)

    def sync_ball(self, ball, running: bool, dt: float) -> None:
        """Chamado a cada frame do jogo; só envia quando é preciso.

        A sombra avança com a mesma física e o mesmo dt que a bola real.
        Enquanto as duas coincidem, os outros estão a prever bem a nossa bola
        e não se envia nada; quando algo muda a trajetória (aterrar, dive,
        mudar de direção, morrer...) elas separam-se e vai um snapshot novo.
        """
        now = time.perf_counter()
        # Bola nova (novo jogo ou restart): o salto de x não é velocidade.
        if ball is self._ball and dt > 0:
            vx = (ball.x - self._ball_x) / dt
        else:
            vx = 0.0
        self._ball = ball
        self._ball_x = ball.x
        frozen = not running

        if self._shadow is not None:
            self._shadow.step(dt)
        since_last = now - self._last_ball_sync

        if self._shadow is None or self._shadow.diverges(ball, vx, frozen):
            self._send_snapshot(ball, vx, frozen, now, EVENT_REPEATS)
        elif self._repeats_left and since_last >= EVENT_REPEAT_INTERVAL:
            # O mesmo evento outra vez (mesmo seq): quem já o tem ignora-o.
            self._repeats_left -= 1
            self._last_ball_sync = now
            self._send("bola", *self._event.fields())
        elif since_last >= BALL_HEARTBEAT:
            self._send_snapshot(ball, vx, frozen, now, 0)

    def _send_snapshot(
        self, ball, vx: float, frozen: bool, now: float, repeats: int
    ) -> None:
        snap = Snapshot(
            self._seq,
            now,
            ball.x,
            ball.y,
            vx,
            ball.velocity_y,
            ball.state.name,
            frozen,
        ).rounded()
        self._seq += 1
        self._event = snap
        self._repeats_left = repeats
        self._last_ball_sync = now
        self._send("bola", *snap.fields())
        # A sombra parte do snapshot já arredondado, tal como os outros.
        if self._shadow is None:
            self._shadow = ModeloBola(snap)
        else:
            self._shadow.apply(snap)

    def send_finish(self, tempo: float) -> None:
        # Enviado em cada frame depois de chegar, caso algum pacote se perca.
        self.finish_times.setdefault(self.token, tempo)
        self._send("fin", f"{self.finish_times[self.token]:.2f}")

    def restart(self) -> None:
        # Basta voltar ao lobby: o nosso "hello" faz os outros voltarem também.
        self._back_to_lobby()

    def _send_keepalive(self, now: float) -> None:
        if now - self._last_keepalive < KEEPALIVE_INTERVAL:
            return
        self._last_keepalive = now
        if self.fase is Fase.LOBBY:
            self._send(
                "hello",
                self.lock,
                self.room_name,
                self.map_name,
                self.map_signature,
                self.host or "",
            )
        elif self.fase is Fase.FIM:
            # Continuar a mandar o tempo garante que quem ainda joga o recebe.
            self._send("fin", f"{self.finish_times[self.token]:.2f}")
        else:
            # Repetir o "start" cobre quem o perdeu e avisa quem chega que o jogo já começou.
            self._send("start", *self.players)

    def _begin(self, players: list[str]) -> None:
        self.players = players
        self.finish_times = {}
        self.player_id = players.index(self.token) + 1
        self.full = False
        self.fase = Fase.JOGO
        # A primeira bola do jogo vai logo, sem esperar pelo heartbeat.
        self._shadow = None

    def _back_to_lobby(self) -> None:
        self.fase = Fase.LOBBY
        # Tokens da partida, pela ordem que dá o id (índice + 1).
        self.players: list[str] = []
        # token -> tempo de quem já chegou ao fim (eu incluído)
        self.finish_times: dict[str, float] = {}
        # id -> fantasma da bola desse jogador
        self.others: dict[int, Fantasma] = {}
        # Classificação final [(id, tempo), ...]; None enquanto o jogo decorre.
        self.results: list[tuple[int, float]] | None = None

    def _check_end(self) -> None:
        # Só contam os jogadores que ainda estão ligados; quem saiu não trava o fim.
        present = [t for t in self.players if t == self.token or t in self.peers]
        if not all(t in self.finish_times for t in present):
            return
        self.results = sorted(
            ((self._pid(t), tempo) for t, tempo in self.finish_times.items()),
            key=lambda result: result[1],
        )
        self.fase = Fase.FIM

    def _lobby_tokens(self) -> list[str]:
        """Tokens de quem está no lobby (eu incluído), por ordem de id."""
        waiting = [t for t, (_, kind) in self.peers.items() if kind == "hello"]
        return sorted([*waiting, self.token])

    def _refresh_lobby(self, now: float) -> None:
        # Todos ordenam os mesmos tokens, por isso todos chegam aos mesmos ids.
        tokens = self._lobby_tokens()
        index = tokens.index(self.token)
        self.full = index >= MAX_PLAYERS or now < self._busy_until
        self.player_id = None if self.full else index + 1
        self.lobby_players = list(range(1, min(len(tokens), MAX_PLAYERS) + 1))
        in_lobby = tokens[:MAX_PLAYERS]
        self.host_id = in_lobby.index(self.host) + 1 if self.host in in_lobby else None

    # --- Host ---------------------------------------------------------------
    # Sem servidor, cada jogo decide quem é o host com as mesmas regras, por
    # isso todos chegam ao mesmo:
    # - quem cria a sala é o host, e cada "hello" diz quem é o host;
    # - quem entra adota o host anunciado (se for alguém que está na sala);
    # - se o host sai, o novo host é o menor token de quem ficou na sala;
    # - se dois hosts forem anunciados (ex.: rede partida e voltou a juntar),
    #   fica o de menor token.

    def _host_present(self, token: str | None) -> bool:
        return token is not None and (token == self.token or token in self.peers)

    def _consider_host(self, announced: str) -> None:
        if not self._host_present(announced):
            return  # vazio, ou alguém que já saiu (ou que ainda não ouvimos)
        if not self._host_present(self.host):
            self.host = announced
        elif announced != self.host:
            self.host = min(announced, self.host)

    def _elect_host(self) -> None:
        self.host = min([self.token, *self.peers])

    def _pid(self, token: str) -> int | None:
        """Id de um jogador da partida atual (None se não estiver nela)."""
        if token not in self.players:
            return None
        return self.players.index(token) + 1

    def _forget(self, token: str) -> None:
        self.peers.pop(token, None)
        pid = self._pid(token)
        if pid is not None:
            self.others.pop(pid, None)  # o fantasma desaparece com o jogador
        if token == self.host:
            self._elect_host()  # o host saiu: passa para quem ficou

    def _forget_silent_peers(self, now: float) -> None:
        for token in [t for t, (seen, _) in self.peers.items() if now - seen > TIMEOUT]:
            self._forget(token)

    def _on_hello(self, token: str, fields: list[str]) -> None:
        if len(fields) > 4:
            self._consider_host(fields[4])
        # Um jogador da partida voltou ao lobby (carregou "Play again"):
        # quem está no scoreboard volta com ele, como fazia o servidor.
        if self.fase is Fase.FIM and token in self.players:
            self._back_to_lobby()

    def _on_bye(self, token: str, fields: list[str]) -> None:
        self._forget(token)

    def _on_start(self, token: str, fields: list[str]) -> None:
        if self.fase is not Fase.LOBBY:
            return  # repetição de um start que já tratámos
        if self.token in fields:
            self._begin(fields)
        else:
            # Começou um jogo sem nós: ficamos de fora enquanto ele durar.
            self._busy_until = time.perf_counter() + BUSY_TIME

    def _on_bola(self, token: str, fields: list[str]) -> None:
        pid = self._pid(token)
        if self.fase is not Fase.JOGO or pid is None:
            return  # bola de outra partida
        snap = Snapshot.from_fields(fields)
        now = time.perf_counter()
        ghost = self.others.get(pid)
        if ghost is None:
            self.others[pid] = Fantasma(snap, now)
        else:
            ghost.receive(snap, now)

    def _on_fin(self, token: str, fields: list[str]) -> None:
        if self.fase is Fase.LOBBY or token not in self.players:
            return
        (tempo,) = fields
        self.finish_times.setdefault(token, float(tempo))
