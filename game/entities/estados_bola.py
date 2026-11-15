"""Máquina de estados do jogador (bola).

Cada estado decide como a bola reage a eventos: atualização física,
tecla de dive e aterrar numa plataforma.
"""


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


class Normal(EstadoBola):
    name = "normal"

    def on_land(self, ball, platform_mult: float) -> None:
        ball.jump(platform_mult)


class Morto(EstadoBola):
    name = "dead"
    horizontal_factor = 0.0
