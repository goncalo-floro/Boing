import pygame

from game.entities.bola import Bola
from game.entities.laser import Laser
from game.entities.plataforma import PLAYER_COLORS, Plataforma
from game.entities.plataforma_vitoria import PlataformaVitoria


BACKGROUND = (22, 27, 43)


def limpar_ecra(screen: pygame.Surface) -> None:
    screen.fill(BACKGROUND)


def desenhar_plataforma(
    screen: pygame.Surface,
    platform: Plataforma,
    camera_y: float,
) -> None:
    if platform.destroyed:
        return

    platform_rect = pygame.Rect(
        round(platform.x),
        round(platform.y - camera_y),
        platform.width,
        platform.height,
    )
    if isinstance(platform, Laser):
        color = (255, 65, 75)
    elif isinstance(platform, PlataformaVitoria):
        color = (255, 205, 70)
    elif platform.shared:
        color = (190, 195, 210)
    elif platform.player_mask & 1:
        color = PLAYER_COLORS[0]
    else:
        return

    pygame.draw.rect(screen, color, platform_rect, border_radius=7)


def desenhar_bola(
    screen: pygame.Surface,
    ball: Bola,
    camera_y: float,
) -> None:
    pygame.draw.circle(
        screen,
        ball.color,
        (round(ball.x), round(ball.y - camera_y)),
        ball.radius,
    )


def desenhar_interface(
    screen: pygame.Surface,
    tempo: float,
    dead: bool,
    won: bool,
    font: pygame.font.Font,
) -> None:
    screen.blit(font.render(f"Tempo: {tempo:.2f}s", True, (240, 243, 250)), (16, 16))

    if won:
        text = f"Chegaste em {tempo:.2f}s! À espera dos outros..."
    elif dead:
        text = "Morreste - carrega R para recomeçar"
    else:
        return
    message = font.render(text, True, (255, 255, 255))
    screen.blit(
        message,
        message.get_rect(center=(screen.get_width() / 2, screen.get_height() / 2)),
    )

GHOST_ALPHA = 90


def desenhar_fantasma(
    screen: pygame.Surface,
    x: float,
    y: float,
    color: tuple[int, int, int],
    camera_y: float,
    radius: int = 18,
) -> None:
    """Bola de um adversário: semi-transparente e sem o mapa dele."""
    screen_y = y - camera_y
    if screen_y < -radius or screen_y > screen.get_height() + radius:
        # Fora do ecrã: seta na borda a indicar onde está o adversário.
        arrow = pygame.Surface((24, 14), pygame.SRCALPHA)
        above = screen_y < 0
        points = [(12, 0), (0, 14), (24, 14)] if above else [(0, 0), (24, 0), (12, 14)]
        pygame.draw.polygon(arrow, (*color, 170), points)
        arrow_y = 6 if above else screen.get_height() - 20
        screen.blit(arrow, (round(x) - 12, arrow_y))
        return

    ghost = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    pygame.draw.circle(ghost, (*color, GHOST_ALPHA), (radius, radius), radius)
    screen.blit(ghost, (round(x) - radius, round(screen_y) - radius))


def desenhar_lobby(
    screen: pygame.Surface,
    font: pygame.font.Font,
    player_id: int | None,
    players: list[int],
    full: bool,
    button: pygame.Rect,
) -> None:
    limpar_ecra(screen)
    center_x = screen.get_width() / 2
    white = (240, 243, 250)

    title = font.render("Bola Saltitante - Lobby", True, white)
    screen.blit(title, title.get_rect(center=(center_x, 120)))

    if full:
        status = "Servidor cheio ou jogo já começou"
    elif player_id is None:
        status = "A ligar ao servidor..."
    else:
        status = f"Jogadores ligados: {len(players)}/{len(PLAYER_COLORS)}"
    status_text = font.render(status, True, white)
    screen.blit(status_text, status_text.get_rect(center=(center_x, 190)))

    for i, pid in enumerate(players):
        pos = (round(center_x + (i - (len(players) - 1) / 2) * 70), 260)
        pygame.draw.circle(screen, PLAYER_COLORS[pid - 1], pos, 18)
        if pid == player_id:
            pygame.draw.circle(screen, white, pos, 24, 2)

    enabled = player_id is not None
    if not enabled:
        color = (80, 85, 100)
    elif button.collidepoint(pygame.mouse.get_pos()):
        color = (83, 210, 153)
    else:
        color = (60, 150, 110)
    pygame.draw.rect(screen, color, button, border_radius=10)
    label = font.render("START", True, white)
    screen.blit(label, label.get_rect(center=button.center))

    hint = font.render("Clique ou Enter para começar", True, (150, 155, 175))
    screen.blit(hint, hint.get_rect(center=(center_x, button.bottom + 40)))


def desenhar_scoreboard(
    screen: pygame.Surface,
    font: pygame.font.Font,
    results: list[tuple[int, float]],
    player_id: int | None,
) -> None:
    limpar_ecra(screen)
    center_x = screen.get_width() / 2
    white = (240, 243, 250)

    title = font.render("Classificação", True, white)
    screen.blit(title, title.get_rect(center=(center_x, 110)))

    for place, (pid, tempo) in enumerate(results, start=1):
        y = 180 + (place - 1) * 60
        color = white if pid == player_id else (170, 175, 195)
        pygame.draw.circle(screen, PLAYER_COLORS[pid - 1], (round(center_x - 150), y), 18)
        name = f"{place}. Jogador {pid}" + (" (tu)" if pid == player_id else "")
        screen.blit(font.render(name, True, color), (center_x - 115, y - 11))
        time_text = font.render(f"{tempo:.2f}s", True, color)
        screen.blit(time_text, time_text.get_rect(midright=(center_x + 190, y)))

    hint = font.render("Enter para voltar ao lobby", True, (150, 155, 175))
    screen.blit(hint, hint.get_rect(center=(center_x, screen.get_height() - 60)))
