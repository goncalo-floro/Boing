from dataclasses import dataclass


@dataclass(frozen=True)
class Mensagem:
    """Uma mensagem da rede, no formato de texto "tipo:sala,token,campos...".

    É o único sítio que conhece este formato: o resto do código só lida com
    objetos Mensagem.
    """

    kind: str
    room: str
    token: str
    fields: tuple[str, ...] = ()

    def encode(self) -> bytes:
        body = ",".join([self.room, self.token, *self.fields])
        return f"{self.kind}:{body}\n".encode()

    @staticmethod
    def decode(line: str) -> "Mensagem":
        kind, _, rest = line.partition(":")
        room, _, rest = rest.partition(",")
        token, *fields = rest.split(",")
        return Mensagem(kind, room, token, tuple(fields))
