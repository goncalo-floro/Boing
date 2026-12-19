"""Máquina de estados do jogador (bola).

Cada estado decide como a bola reage a eventos: atualização física,
tecla de dive e aterrar numa plataforma.
"""

from game.constantes import DIVE_HORIZONTAL_FACTOR, DIVE_SPEED, HIGH_JUMP_MULT


class EstadoBola:
    name = "base"
    horizontal_factor = 1.0

    def enter(self, ball) -> None:
        pass

    def exit(self, ball) -> None:
        pass

    def update(self, ball, dt: float) -> None:
        ball.apply_gravity(dt)

    def on_dive(self, ball) -> None:
        pass

    def on_land(self, ball, platform_mult: float) -> None:
        pass

    def on_pierce(self, ball) -> bool:
        """Bateu numa plataforma partível. True = atravessa-a sem saltar."""
        return False


def saltar(ball, platform_mult: float) -> None:
    """Salto normal ao aterrar: a bola volta a subir."""
    ball.change_state(Subir())
    ball.jump(platform_mult)


class Subir(EstadoBola):
    """A bola está a subir. Passa a Descer no topo do salto."""

    name = "rising"

    def update(self, ball, dt: float) -> None:
        ball.apply_gravity(dt)
        if ball.velocity_y >= 0:
            ball.change_state(Descer())

    def on_dive(self, ball) -> None:
        ball.change_state(Diving())

    def on_land(self, ball, platform_mult: float) -> None:
        saltar(ball, platform_mult)


class HighJump(Subir):
    """Salto alto depois de um dive. No resto comporta-se como o Subir."""

    name = "high_jump"

    def __init__(self, platform_mult: float = 1.0) -> None:
        self.platform_mult = platform_mult

    def enter(self, ball) -> None:
        ball.jump(self.platform_mult * HIGH_JUMP_MULT)


class Descer(EstadoBola):
    """A bola está a descer."""

    name = "falling"

    def on_dive(self, ball) -> None:
        ball.change_state(Diving())

    def on_land(self, ball, platform_mult: float) -> None:
        saltar(ball, platform_mult)


class Diving(EstadoBola):
    """Queda rápida a pique."""

    name = "diving"
    horizontal_factor = DIVE_HORIZONTAL_FACTOR

    def __init__(self) -> None:
        self.pierced = False

    def enter(self, ball) -> None:
        ball.velocity_y = DIVE_SPEED

    def on_pierce(self, ball) -> bool:
        # Só a 1ª plataforma partível de cada dive é atravessada.
        if self.pierced:
            return False
        self.pierced = True
        return True

    def update(self, ball, dt: float) -> None:
        ball.velocity_y = max(ball.velocity_y, DIVE_SPEED)
        ball.y += ball.velocity_y * dt

    def on_land(self, ball, platform_mult: float) -> None:
        # Todo o dive acaba num salto alto, seja qual for a plataforma.
        ball.change_state(HighJump(platform_mult))


class Morto(EstadoBola):
    name = "dead"
    horizontal_factor = 0.0


ESTADOS_POR_NOME: dict[str, type[EstadoBola]] = {
    estado.name: estado for estado in (Subir, HighJump, Descer, Diving, Morto)
}
