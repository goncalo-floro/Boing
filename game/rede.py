import socket
import threading
import time


PORT = 8080
HELLO_INTERVAL = 0.5
MIN_PLAYERS = 2
MAX_PLAYERS = 4


class Rede:
    """Cliente UDP: só envia a posição da própria bola e recebe a dos outros."""

    def __init__(self, host: str) -> None:
        self.server = (host, PORT)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("", 0))
        self.player_id: int | None = None
        self.full = False
        self.started = False
        self.lobby_players: list[int] = []
        # id -> (x, y, dead, nome do estado da bola)
        self.others: dict[int, tuple[int, int, bool, str]] = {}
        # Classificação final [(id, tempo), ...]; None enquanto o jogo decorre.
        self.results: list[tuple[int, float]] | None = None
        self._last_hello = 0.0
        threading.Thread(target=self._receive, daemon=True).start()

    def _send(self, msg: str) -> None:
        try:
            self.sock.sendto(f"{msg}\n".encode(), self.server)
        except OSError:
            pass

    def update_lobby(self) -> None:
        # O "hello" serve para entrar e também para manter a ligação no lobby.
        now = time.perf_counter()
        if now - self._last_hello >= HELLO_INTERVAL:
            self._last_hello = now
            self._send("hello")

    @property
    def can_start(self) -> bool:
        return (
            self.player_id is not None
            and MIN_PLAYERS <= len(self.lobby_players) <= MAX_PLAYERS
        )

    def start(self) -> None:
        if self.can_start:
            self._send("start")

    def send_position(self, ball) -> None:
        self._send(
            f"pos:{ball.x:.1f},{ball.y:.1f},{int(ball.dead)},{ball.state.name}"
        )

    def send_finish(self, tempo: float) -> None:
        # Enviado em cada frame depois de chegar, caso algum pacote se perca.
        self._send(f"fin:{tempo:.2f}")

    def restart(self) -> None:
        self._send("restart")

    def close(self) -> None:
        if self.player_id is not None:
            self._send("bye")
        self.sock.close()

    def _receive(self) -> None:
        while True:
            try:
                data, _ = self.sock.recvfrom(4096)
            except ConnectionResetError:
                continue  # Windows: servidor ainda não está a correr
            except OSError:
                break  # socket fechado

            for msg in data.decode(errors="ignore").splitlines():
                kind, _, content = msg.partition(":")
                try:
                    if kind == "id":
                        self.player_id = int(content)
                        self.full = False
                    elif kind == "full":
                        self.full = True
                    elif kind == "lobby":
                        self.lobby_players = [int(i) for i in content.split(",") if i]
                        self.started = False
                        self.results = None
                        self.others = {}
                    elif kind == "state":
                        self.started = True
                        others = {}
                        for entry in content.split(";"):
                            if not entry:
                                continue
                            fields = entry.split(",")
                            pid, x, y, dead = (int(v) for v in fields[:4])
                            ball_state = fields[4] if len(fields) > 4 else ""
                            if pid != self.player_id:
                                others[pid] = (x, y, bool(dead), ball_state)
                        self.others = others
                    elif kind == "end":
                        results = []
                        for entry in content.split(";"):
                            if entry:
                                pid, tempo = entry.split(",")
                                results.append((int(pid), float(tempo)))
                        self.results = results
                except ValueError:
                    pass
