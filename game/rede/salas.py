import hashlib
import random
from dataclasses import dataclass

from game.rede.mensagem import Mensagem


# O id distingue salas com o mesmo nome e aparece no ecrã como "#K7QF";
# sem I/O/0/1 para não se confundir ao ser lido.
ROOM_ID_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ROOM_ID_LENGTH = 4
ROOM_NAME_LENGTH = 16
ROOM_CODE_LENGTH = 8
ROOM_TIMEOUT = 5.0  # segundos sem notícias de um jogador até sair da lista


def new_room_id() -> str:
    """Identificador da sala: vai em todas as mensagens."""
    return "".join(random.choice(ROOM_ID_CHARS) for _ in range(ROOM_ID_LENGTH))


def room_name_accepts(char: str) -> bool:
    # "," e ":" separam os campos das mensagens, por isso não podem ir no nome.
    return char.isprintable() and char not in ",:"


def room_code_accepts(char: str) -> bool:
    return char.isascii() and char.isalnum()


def clean_room_name(name: str) -> str:
    name = "".join(char for char in name if room_name_accepts(char))
    return name.strip()[:ROOM_NAME_LENGTH]


def lock_for(room_id: str, code: str) -> str:
    """O que se anuncia de uma sala privada: um hash do código, nunca o código.

    Quem quer entrar calcula o mesmo hash com o código que escreveu e compara.
    Sem servidor isto não é segurança a sério, mas o código não anda à vista.
    Sala pública: sem código, sem cadeado ("").
    """
    if not code:
        return ""
    # Maiúsculas e minúsculas contam como iguais.
    return hashlib.sha256(f"{room_id}:{code.upper()}".encode()).hexdigest()[:16]


@dataclass(frozen=True)
class Sala:
    room_id: str
    name: str
    players: int
    playing: bool
    lock: str  # "" se for pública
    map_name: str
    map_signature: str  # hash do conteúdo do mapa (ver DadosMapa.assinatura)

    @property
    def private(self) -> bool:
        return bool(self.lock)

    @property
    def title(self) -> str:
        return self.name or "Room"

    def accepts_code(self, code: str) -> bool:
        return lock_for(self.room_id, code) == self.lock


@dataclass
class _Presenca:
    """O que sabemos de um jogador numa sala."""

    seen: float
    kind: str  # tipo da última mensagem
    lock: str = ""
    name: str = ""
    map_name: str = ""
    map_signature: str = ""


class ListaSalas:
    """Lista das salas que existem na rede, montada a partir das mensagens."""

    def __init__(self) -> None:
        # sala -> {token -> presença desse jogador}
        self._rooms: dict[str, dict[str, _Presenca]] = {}

    def track(self, msg: Mensagem, now: float) -> None:
        tokens = self._rooms.setdefault(msg.room, {})
        if msg.kind == "bye":
            tokens.pop(msg.token, None)
            return
        presenca = tokens.setdefault(msg.token, _Presenca(now, msg.kind))
        presenca.seen = now
        presenca.kind = msg.kind
        if msg.kind == "hello":
            # Só o "hello" traz o cadeado, o nome e o mapa; durante o jogo
            # fica o que se ouviu por último.
            lock, name, map_name, map_signature = (*msg.fields, "", "", "", "")[:4]
            presenca.lock = lock
            presenca.name = clean_room_name(name)
            presenca.map_name = map_name
            presenca.map_signature = map_signature

    def forget_silent(self, now: float) -> None:
        for room_id, tokens in list(self._rooms.items()):
            for token in [t for t, p in tokens.items() if now - p.seen > ROOM_TIMEOUT]:
                del tokens[token]
            if not tokens:
                del self._rooms[room_id]

    def find(self, room_id: str) -> Sala | None:
        tokens = self._rooms.get(room_id)
        if not tokens:
            return None
        presencas = tokens.values()
        return Sala(
            room_id,
            next((p.name for p in presencas if p.name), ""),
            len(tokens),
            # Quem está no lobby manda "hello"; qualquer outra coisa é jogo.
            any(p.kind != "hello" for p in presencas),
            next((p.lock for p in presencas if p.lock), ""),
            *next(
                ((p.map_name, p.map_signature) for p in presencas if p.map_name),
                ("", ""),
            ),
        )

    def as_list(self) -> list[Sala]:
        rooms = (self.find(room_id) for room_id in sorted(self._rooms))
        return [sala for sala in rooms if sala is not None]
