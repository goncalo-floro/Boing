import pygame

from game.entities.bola import Bola
from game.entities.plataforma import Plataforma


BACKGROUND = (22, 27, 43)


def limpar_ecra(screen: pygame.Surface) -> None:
    screen.fill(BACKGROUND)


def desenhar_plataforma(
    screen: pygame.Surface,
    platform: Plataforma,
) -> None:
    if not platform.destroyed:
        platform_rect = pygame.Rect(
            round(platform.x),
            round(platform.y),
            platform.width,
            platform.height,
        )
        colors = (
            (83, 210, 153),
            (91, 166, 255),
            (224, 120, 255),
            (255, 116, 116),
        )
        players = [
            index for index in range(4) if platform.player_mask & (1 << index)
        ]
        for segment, player in enumerate(players):
            left = platform_rect.left + platform_rect.width * segment // len(players)
            right = (
                platform_rect.left
                + platform_rect.width * (segment + 1) // len(players)
            )
            pygame.draw.rect(
                screen,
                colors[player],
                pygame.Rect(
                    left,
                    platform_rect.top,
                    right - left,
                    platform_rect.height,
                ),
                border_radius=7,
            )


def desenhar_bola(
    screen: pygame.Surface,
    ball: Bola,
) -> None:
    pygame.draw.circle(
        screen,
        (255, 190, 76),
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
