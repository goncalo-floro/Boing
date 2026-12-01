import math

from game.constantes import COUNTDOWN_SECONDS, GO_MESSAGE_SECONDS
from game.entities.estados_bola import saltar


class EstadoPartida:
    name = "base"

    def enter(self, jogo) -> None:
        pass

    def exit(self, jogo) -> None:
        pass

    def update(self, jogo, dt: float) -> None:
        pass

    def hud_text(self) -> str | None:
        return None


class Countdown(EstadoPartida):
    """3, 2, 1: a bola fica parada na plataforma inicial."""

    name = "countdown"

    def __init__(self, seconds: float = COUNTDOWN_SECONDS) -> None:
        self.remaining = seconds

    def update(self, jogo, dt: float) -> None:
        self.remaining -= dt
        if self.remaining <= 0:
            jogo.change_state(Running())

    def hud_text(self) -> str | None:
        # O -1e-6 evita mostrar "4" por erros de vírgula flutuante ao somar dt.
        return str(max(1, math.ceil(self.remaining - 1e-6)))


class Running(EstadoPartida):
    name = "running"

    def __init__(self) -> None:
        self.elapsed = 0.0

    def enter(self, jogo) -> None:
        # O primeiro salto só acontece no GO.
        saltar(jogo.ball, 1.0)

    def update(self, jogo, dt: float) -> None:
        self.elapsed += dt
        jogo.simular(dt)
        if jogo.estado is self and jogo.ball.dead:
            jogo.change_state(Perdeu())

    def hud_text(self) -> str | None:
        return "GO!" if self.elapsed < GO_MESSAGE_SECONDS else None


class Ganhou(EstadoPartida):
    name = "won"


class Perdeu(EstadoPartida):
    name = "lost"
