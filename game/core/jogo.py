from pathlib import Path

from game.constantes import (
    BALL_RADIUS,
    CAMERA_BOTTOM_THRESHOLD,
    CAMERA_LEFT_THRESHOLD,
    CAMERA_RIGHT_THRESHOLD,
    CAMERA_TOP_THRESHOLD,
    COUNTDOWN_SECONDS,
    DEFAULT_MAP_PATH,
    MAP_CELL_HEIGHT,
    MAP_CELL_WIDTH,
    MAP_OFFSET_Y,
    MAP_PLATFORM_INSET,
    PLAYER_COLORS,
    WORLD_HEIGHT,
    WORLD_WIDTH,
)
from game.core.estados_partida import Countdown, EstadoPartida, Ganhou, Running
from game.core.colisao import alcance_vertical, circulo_intersecta_retangulo
from game.core.mapa import carregar_dados_mapa, ler_mapa
from game.entities.bola import Bola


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
            platform for platform in self.platforms if platform.inicial
        ]
        if len(plataformas_definidas) > 1:
            raise ValueError("O mapa só pode ter uma plataforma inicial (-1).")

        plataformas_iniciais = plataformas_definidas or [
            platform for platform in self.platforms if platform.pode_comecar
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

    def ganhar(self) -> None:
        """Chamado pela plataforma de vitória quando a bola aterra nela."""
        self.change_state(Ganhou())

    def update(self, dt: float) -> None:
        self.estado.update(self, dt)

    def simular(self, dt: float) -> None:
        """Um passo de física e colisões (só corre no estado Running)."""
        for platform in self.platforms:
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
        hit_underside = False
        if self.ball.velocity_y < 0:
            for platform in active_platforms:
                if not platform.colide_por_baixo:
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
                    platform.ao_bater_por_baixo(
                        self.ball, self, platform.y + platform.height + reach
                    )
                    hit_underside = True
                    break

        if self.ball.velocity_y > 0 and not hit_underside:
            for platform in active_platforms:
                if not platform.colide_por_cima:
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
                    if not platform.ao_aterrar(self.ball, self, platform.y - reach):
                        continue  # atravessou-a (dive): pode cair na seguinte
                    if self.won:
                        return  # aterrou na vitória: o jogo acabou
                    break

        for platform in active_platforms:
            if circulo_intersecta_retangulo(
                self.ball.x,
                self.ball.y,
                radius,
                platform.x,
                platform.y,
                platform.width,
                platform.height,
            ):
                platform.ao_tocar(self.ball, self)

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
