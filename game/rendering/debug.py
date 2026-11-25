"""Dev tools (Ctrl+Shift+G): caixas de colisão e informação de debug por cima do jogo."""

import pygame

from game.entities.laser import Laser
from game.entities.plataforma_inversa import PlataformaInversa
from game.entities.plataforma_movivel import PlataformaMovivel


HITBOX_COLOR = (0, 255, 120)
EDGE_COLOR = (255, 255, 0)
LASER_COLOR = (255, 60, 60)
IGNORED_COLOR = (110, 110, 130)
SWEEP_COLOR = (80, 200, 255)
PATH_COLOR = (80, 200, 255)
BALL_COLOR = (255, 0, 255)
VELOCITY_COLOR = (255, 160, 0)
PANEL_TEXT = (230, 235, 245)


def desenhar_debug(
    screen: pygame.Surface,
    font: pygame.font.Font,
    jogo,
    fps: float,
    frame_ms: float,
    extra_linhas: list[str] | None = None,
) -> None:
    cam_x, cam_y = jogo.camera_x, jogo.camera_y

    def to_screen(x: float, y: float) -> tuple[int, int]:
        return round(x - cam_x), round(y - cam_y)

    destroyed = 0
    for platform in jogo.platforms:
        if platform.destroyed:
            destroyed += 1
            continue
        left, top = to_screen(platform.x, platform.y)
        rect = pygame.Rect(left, top, platform.width, platform.height)

        if isinstance(platform, PlataformaMovivel):
            # Caminho da plataforma e área varrida neste frame (usada na colisão).
            pontos = [
                to_screen(x + platform.width / 2, y + platform.height / 2)
                for x, y in platform.caminho
            ]
            pygame.draw.lines(screen, PATH_COLOR, False, pontos, 1)
            for ponto in pontos:
                pygame.draw.circle(screen, PATH_COLOR, ponto, 3)
            sweep_left = min(platform.x, platform.previous_x)
            sweep_right = max(platform.x, platform.previous_x) + platform.width
            sx, sy = to_screen(sweep_left, min(platform.y, platform.previous_y))
            sweep = pygame.Rect(
                sx,
                sy,
                round(sweep_right - sweep_left),
                round(abs(platform.y - platform.previous_y)) + platform.height,
            )
            pygame.draw.rect(screen, SWEEP_COLOR, sweep, 1)

        if isinstance(platform, Laser):
            # O laser mata ao tocar em qualquer parte.
            pygame.draw.rect(screen, LASER_COLOR, rect, 2)
        elif not platform.player_mask & 1:
            # Plataforma de outro jogador: a bola local ignora-a.
            pygame.draw.rect(screen, IGNORED_COLOR, rect, 1)
        else:
            pygame.draw.rect(screen, HITBOX_COLOR, rect, 1)
            # Só uma aresta colide: a de baixo na inversa, a de cima nas outras.
            y = rect.bottom - 1 if isinstance(platform, PlataformaInversa) else rect.top
            pygame.draw.line(screen, EDGE_COLOR, (rect.left, y), (rect.right - 1, y), 3)

    ball = jogo.ball
    centro = to_screen(ball.x, ball.y)
    pygame.draw.circle(screen, BALL_COLOR, centro, ball.radius, 1)
    pygame.draw.circle(screen, BALL_COLOR, centro, 2)
    # Vetor de velocidade vertical (escalado para caber no ecrã).
    fim = (centro[0], centro[1] + round(ball.velocity_y * 0.05))
    pygame.draw.line(screen, VELOCITY_COLOR, centro, fim, 2)

    linhas = [
        f"FPS: {fps:5.1f}  ({frame_ms:4.1f} ms)",
        f"Ball: x={ball.x:7.1f}  y={ball.y:7.1f}",
        f"vel_y: {ball.velocity_y:8.1f}",
        f"Ball state: {ball.state.name}",
        f"Match state: {jogo.estado.name}",
        f"Camera: x={cam_x:6.1f}  y={cam_y:6.1f}",
        f"Platforms: {len(jogo.platforms) - destroyed} active, {destroyed} broken",
        *(extra_linhas or []),
        "Ctrl+Shift+G: hide dev tools",
    ]
    rendered = [font.render(linha, True, PANEL_TEXT) for linha in linhas]
    largura = max(r.get_width() for r in rendered) + 16
    altura = sum(r.get_height() + 2 for r in rendered) + 12
    painel = pygame.Surface((largura, altura), pygame.SRCALPHA)
    painel.fill((0, 0, 0, 170))
    x = screen.get_width() - largura - 8
    y = 8
    screen.blit(painel, (x, y))
    y += 6
    for r in rendered:
        screen.blit(r, (x + 8, y))
        y += r.get_height() + 2
