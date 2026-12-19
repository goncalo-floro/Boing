import math
import random
import time
from collections.abc import Callable

from game.constantes import (
    BALL_HEARTBEAT,
    BUSY_TIME,
    EVENT_REPEATS,
    EVENT_REPEAT_INTERVAL,
    HOST_WAIT,
    KEEPALIVE_INTERVAL,
    MAX_PLAYERS,
    MIN_PLAYERS,
    TIMEOUT,
)
from game.rede.fantasma import Fantasma, ModeloBola, Snapshot
from game.rede.mensagem import Mensagem





class FasePartida:
    started = True  # o jogo já começou: quem chega fica de fora

    def update(self, partida: "Partida", now: float) -> None:
        pass

    def keepalive(self, partida: "Partida") -> None:
        pass

    def on_hello(self, partida: "Partida", token: str) -> None:
        pass

    def on_start(self, partida: "Partida", players: list[str], seed: int) -> None:
        pass  # já começou: é uma repetição de um start que já tratámos

    def on_bola(self, partida: "Partida", pid: int, snap: Snapshot) -> None:
        pass


class Lobby(FasePartida):
    """À espera de jogadores: anuncia a sala e calcula ids e host."""

    started = False

    def update(self, partida: "Partida", now: float) -> None:
        partida._refresh_lobby(now)

    def keepalive(self, partida: "Partida") -> None:
        partida._send(
            "hello",
            partida.lock,
            partida.room_name,
            partida.map_name,
            partida.map_signature,
            partida.host or "",
        )

    def on_start(self, partida: "Partida", players: list[str], seed: int) -> None:
        if partida.token in players:
            partida._begin(players, seed)
        else:
            # Começou um jogo sem nós: ficamos de fora enquanto ele durar.
            partida._busy_until = time.perf_counter() + BUSY_TIME


class EmJogo(FasePartida):
    """A jogar: recebe as bolas dos outros e espera que todos cheguem."""

    def update(self, partida: "Partida", now: float) -> None:
        partida._check_end()

    def keepalive(self, partida: "Partida") -> None:
        # Repetir o "start" cobre quem o perdeu e avisa quem chega que o jogo já começou.
        partida._send("start", f"{partida.seed:08x}", *partida.players)
        if partida.token in partida.finish_times:
            partida._send_fin()  # já chegámos: o tempo segue com o keepalive

    def on_bola(self, partida: "Partida", pid: int, snap: Snapshot) -> None:
        now = time.perf_counter()
        ghost = partida.others.get(pid)
        if ghost is None:
            partida.others[pid] = Fantasma(snap, now)
        else:
            ghost.receive(snap, now)


class Fim(FasePartida):
    """Toda a gente chegou: estamos no scoreboard."""

    def keepalive(self, partida: "Partida") -> None:
        partida._send_fin()

    def on_hello(self, partida: "Partida", token: str) -> None:
        if token in partida.players:
            partida._back_to_lobby()


class Partida:
    """Estado de uma sala: lobby, ids, início, posições e resultados.

    O que o servidor decidia é calculado localmente da mesma forma em todos
    os jogos. Não conhece o socket: recebe as mensagens da sua sala em
    handle() e envia através da função send que lhe é dada. O que muda
    entre o lobby, o jogo e o fim está na fase atual (State).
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
        # Repetições do nosso "fin" que faltam e quando foi o último envio.
        self._fin_repeats_left = 0
        self._last_fin = 0.0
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
        return self.fase.started

    @property
    def is_host(self) -> bool:
        return self.host == self.token

    @property
    def can_start(self) -> bool:
        return (
            not self.started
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
        self.fase.update(self, now)
        self._repeat_fin(now)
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
        # O host sorteia a semente das plataformas móveis e manda-a no
        # "start", para todos começarem o mapa igual.
        seed = random.getrandbits(32)
        self._send("start", f"{seed:08x}", *players)
        self._begin(players, seed)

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
        """Chegámos ao fim. O jogo chama isto em cada frame, mas só a primeira
        vez conta: o "fin" vai já e mais EVENT_REPEATS vezes, como os eventos
        da bola, e depois segue com o keepalive."""
        if self.token in self.finish_times:
            return
        self.finish_times[self.token] = tempo
        self._fin_repeats_left = EVENT_REPEATS
        self._last_fin = time.perf_counter()
        self._send_fin()

    def _send_fin(self) -> None:
        self._send("fin", f"{self.finish_times[self.token]:.2f}")

    def _repeat_fin(self, now: float) -> None:
        if self._fin_repeats_left and now - self._last_fin >= EVENT_REPEAT_INTERVAL:
            self._fin_repeats_left -= 1
            self._last_fin = now
            self._send_fin()

    def restart(self) -> None:
        # Basta voltar ao lobby: o nosso "hello" faz os outros voltarem também.
        self._back_to_lobby()

    def _send_keepalive(self, now: float) -> None:
        if now - self._last_keepalive < KEEPALIVE_INTERVAL:
            return
        self._last_keepalive = now
        self.fase.keepalive(self)

    def _begin(self, players: list[str], seed: int) -> None:
        self.players = players
        self.seed = seed
        self.finish_times = {}
        self._fin_repeats_left = 0
        self.player_id = players.index(self.token) + 1
        self.full = False
        self.fase = EmJogo()
        # A primeira bola do jogo vai logo, sem esperar pelo heartbeat.
        self._shadow = None

    def _back_to_lobby(self) -> None:
        self.fase: FasePartida = Lobby()
        # Semente das plataformas móveis (vem no "start"); None fora de jogo.
        self.seed: int | None = None
        # Tokens da partida, pela ordem que dá o id (índice + 1).
        self.players: list[str] = []
        # token -> tempo de quem já chegou ao fim (eu incluído)
        self.finish_times: dict[str, float] = {}
        self._fin_repeats_left = 0  # sem tempo nosso, não há "fin" a repetir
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
        self.fase = Fim()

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
        self.fase.on_hello(self, token)

    def _on_bye(self, token: str, fields: list[str]) -> None:
        self._forget(token)

    def _on_start(self, token: str, fields: list[str]) -> None:
        seed, *players = fields  # sem campos: ValueError, ignora-se
        self.fase.on_start(self, players, int(seed, 16))

    def _on_bola(self, token: str, fields: list[str]) -> None:
        pid = self._pid(token)
        if pid is None:
            return  # bola de outra partida
        self.fase.on_bola(self, pid, Snapshot.from_fields(fields))

    def _on_fin(self, token: str, fields: list[str]) -> None:
        # Só conta quem joga esta partida (no lobby a lista está vazia).
        if token not in self.players:
            return
        (tempo,) = fields
        tempo = float(tempo)
        if not math.isfinite(tempo):
            return  # "nan" ou "inf" estragavam o scoreboard
        self.finish_times.setdefault(token, tempo)
