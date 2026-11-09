import pygame

from game.entities.bola import Bola
from game.entities.laser import Laser
from game.entities.plataforma import PLAYER_COLORS, Plataforma


BACKGROUND = (22, 27, 43)


def limpar_ecra(screen: pygame.Surface) -> None:
    screen.fill(BACKGROUND)


def desenhar_plataforma(
    screen: pygame.Surface,
    platform: Plataforma,
    player: int,
) -> None:
    if not platform.destroyed:
        platform_rect = pygame.Rect(
            round(platform.x),
            round(platform.y),
            platform.width,
            platform.height,
        )
        if isinstance(platform, Laser):
            pygame.draw.rect(screen, (255, 65, 75), platform_rect, border_radius=7)
            return

        if platform.shared:
            pygame.draw.rect(screen, (190, 195, 210), platform_rect, border_radius=7)
            return

        player_bit = 1 << player
        if not platform.player_mask & player_bit:
            return

        pygame.draw.rect(
            screen,
            PLAYER_COLORS[player],
            platform_rect,
            border_radius=7,
        )


def desenhar_bola(
    screen: pygame.Surface,
    ball: Bola,
) -> None:
    pygame.draw.circle(
        screen,
        ball.color,
        (round(ball.x), round(ball.y)),
        ball.radius,
    )


def desenhar_interface(
    screen: pygame.Surface,
    balls: list[Bola],
    finished: bool,
    won: bool,
    font: pygame.font.Font,
) -> None:
    for player, ball in enumerate(balls, start=1):
        if ball.dead or ball.won:
            text = f"Jogador {player}: {'chegou!' if ball.won else 'morreu!'}"
            color = (120, 240, 170) if ball.won else (255, 130, 130)
            screen.blit(font.render(text, True, color), (16, 16 + (player - 1) * 32))

    if finished:
        text = (
            "Nível concluído - carrega R para recomeçar"
            if won
            else "Fim de jogo - carrega R para recomeçar"
        )
        message = font.render(text, True, (255, 255, 255))
        screen.blit(
            message,
            message.get_rect(
                center=(screen.get_width() / 2, screen.get_height() / 2)
            ),
        )
