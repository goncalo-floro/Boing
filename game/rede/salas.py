import random
from dataclasses import dataclass

from game.rede.mensagem import Mensagem


# Sem I/O/0/1, para o código não se confundir ao ser lido em voz alta.
ROOM_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ROOM_CODE_LENGTH = 4
ROOM_TIMEOUT = 5.0  # segundos sem notícias de um jogador até sair da lista


def new_room_code() -> str:
    return "".join(random.choice(ROOM_CHARS) for _ in range(ROOM_CODE_LENGTH))


@dataclass(frozen=True)
class Sala:
    code: str
    players: int
    playing: bool


class ListaSalas:
    """Lista das salas que existem na rede, montada a partir das mensagens."""

    def __init__(self) -> None:
        # sala -> {token -> (instante da última mensagem, tipo dessa mensagem)}
        self._rooms: dict[str, dict[str, tuple[float, str]]] = {}

    def track(self, msg: Mensagem, now: float) -> None:
        tokens = self._rooms.setdefault(msg.room, {})
        if msg.kind == "bye":
            tokens.pop(msg.token, None)
        else:
            tokens[msg.token] = (now, msg.kind)

    def forget_silent(self, now: float) -> None:
        for code, tokens in list(self._rooms.items()):
            for token in [t for t, (seen, _) in tokens.items() if now - seen > ROOM_TIMEOUT]:
                del tokens[token]
            if not tokens:
                del self._rooms[code]

    def as_list(self) -> list[Sala]:
        return [
            Sala(
                code,
                len(tokens),
                # Quem está no lobby manda "hello"; qualquer outra coisa é jogo.
                any(kind != "hello" for _, kind in tokens.values()),
            )
            for code, tokens in sorted(self._rooms.items())
        ]
