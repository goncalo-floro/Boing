import pygame

from game.entities.bola import Bola
from game.entities.plataforma import Plataforma


BACKGROUND = (22, 27, 43)


def limpar_ecra(screen: pygame.Surface) -> None:
    screen.fill(BACKGROUND)


def desenhar_plataforma(
    screen: pygame.Surface,
    platform: Plataforma,
    camera_y: float,
) -> None:
    if not platform.destroyed:
        platform_rect = pygame.Rect(
            round(platform.x),
            round(platform.y - camera_y),
            platform.width,
            platform.height,
        )
        pygame.draw.rect(
            screen,
            (83, 210, 153),
            platform_rect,
            border_radius=7,
        )


def desenhar_bola(
    screen: pygame.Surface,
    ball: Bola,
    camera_y: float,
) -> None:
    pygame.draw.circle(
        screen,
        (255, 190, 76),
        (round(ball.x), round(ball.y - camera_y)),
        ball.radius,
    )


def desenhar_interface(
    screen: pygame.Surface,
    score: int,
    dead: bool,
    font: pygame.font.Font,
) -> None:
    screen.blit(font.render(f"Altura: {score}", True, (240, 243, 250)), (16, 16))

    if dead:
        message = font.render(
            "Fim de jogo - carrega R para recomeçar",
            True,
            (255, 255, 255),
        )
        screen.blit(
            message,
            message.get_rect(
                center=(screen.get_width() / 2, screen.get_height() / 2)
            ),
        )
