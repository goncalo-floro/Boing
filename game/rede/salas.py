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
    public: bool


class ListaSalas:
    """Lista das salas que existem na rede, montada a partir das mensagens.

    Conhece as salas privadas também (para se poder entrar por código), mas
    as_list() só devolve as públicas.
    """

    def __init__(self) -> None:
        # sala -> {token -> (instante da última mensagem, tipo, sala pública?)}
        self._rooms: dict[str, dict[str, tuple[float, str, bool]]] = {}

    def track(self, msg: Mensagem, now: float) -> None:
        tokens = self._rooms.setdefault(msg.room, {})
        if msg.kind == "bye":
            tokens.pop(msg.token, None)
            return
        _, _, public = tokens.get(msg.token, (now, msg.kind, False))
        if msg.kind == "hello":
            # Só o "hello" diz se a sala é pública; durante o jogo mantém-se.
            public = msg.fields[:1] == ("1",)
        tokens[msg.token] = (now, msg.kind, public)

    def forget_silent(self, now: float) -> None:
        for code, tokens in list(self._rooms.items()):
            for token in [t for t, (seen, _, _) in tokens.items() if now - seen > ROOM_TIMEOUT]:
                del tokens[token]
            if not tokens:
                del self._rooms[code]

    def find(self, code: str) -> Sala | None:
        """Procura uma sala pelo código, pública ou privada."""
        tokens = self._rooms.get(code)
        if not tokens:
            return None
        return Sala(
            code,
            len(tokens),
            # Quem está no lobby manda "hello"; qualquer outra coisa é jogo.
            any(kind != "hello" for _, kind, _ in tokens.values()),
            # Basta um jogador a anunciá-la como pública.
            any(public for _, _, public in tokens.values()),
        )

    def as_list(self) -> list[Sala]:
        rooms = (self.find(code) for code in sorted(self._rooms))
        return [sala for sala in rooms if sala is not None and sala.public]
