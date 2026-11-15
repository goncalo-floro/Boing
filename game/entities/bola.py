import math


GRAVITY = 1500.0
BALL_RADIUS = 18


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
        self.dead = False
        self.velocity_y = 0.0

    def jump(self, height_multiplier: float = 1.0) -> None:
        if not self.dead:
            self.velocity_y = -math.sqrt(
                2 * GRAVITY * self.jump_height * height_multiplier
            )

    def move(self, dx: float) -> None:
        if not self.dead:
            self.x += dx

    def update(self, dt: float) -> None:
        self.velocity_y += GRAVITY * dt
        self.y += self.velocity_y * dt
