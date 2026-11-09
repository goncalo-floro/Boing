from game.core.mapa import ler_mapa
from game.entities.bola import BALL_RADIUS, Bola
from game.entities.laser import Laser
from game.entities.plataforma import PLAYER_COLORS


WORLD_WIDTH = 800
WORLD_HEIGHT = 600
PLAYER_SPEED = 380.0
MAP_CELL_WIDTH = 80
MAP_CELL_HEIGHT = 65
MAP_OFFSET_Y = 60
MAP_PLATFORM_INSET = 6
PLAYER_COUNT = 1

# 1-15 são máscaras dos jogadores; 16 é plataforma comum e 17 é laser.
MAPA = (
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 3),
    (0, 0, 0, 0, 0, 0, 0, 3, 3, 0),
    (0, 0, 17, 0, 0, 3, 3, 0, 0, 0),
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
        altura_inicial = max(platform.y for platform in self.platforms)
        plataformas_iniciais = sorted(
            (
                platform
                for platform in self.platforms
                if platform.y == altura_inicial and not isinstance(platform, Laser)
            ),
            key=lambda platform: platform.x,
        )
        self.balls: list[Bola] = []
        for player in range(PLAYER_COUNT):
            player_bit = 1 << player
            plataformas_do_jogador = [
                platform
                for platform in plataformas_iniciais
                if platform.player_mask & player_bit
            ]
            if not plataformas_do_jogador:
                raise ValueError(
                    f"O mapa não tem plataforma inicial para o jogador {player + 1}."
                )

            plataforma_inicial = plataformas_do_jogador[
                min(player, len(plataformas_do_jogador) - 1)
            ]
            ball = Bola(
                plataforma_inicial.x + plataforma_inicial.width / 2,
                plataforma_inicial.y - BALL_RADIUS,
                color=PLAYER_COLORS[player],
            )
            ball.jump()
            self.balls.append(ball)

        self.ball = self.balls[0]
        self.finished = False
        self.won = False

    def update(self, dt: float) -> None:
        if self.finished:
            return

        plataformas_ativas = tuple(
            platform for platform in self.platforms if not platform.destroyed
        )
        for player, ball in enumerate(self.balls):
            if ball.dead or ball.won:
                continue

            ball.x = max(ball.radius, ball.x)

            old_bottom = ball.y + ball.radius
            ball.update(dt)
            new_bottom = ball.y + ball.radius

            if ball.velocity_y > 0:
                player_bit = 1 << player
                for platform in plataformas_ativas:
                    if isinstance(platform, Laser):
                        continue
                    if (
                        platform.player_mask & player_bit
                        and old_bottom <= platform.y
                        and new_bottom >= platform.y
                        and ball.x + ball.radius > platform.x
                        and ball.x - ball.radius < platform.x + platform.width
                    ):
                        if not platform.shared:
                            platform.player_mask &= ~player_bit
                            platform.destroyed = platform.player_mask == 0
                        ball.y = platform.y - ball.radius
                        ball.jump()
                        break

            if any(
                isinstance(platform, Laser)
                and ball.x + ball.radius >= platform.x
                and ball.x - ball.radius <= platform.x + platform.width
                and ball.y + ball.radius >= platform.y
                and ball.y - ball.radius <= platform.y + platform.height
                for platform in plataformas_ativas
            ):
                ball.dead = True

            if ball.x >= WORLD_WIDTH - ball.radius:
                if not ball.dead:
                    ball.won = True
            elif ball.y - ball.radius > WORLD_HEIGHT:
                ball.dead = True

        self.finished = all(ball.dead or ball.won for ball in self.balls)
        self.won = self.finished and any(ball.won for ball in self.balls)
