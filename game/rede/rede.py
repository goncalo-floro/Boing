import random
import time

from game.rede.ligacao import Ligacao
from game.rede.mensagem import Mensagem
from game.rede.partida import Partida
from game.rede.salas import ListaSalas, Sala


class Rede:
    """Facade da rede: é a única classe que o resto do jogo conhece.

    Por dentro junta três peças que não se conhecem entre si:
    - Ligacao: socket multicast e fila de mensagens recebidas;
    - ListaSalas: que salas existem na rede (todas as mensagens contam);
    - Partida: o jogo na nossa sala (só recebe as mensagens dessa sala).

    O update() é chamado uma vez por frame pelo engine (Update Method).
    """

    def __init__(self) -> None:
        self.token = f"{random.getrandbits(32):08x}"
        self.room: str | None = None  # None: ainda a escolher sala
        self.ligacao = Ligacao()
        self.salas = ListaSalas()
        self.partida = Partida(self.token, self._send)

    def update(self) -> None:
        now = time.perf_counter()
        for msg in self.ligacao.received():
            if msg.token == self.token:
                continue  # o loopback devolve as nossas próprias mensagens
            self.salas.track(msg, now)
            if msg.room == self.room:
                self.partida.handle(msg, now)
        self.salas.forget_silent(now)
        if self.room is not None:  # a escolher sala só se ouve, não se envia
            self.partida.update(now)

    def room_list(self) -> list[Sala]:
        return self.salas.as_list()

    def find_room(self, code: str) -> Sala | None:
        return self.salas.find(code)

    def join_room(self, code: str, public: bool = False) -> None:
        self.leave_room()
        self.room = code
        self.partida.reset(public)

    @property
    def room_is_public(self) -> bool:
        return self.partida.public

    def leave_room(self) -> None:
        if self.room is not None:
            self._send("bye")
        self.room = None
        self.partida.reset()

    def close(self) -> None:
        self.leave_room()
        self.ligacao.close()

    # --- Ações da partida, usadas pelos menus e pelo jogo -------------------

    def start(self) -> None:
        self.partida.start()

    def send_position(self, ball) -> None:
        self.partida.send_position(ball)

    def send_finish(self, tempo: float) -> None:
        self.partida.send_finish(tempo)

    def restart(self) -> None:
        self.partida.restart()

    # --- Estado da partida, lido pelos menus e pelo desenho -----------------

    @property
    def started(self) -> bool:
        return self.partida.started

    @property
    def player_id(self) -> int | None:
        return self.partida.player_id

    @property
    def full(self) -> bool:
        return self.partida.full

    @property
    def lobby_players(self) -> list[int]:
        return self.partida.lobby_players

    @property
    def others(self) -> dict[int, tuple[int, int, bool, str]]:
        return self.partida.others

    @property
    def results(self) -> list[tuple[int, float]] | None:
        return self.partida.results

    def _send(self, kind: str, *fields: object) -> None:
        if self.room is None:
            return
        self.ligacao.send(
            Mensagem(kind, self.room, self.token, tuple(str(f) for f in fields))
        )
