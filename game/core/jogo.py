from game.core.mapa import ler_mapa
from game.entities.bola import BALL_RADIUS, Bola
from game.entities.laser import Laser
from game.entities.plataforma import PLAYER_COLORS
from game.entities.plataforma_vitoria import PlataformaVitoria


WORLD_WIDTH = 800
WORLD_HEIGHT = 600
PLAYER_SPEED = 380.0
MAP_CELL_WIDTH = 80
MAP_CELL_HEIGHT = 65
MAP_OFFSET_Y = 60
MAP_PLATFORM_INSET = 6
PLAYER_COUNT = 1

# 1-15 são máscaras dos jogadores; 16 é plataforma comum, 17 é vitória e 18 é laser.
MAPA = (
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 17),
    (0, 0, 0, 0, 0, 0, 0, 3, 3, 0),
    (0, 0, 18, 0, 0, 3, 3, 0, 0, 0),
    (0, 0, 0, 0, 3, 0, 0, 0, 0, 0),
    (0, 0, 0, 3, 0, 0, 0, 0, 0, 0),
    (0, 0, 3, 0, 0, 0, 0, 0, 0, 0),
    (0, 3, 0, 0, 0, 0, 0, 0, 0, 0),
    (16, 0, 0, 0, 0, 0, 0, 0, 0, 0),
)


class Jogo:
    def __init__(self) -> None:
        self.platforms = ler_mapa(
            MAPA,
            MAP_CELL_WIDTH,
            MAP_CELL_HEIGHT,
            deslocamento_y=MAP_OFFSET_Y,
            margem_plataforma=MAP_PLATFORM_INSET,
        )
        plataformas_iniciais = [
            platform
            for platform in self.platforms
            if platform.shared
            and not isinstance(platform, (Laser, PlataformaVitoria))
        ]
        if not plataformas_iniciais:
            raise ValueError("O mapa não tem uma plataforma comum para iniciar.")

        plataforma_inicial = max(plataformas_iniciais, key=lambda platform: platform.y)
        self.ball = Bola(
            plataforma_inicial.x + plataforma_inicial.width / 2,
            plataforma_inicial.y - BALL_RADIUS,
            color=PLAYER_COLORS[0],
        )
        self.balls = [self.ball]
        self.camera_y = 0.0
        self.won = False
        self.ball.jump()

    def update(self, dt: float) -> None:
        if self.ball.dead or self.won:
            return

        self.ball.x = max(
            self.ball.radius,
            min(WORLD_WIDTH - self.ball.radius, self.ball.x),
        )

        old_bottom = self.ball.y + self.ball.radius
        self.ball.update(dt)
        new_bottom = self.ball.y + self.ball.radius

        active_platforms = tuple(
            platform for platform in self.platforms if not platform.destroyed
        )
        if self.ball.velocity_y > 0:
            for platform in active_platforms:
                if isinstance(platform, Laser):
                    continue
                if (
                    platform.player_mask & 1
                    and old_bottom <= platform.y
                    and new_bottom >= platform.y
                    and self.ball.x + self.ball.radius > platform.x
                    and self.ball.x - self.ball.radius < platform.x + platform.width
                ):
                    self.ball.y = platform.y - self.ball.radius
                    if isinstance(platform, PlataformaVitoria):
                        self.won = True
                        return
                    if not platform.shared:
                        platform.player_mask &= ~1
                        platform.destroyed = platform.player_mask == 0
                    self.ball.jump()
                    break

        if any(
            isinstance(platform, Laser)
            and self.ball.x + self.ball.radius >= platform.x
            and self.ball.x - self.ball.radius <= platform.x + platform.width
            and self.ball.y + self.ball.radius >= platform.y
            and self.ball.y - self.ball.radius <= platform.y + platform.height
            for platform in active_platforms
        ):
            self.ball.dead = True

        self.camera_y = min(
            self.camera_y,
            self.ball.y - WORLD_HEIGHT * 0.4,
        )

        if self.ball.y - self.camera_y > WORLD_HEIGHT + self.ball.radius:
            self.ball.dead = True
