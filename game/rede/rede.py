import random
import time

from game.constantes import ROOM_LIST_MIN_INTERVAL
from game.rede.fantasma import Fantasma
from game.rede.ligacao import Ligacao
from game.rede.mensagem import Mensagem
from game.rede.partida import Partida
from game.rede.salas import ListaSalas, Sala, clean_room_name, lock_for


class Rede:
    """Facade da rede: é a única classe que o resto do jogo conhece.

    Por dentro junta três peças que não se conhecem entre si:
    - Ligacao: socket multicast e fila de mensagens recebidas;
    - ListaSalas: que salas existem na rede (todas as mensagens contam);
    - Partida: o jogo na nossa sala (só recebe as mensagens dessa sala).

    O update() é chamado uma vez por frame pelo engine (Update Method).
    Em local o motor usa a RedeLocal (Null Object), com a mesma interface.
    """

    online = True

    def __init__(self) -> None:
        self.token = f"{random.getrandbits(32):08x}"
        self.room: str | None = None  # id da sala; None: ainda a escolher
        self.room_code = ""  # código que escrevemos para entrar ("" se pública)
        self.ligacao = Ligacao()
        self.salas = ListaSalas()
        # Última resposta a request_room_list() e quando foi dada.
        self._room_list: list[Sala] = []
        self._room_list_at: float | None = None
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

    def request_room_list(self) -> list[Sala]:
        """Pede a lista de salas, como quem faz um pedido a um servidor.

        Hoje quem responde é a ListaSalas local (montada a partir dos "hello"
        da rede); com um servidor, só este método teria de mudar. Tal como um
        servidor faria, pedidos seguidos (menos de ROOM_LIST_MIN_INTERVAL
        entre eles) recebem a última resposta em vez de uma nova.
        """
        now = time.perf_counter()
        if (
            self._room_list_at is None
            or now - self._room_list_at >= ROOM_LIST_MIN_INTERVAL
        ):
            self._room_list = self.salas.as_list()
            self._room_list_at = now
        return list(self._room_list)

    def find_room(self, room_id: str) -> Sala | None:
        return self.salas.find(room_id)

    def join_room(
        self,
        room_id: str,
        name: str,
        code: str,
        map_name: str,
        map_signature: str,
        as_host: bool = False,
    ) -> None:
        """Entra numa sala; com código, a sala é (ou fica) privada.

        O mapa (nome + hash) vai no "hello", para que só entre quem o tem igual.
        as_host: True para quem cria a sala, que passa a ser o host.
        """
        self.leave_room()
        self.room = room_id
        self.room_code = code
        self.partida.reset(
            lock_for(room_id, code),
            clean_room_name(name),
            map_name,
            map_signature,
            as_host,
        )

    @property
    def room_name(self) -> str:
        return self.partida.room_name

    @property
    def room_map_name(self) -> str:
        return self.partida.map_name

    @property
    def room_is_private(self) -> bool:
        return bool(self.partida.lock)

    def leave_room(self) -> None:
        if self.room is not None:
            self._send("bye")
        self.room = None
        self.room_code = ""
        self.partida.reset()

    def close(self) -> None:
        self.leave_room()
        self.ligacao.close()

    # --- Ações da partida, usadas pelos menus e pelo jogo -------------------

    def start(self) -> None:
        self.partida.start()

    def sync_ball(self, ball, running: bool, dt: float) -> None:
        """Chamado a cada frame; só envia a bola quando os outros a deixariam de prever."""
        self.partida.sync_ball(ball, running, dt)

    def send_finish(self, tempo: float) -> None:
        self.partida.send_finish(tempo)

    def restart(self) -> None:
        self.partida.restart()

    # --- Estado da partida, lido pelos menus e pelo desenho -----------------

    @property
    def started(self) -> bool:
        return self.partida.started

    @property
    def can_start(self) -> bool:
        return self.partida.can_start

    @property
    def is_host(self) -> bool:
        return self.partida.is_host

    @property
    def host_id(self) -> int | None:
        """Id (cor) do host no lobby; None se ainda não se sabe."""
        return self.partida.host_id

    @property
    def seed(self) -> int | None:
        return self.partida.seed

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
    def others(self) -> dict[int, Fantasma]:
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
