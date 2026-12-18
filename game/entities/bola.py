import math

from game.constantes import BALL_RADIUS, GRAVITY, MAX_FALL_SPEED
from game.entities.estados_bola import EstadoBola, Morto, Subir


class Bola:
    def __init__(
        self,
        x: float,
        y: float,
        jump_height: float = 155.0,
        radius: int = BALL_RADIUS,
        color: tuple[int, int, int] = (255, 190, 76),
    ) -> None:
        self.x = x
        self.y = y
        self.jump_height = jump_height
        self.radius = radius
        self.color = color
        self.velocity_y = 0.0
        self.state: EstadoBola = Subir()
        self.state.enter(self)

    def change_state(self, new_state: EstadoBola) -> None:
        self.state.exit(self)
        self.state = new_state
        self.state.enter(self)

    @property
    def dead(self) -> bool:
        return isinstance(self.state, Morto)

    @dead.setter
    def dead(self, value: bool) -> None:
        if value and not self.dead:
            self.change_state(Morto())
        elif not value and self.dead:
            self.change_state(Subir())

    def jump(self, height_multiplier: float = 1.0) -> None:
        if not self.dead:
            self.velocity_y = -math.sqrt(
                2 * GRAVITY * self.jump_height * height_multiplier
            )

    def land(self, platform_mult: float = 1.0) -> None:
        """Chamado pelo Jogo quando a bola aterra numa plataforma."""
        self.state.on_land(self, platform_mult)

    def pierce(self) -> bool:
        """Chamado pelo Jogo ao bater numa plataforma partível."""
        return self.state.on_pierce(self)

    def dive(self) -> None:
        self.state.on_dive(self)

    def move(self, dx: float) -> None:
        self.x += dx * self.state.horizontal_factor

    def apply_gravity(self, dt: float) -> None:
        self.velocity_y = min(self.velocity_y + GRAVITY * dt, MAX_FALL_SPEED)
        self.y += self.velocity_y * dt

    def update(self, dt: float) -> None:
        self.state.update(self, dt)
