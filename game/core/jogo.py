from pathlib import Path

from game.core.estados_partida import (
    COUNTDOWN_SECONDS,
    Countdown,
    EstadoPartida,
    Ganhou,
    Running,
)
from game.core.colisao import alcance_vertical, circulo_intersecta_retangulo
from game.core.mapa import DEFAULT_MAP_PATH, carregar_dados_mapa, ler_mapa
from game.entities.bola import BALL_RADIUS, Bola
from game.entities.laser import Laser
from game.entities.plataforma_movivel import PlataformaMovivel
from game.entities.plataforma import PLAYER_COLORS
from game.entities.plataforma_inicial import PlataformaInicial
from game.entities.plataforma_inversa import PlataformaInversa
from game.entities.plataforma_saltitante import PlataformaSaltitante
from game.entities.plataforma_vitoria import PlataformaVitoria


WORLD_WIDTH = 800
WORLD_HEIGHT = 600
PLAYER_SPEED = 380.0
MAP_CELL_WIDTH = 80
MAP_CELL_HEIGHT = 65
MAP_OFFSET_Y = 60
MAP_PLATFORM_INSET = 6
CAMERA_TOP_THRESHOLD = WORLD_HEIGHT * 0.3
CAMERA_BOTTOM_THRESHOLD = WORLD_HEIGHT * 0.7
CAMERA_LEFT_THRESHOLD = WORLD_WIDTH * 0.3
CAMERA_RIGHT_THRESHOLD = WORLD_WIDTH * 0.7
PLAYER_COUNT = 1

class Jogo:
    def __init__(
        self,
        map_path: str | Path = DEFAULT_MAP_PATH,
        countdown: float = COUNTDOWN_SECONDS,
    ) -> None:
        dados_mapa = carregar_dados_mapa(map_path)
        self.map_mode = dados_mapa.modo
        self.world_width = len(dados_mapa.celulas[0]) * MAP_CELL_WIDTH
        self.max_camera_x = max(0, self.world_width - WORLD_WIDTH)
        self.max_camera_y = max(
            0,
            MAP_OFFSET_Y + len(dados_mapa.celulas) * MAP_CELL_HEIGHT - WORLD_HEIGHT,
        )
        self.platforms = ler_mapa(
            dados_mapa.celulas,
            MAP_CELL_WIDTH,
            MAP_CELL_HEIGHT,
            deslocamento_y=MAP_OFFSET_Y,
            margem_plataforma=MAP_PLATFORM_INSET,
        )
        plataformas_definidas = [
            platform
            for platform in self.platforms
            if isinstance(platform, PlataformaInicial)
        ]
        if len(plataformas_definidas) > 1:
            raise ValueError("O mapa só pode ter uma plataforma inicial (-1).")

        plataformas_iniciais = plataformas_definidas or [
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
        # A câmara já começa a enquadrar a bola (mapas maiores que o ecrã).
        self.camera_x = float(
            min(max(0, self.ball.x - CAMERA_LEFT_THRESHOLD), self.max_camera_x)
        )
        self.camera_y = float(
            min(max(0, self.ball.y - CAMERA_BOTTOM_THRESHOLD), self.max_camera_y)
        )
        self.estado: EstadoPartida | None = None
        self.change_state(Countdown(countdown) if countdown > 0 else Running())

    def change_state(self, novo: EstadoPartida) -> None:
        if self.estado is not None:
            self.estado.exit(self)
        self.estado = novo
        novo.enter(self)

    @property
    def won(self) -> bool:
        return isinstance(self.estado, Ganhou)

    @property
    def running(self) -> bool:
        return isinstance(self.estado, Running)

    def update(self, dt: float) -> None:
        self.estado.update(self, dt)

    def simular(self, dt: float) -> None:
        """Um passo de física e colisões (só corre no estado Running)."""
        for platform in self.platforms:
            if isinstance(platform, PlataformaMovivel):
                platform.update(dt)

        self.ball.x = max(
            self.ball.radius,
            min(self.world_width - self.ball.radius, self.ball.x),
        )

        old_y = self.ball.y
        self.ball.update(dt)
        new_y = self.ball.y
        ball_x = self.ball.x
        radius = self.ball.radius

        active_platforms = tuple(
            platform for platform in self.platforms if not platform.destroyed
        )
        hit_inverted_underside = False
        if self.ball.velocity_y < 0:
            for platform in active_platforms:
                if not isinstance(platform, PlataformaInversa):
                    continue
                if not platform.player_mask & 1:
                    continue
                # Alcance do círculo acima do centro sobre a aresta de baixo.
                reach = alcance_vertical(
                    ball_x,
                    radius,
                    min(platform.x, platform.previous_x),
                    max(platform.x, platform.previous_x) + platform.width,
                )
                if reach is None:
                    continue
                if (
                    old_y - reach >= platform.previous_y + platform.height
                    and new_y - reach <= platform.y + platform.height
                ):
                    self.ball.y = platform.y + platform.height + reach
                    self.ball.velocity_y = abs(self.ball.velocity_y)
                    hit_inverted_underside = True
                    break

        if self.ball.velocity_y > 0 and not hit_inverted_underside:
            for platform in active_platforms:
                if isinstance(platform, (Laser, PlataformaInversa)):
                    continue
                if not platform.player_mask & 1:
                    continue
                # Alcance do círculo abaixo do centro sobre a aresta de cima
                # (menor que o raio quando a bola apanha só o canto).
                reach = alcance_vertical(
                    ball_x,
                    radius,
                    min(platform.x, platform.previous_x),
                    max(platform.x, platform.previous_x) + platform.width,
                )
                if reach is None:
                    continue
                if old_y + reach <= platform.previous_y and new_y + reach >= platform.y:
                    if not platform.shared:
                        platform.player_mask &= ~1
                        platform.destroyed = platform.player_mask == 0
                        if self.ball.pierce():
                            continue
                    self.ball.y = platform.y - reach
                    if isinstance(platform, PlataformaVitoria):
                        self.change_state(Ganhou())
                        return
                    jump_multiplier = (
                        1.5 if isinstance(platform, PlataformaSaltitante) else 1.0
                    )
                    self.ball.land(jump_multiplier)
                    break

        if any(
            isinstance(platform, Laser)
            and circulo_intersecta_retangulo(
                self.ball.x,
                self.ball.y,
                radius,
                platform.x,
                platform.y,
                platform.width,
                platform.height,
            )
            for platform in active_platforms
        ):
            self.ball.dead = True

        ball_screen_y = self.ball.y - self.camera_y
        if ball_screen_y < CAMERA_TOP_THRESHOLD:
            self.camera_y = self.ball.y - CAMERA_TOP_THRESHOLD
        elif ball_screen_y > CAMERA_BOTTOM_THRESHOLD:
            self.camera_y = min(
                self.ball.y - CAMERA_BOTTOM_THRESHOLD,
                self.max_camera_y,
            )

        ball_screen_x = self.ball.x - self.camera_x
        if ball_screen_x < CAMERA_LEFT_THRESHOLD:
            self.camera_x = max(0, self.ball.x - CAMERA_LEFT_THRESHOLD)
        elif ball_screen_x > CAMERA_RIGHT_THRESHOLD:
            self.camera_x = min(
                self.ball.x - CAMERA_RIGHT_THRESHOLD,
                self.max_camera_x,
            )

        if self.ball.y - self.camera_y > WORLD_HEIGHT + self.ball.radius:
            self.ball.dead = True
