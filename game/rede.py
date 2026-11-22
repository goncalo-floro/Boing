import queue
import random
import socket
import struct
import threading
import time
from enum import Enum, auto


GROUP = "239.255.0.1"
PORT = 8081
MAX_PLAYERS = 4
KEEPALIVE_INTERVAL = 0.5
TIMEOUT = 5.0 
BUSY_TIME = 1.5


class Fase(Enum):
    LOBBY = auto()
    JOGO = auto()
    FIM = auto()


class Rede:
    """Ligação multicast sem servidor: cada jogo fala diretamente com os outros.

    Todas as mensagens vão para o mesmo grupo e levam o token de quem as
    enviou ("tipo:token,dados"). O que o servidor decidia (ids, lobby,
    início) é calculado localmente da mesma forma em todos os jogos.

    A thread de receção não mexe no estado do jogo: só põe as mensagens numa
    fila (Event Queue). O update() é chamado uma vez por frame pelo engine
    (Update Method) e é aí que as mensagens são aplicadas, na thread do jogo.
    """

    def __init__(self) -> None:
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        # Permite vários jogos no mesmo PC, todos à escuta na mesma porta.
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("", PORT))
        # TTL 1: os pacotes não passam do primeiro router (fica na rede local).
        self.sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
        membership = struct.pack(
            "4s4s", socket.inet_aton(GROUP), socket.inet_aton("0.0.0.0")
        )
        self.sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, membership)

        self.token = f"{random.getrandbits(32):08x}"
        self.fase = Fase.LOBBY
        self.player_id: int | None = None
        self.full = False
        self.lobby_players: list[int] = []
        # id -> (x, y, dead, nome do estado da bola)
        self.others: dict[int, tuple[int, int, bool, str]] = {}
        # Classificação final [(id, tempo), ...]; None enquanto o jogo decorre.
        self.results: list[tuple[int, float]] | None = None
        # token -> (instante da última mensagem, tipo dessa mensagem)
        self.peers: dict[str, tuple[float, str]] = {}
        # Tokens da partida, pela ordem que dá o id (índice + 1).
        self.players: list[str] = []
        self.finish_times: dict[str, float] = {}
        self._busy_until = 0.0
        self._last_keepalive = 0.0
        self._inbox: queue.Queue[tuple[str, str, list[str]]] = queue.Queue()
        self._handlers = {
            "hello": self._on_hello,
            "bye": self._on_bye,
            "start": self._on_start,
            "pos": self._on_pos,
            "fin": self._on_fin,
        }
        threading.Thread(target=self._receive, daemon=True).start()

    @property
    def started(self) -> bool:
        return self.fase is not Fase.LOBBY

    def update(self) -> None:
        now = time.perf_counter()
        self._process_messages(now)
        self._forget_silent_peers(now)
        if self.fase is Fase.LOBBY:
            self._refresh_lobby(now)
        elif self.fase is Fase.JOGO:
            self._check_end()
        self._send_keepalive(now)

    def _send(self, kind: str, *fields: object) -> None:
        msg = ",".join([self.token, *(str(f) for f in fields)])
        try:
            self.sock.sendto(f"{kind}:{msg}\n".encode(), (GROUP, PORT))
        except OSError:
            pass

    def _send_keepalive(self, now: float) -> None:
        if now - self._last_keepalive < KEEPALIVE_INTERVAL:
            return
        self._last_keepalive = now
        if self.fase is Fase.LOBBY:
            self._send("hello")
        elif self.fase is Fase.FIM:
            # Continuar a mandar o tempo garante que quem ainda joga o recebe.
            self._send("fin", f"{self.finish_times[self.token]:.2f}")
        else:
            # Repetir o "start" cobre quem o perdeu e avisa quem chega que o jogo já começou.
            self._send("start", *self.players)

    def start(self) -> None:
        if self.fase is not Fase.LOBBY or self.player_id is None:
            return
        players = self._lobby_tokens()[:MAX_PLAYERS]
        self._send("start", *players)
        self._begin(players)

    def send_position(self, ball) -> None:
        self._send(
            "pos", f"{ball.x:.1f}", f"{ball.y:.1f}", int(ball.dead), ball.state.name
        )

    def send_finish(self, tempo: float) -> None:
        # Enviado em cada frame depois de chegar, caso algum pacote se perca.
        self.finish_times.setdefault(self.token, tempo)
        self._send("fin", f"{self.finish_times[self.token]:.2f}")

    def restart(self) -> None:
        # Basta voltar ao lobby: o nosso "hello" faz os outros voltarem também.
        self._back_to_lobby()

    def close(self) -> None:
        self._send("bye")
        self.sock.close()

    def _begin(self, players: list[str]) -> None:
        self.players = players
        self.finish_times = {}
        self.player_id = players.index(self.token) + 1
        self.full = False
        self.fase = Fase.JOGO

    def _back_to_lobby(self) -> None:
        self.fase = Fase.LOBBY
        self.players = []
        self.finish_times = {}
        self.others = {}
        self.results = None

    def _check_end(self) -> None:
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

    def _pid(self, token: str) -> int | None:
        """Id de um jogador da partida atual (None se não estiver nela)."""
        if token not in self.players:
            return None
        return self.players.index(token) + 1

    def _forget(self, token: str) -> None:
        self.peers.pop(token, None)
        pid = self._pid(token)
        if pid is not None:
            self.others.pop(pid, None) 

    def _forget_silent_peers(self, now: float) -> None:
        for token in [t for t, (seen, _) in self.peers.items() if now - seen > TIMEOUT]:
            self._forget(token)

    def _receive(self) -> None:
        while True:
            try:
                data, _ = self.sock.recvfrom(4096)
            except ConnectionResetError:
                continue  # Windows: erro ICMP de um envio anterior
            except OSError:
                break  # socket fechado

            for msg in data.decode(errors="ignore").splitlines():
                kind, _, content = msg.partition(":")
                token, *fields = content.split(",")
                self._inbox.put((kind, token, fields))

    def _process_messages(self, now: float) -> None:
        while True:
            try:
                kind, token, fields = self._inbox.get_nowait()
            except queue.Empty:
                return
            if token == self.token:
                continue  # o loopback devolve as nossas próprias mensagens
            self.peers[token] = (now, kind)
            handler = self._handlers.get(kind)
            if handler is None:
                continue
            try:
                handler(token, fields)
            except ValueError:
                pass  # mensagem mal formada: ignora-se

    def _on_hello(self, token: str, fields: list[str]) -> None:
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

    def _on_pos(self, token: str, fields: list[str]) -> None:
        pid = self._pid(token)
        if self.fase is not Fase.JOGO or pid is None:
            return  # posição de outra partida
        x, y, dead, ball_state = fields
        self.others[pid] = (round(float(x)), round(float(y)), dead == "1", ball_state)

    def _on_fin(self, token: str, fields: list[str]) -> None:
        if self.fase is Fase.LOBBY or token not in self.players:
            return
        (tempo,) = fields
        self.finish_times.setdefault(token, float(tempo))
