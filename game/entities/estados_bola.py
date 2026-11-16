"""Máquina de estados do jogador (bola).

Cada estado decide como a bola reage a eventos: atualização física,
tecla de dive e aterrar numa plataforma.
"""
DIVE_SPEED = 1300.0
DIVE_HORIZONTAL_FACTOR = 0.5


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


class Normal(EstadoBola):
    name = "normal"

    def on_dive(self, ball) -> None:
        ball.change_state(Diving(1))

    def on_land(self, ball, platform_mult: float) -> None:
        ball.jump(platform_mult)


class Diving(EstadoBola):
    """Queda rápida a pique. `level` indica o passo do combo (1 ou 2)."""

    name = "diving"
    horizontal_factor = DIVE_HORIZONTAL_FACTOR

    def __init__(self, level: int = 1) -> None:
        self.level = level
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
        ball.change_state(Normal())
        ball.jump(platform_mult)


class Morto(EstadoBola):
    name = "dead"
    horizontal_factor = 0.0
