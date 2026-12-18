from game.rede.fantasma import Fantasma
from game.rede.salas import Sala


class RedeLocal:
    """Null Object da Rede: o que o motor usa quando se joga em local.

    Tem a mesma interface pública que a Rede, mas não há ninguém do outro
    lado: não envia nada, não há outros jogadores nem salas. Assim o resto
    do jogo não precisa de perguntar se a rede existe (rede is None).
    """

    online = False
    room: str | None = None
    room_code = ""
    room_name = ""
    room_map_name = ""
    room_is_private = False
    started = False
    can_start = False
    is_host = False
    host_id: int | None = None
    player_id: int | None = None
    seed: int | None = None  # sem semente: as móveis usam o random do módulo
    full = False
    results: list[tuple[int, float]] | None = None

    @property
    def lobby_players(self) -> list[int]:
        return []

    @property
    def others(self) -> dict[int, Fantasma]:
        return {}

    def update(self) -> None:
        pass

    def request_room_list(self) -> list[Sala]:
        return []

    def find_room(self, room_id: str) -> Sala | None:
        return None

    def join_room(
        self,
        room_id: str,
        name: str,
        code: str,
        map_name: str,
        map_signature: str,
        as_host: bool = False,
    ) -> None:
        pass

    def leave_room(self) -> None:
        pass

    def close(self) -> None:
        pass

    def start(self) -> None:
        pass

    def sync_ball(self, ball, running: bool, dt: float) -> None:
        pass

    def send_finish(self, tempo: float) -> None:
        pass

    def restart(self) -> None:
        pass
