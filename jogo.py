import random

from bola import Bola
from plataforma import PLATFORM_WIDTH, Plataforma


WORLD_WIDTH = 800
WORLD_HEIGHT = 600
PLAYER_SPEED = 380.0
PLATFORM_GAP = 105


class Jogo:
    def __init__(self) -> None:
        self.ball = Bola(WORLD_WIDTH / 2, WORLD_HEIGHT - 145)
        self.camera_y = 0.0
        self.score = 0
        self.platforms: list[Plataforma] = []
        self._create_platforms()
        self.ball.jump()

    def _create_platforms(self) -> None:
        starting_y = WORLD_HEIGHT - 100
        starting_x = WORLD_WIDTH / 2 - PLATFORM_WIDTH / 2
        self.platforms.append(Plataforma(starting_x, starting_y, 180))

        previous_x = starting_x
        platform_y = starting_y
        for _ in range(7):
            platform_y -= PLATFORM_GAP
            shift = random.randint(-190, 190)
            next_x = max(0, min(WORLD_WIDTH - PLATFORM_WIDTH, previous_x + shift))
            self.platforms.append(Plataforma(next_x, platform_y))
            previous_x = next_x

    def _add_platforms_above_camera(self) -> None:
        highest = min(self.platforms, key=lambda platform: platform.y)
        while highest.y > self.camera_y - PLATFORM_GAP:
            next_y = highest.y - PLATFORM_GAP
            next_x = max(
                0,
                min(
                    WORLD_WIDTH - PLATFORM_WIDTH,
                    highest.x + random.randint(-190, 190),
                ),
            )
            highest = Plataforma(next_x, next_y)
            self.platforms.append(highest)

    def update(self, dt: float, move_direction: int) -> None:
        if self.ball.dead:
            return

        self.ball.x += move_direction * PLAYER_SPEED * dt
        self.ball.x = max(
            self.ball.radius,
            min(WORLD_WIDTH - self.ball.radius, self.ball.x),
        )

        old_bottom = self.ball.y + self.ball.radius
        self.ball.update(dt)
        new_bottom = self.ball.y + self.ball.radius

        if self.ball.velocity_y > 0:
            for platform in self.platforms:
                if (
                    not platform.destroyed
                    and old_bottom <= platform.y
                    and new_bottom >= platform.y
                    and self.ball.x + self.ball.radius > platform.x
                    and self.ball.x - self.ball.radius
                    < platform.x + platform.width
                ):
                    platform.destroyed = True
                    self.ball.y = platform.y - self.ball.radius
                    self.ball.jump()
                    break

        self.camera_y = min(
            self.camera_y,
            self.ball.y - WORLD_HEIGHT * 0.4,
        )
        self.score = max(self.score, round(-self.camera_y))
        self.platforms = [
            platform
            for platform in self.platforms
            if platform.y < self.camera_y + WORLD_HEIGHT + PLATFORM_GAP
        ]
        self._add_platforms_above_camera()

        if self.ball.y - self.camera_y > WORLD_HEIGHT + self.ball.radius:
            self.ball.dead = True
