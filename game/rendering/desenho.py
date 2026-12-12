import math
from typing import TYPE_CHECKING

import pygame

from game.constantes import (
    BACKGROUND,
    COIN_SCALE,
    GHOST_ALPHA,
    PLAYER_COLORS,
    SPRITES_DIR,
    VICTORY_ARROW_MARGIN,
)
from game.entities.bola import Bola
from game.entities.estados_bola import Diving
from game.entities.laser import Laser
from game.entities.plataforma_movivel import PlataformaMovivel
from game.entities.plataforma import Plataforma
from game.entities.plataforma_inversa import PlataformaInversa
from game.entities.plataforma_saltitante import PlataformaSaltitante
from game.entities.plataforma_vitoria import PlataformaVitoria
from game.rendering.janela import rato

if TYPE_CHECKING:
    from game.rede import Sala


_sprites: dict[str, pygame.Surface] = {}
_sprites_escalados: dict[tuple[str, tuple[int, int]], pygame.Surface] = {}


def _sprite_plataforma(nome: str, tamanho: tuple[int, int]) -> pygame.Surface:
    """Carrega (uma vez) o sprite e devolve-o escalado ao tamanho da plataforma."""
    chave = (nome, tamanho)
    escalado = _sprites_escalados.get(chave)
    if escalado is None:
        original = _sprites.get(nome)
        if original is None:
            original = pygame.image.load(SPRITES_DIR / f"{nome}.png").convert_alpha()
            _sprites[nome] = original
        # scale (sem suavizar) para manter o aspeto pixel art.
        escalado = pygame.transform.scale(original, tamanho)
        _sprites_escalados[chave] = escalado
    return escalado


def limpar_ecra(screen: pygame.Surface) -> None:
    screen.fill(BACKGROUND)


def desenhar_plataforma(
    screen: pygame.Surface,
    platform: Plataforma,
    camera_y: float,
    camera_x: float = 0.0,
) -> None:
    if platform.destroyed:
        return

    platform_rect = pygame.Rect(
        round(platform.x - camera_x),
        round(platform.y - camera_y),
        platform.width,
        platform.height,
    )
    if isinstance(platform, Laser):
        sprite = "laser"
    elif isinstance(platform, PlataformaVitoria):
        sprite = "victory"
    elif isinstance(platform, PlataformaSaltitante):
        sprite = "jumper"
    elif isinstance(platform, PlataformaInversa):
        sprite = "inverse"
    elif isinstance(platform, PlataformaMovivel):
        sprite = "moving"
    elif platform.shared:
        # Partilhadas (inclui a inicial) nunca se partem.
        sprite = "unbreakable"
    elif platform.player_mask & 1:
        sprite = "default"
    else:
        return

    screen.blit(_sprite_plataforma(sprite, platform_rect.size), platform_rect)


_seta_vitoria: pygame.Surface | None = None
_setas_rodadas: dict[int, pygame.Surface] = {}


def _sprite_seta(angulo: int) -> pygame.Surface:
    """Seta (a apontar para cima no PNG) recortada e rodada `angulo` graus."""
    global _seta_vitoria
    if _seta_vitoria is None:
        original = pygame.image.load(SPRITES_DIR / "arrow.png").convert_alpha()
        # O PNG tem margem transparente: fica só com a parte visível.
        _seta_vitoria = original.subsurface(original.get_bounding_rect()).copy()
    rodada = _setas_rodadas.get(angulo)
    if rodada is None:
        rodada = pygame.transform.rotate(_seta_vitoria, angulo)
        _setas_rodadas[angulo] = rodada
    return rodada


def desenhar_seta_vitoria(
    screen: pygame.Surface,
    platforms: list[Plataforma],
    ball: Bola,
    camera_y: float,
    camera_x: float = 0.0,
) -> None:
    """Seta na borda do ecrã a apontar para a plataforma de vitória fora de vista."""
    vitorias = [p for p in platforms if isinstance(p, PlataformaVitoria)]
    if not vitorias:
        return
    alvo = min(
        vitorias,
        key=lambda p: (p.x + p.width / 2 - ball.x) ** 2 + (p.y - ball.y) ** 2,
    )
    alvo_rect = pygame.Rect(
        round(alvo.x - camera_x),
        round(alvo.y - camera_y),
        alvo.width,
        alvo.height,
    )
    if screen.get_rect().colliderect(alvo_rect):
        return

    meio_w = screen.get_width() / 2
    meio_h = screen.get_height() / 2
    dx = alvo_rect.centerx - meio_w
    dy = alvo_rect.centery - meio_h
    # Avança do centro na direção do alvo até bater na borda (com margem).
    limites = []
    if dx:
        limites.append((meio_w - VICTORY_ARROW_MARGIN) / abs(dx))
    if dy:
        limites.append((meio_h - VICTORY_ARROW_MARGIN) / abs(dy))
    t = min(limites)

    # Pequeno vaivém na direção do alvo para chamar a atenção.
    distancia = math.hypot(dx, dy)
    vaivem = 4 * math.sin(pygame.time.get_ticks() / 150)
    pos_x = meio_w + dx * t + dx / distancia * vaivem
    pos_y = meio_h + dy * t + dy / distancia * vaivem

    # O sprite aponta para cima; rotate() roda no sentido anti-horário.
    angulo = round(math.degrees(math.atan2(-dx, -dy)))
    seta = _sprite_seta(angulo)
    screen.blit(seta, seta.get_rect(center=(round(pos_x), round(pos_y))))


def desenhar_bola(
    screen: pygame.Surface,
    ball: Bola,
    camera_y: float,
    camera_x: float = 0.0,
) -> None:
    cx = round(ball.x - camera_x)
    cy = round(ball.y - camera_y)
    r = ball.radius

    if isinstance(ball.state, Diving):
        # Bola esticada na vertical durante o dive.
        stretched = pygame.Rect(0, 0, round(r * 1.5), round(r * 2.5))
        stretched.center = (cx, cy)
        pygame.draw.ellipse(screen, ball.color, stretched)
        return

    pygame.draw.circle(screen, ball.color, (cx, cy), r)


def desenhar_interface(
    screen: pygame.Surface,
    tempo: float,
    dead: bool,
    won: bool,
    font: pygame.font.Font,
    *,
    waiting_for_players: bool = True,
) -> None:
    screen.blit(font.render(f"Time: {tempo:.2f}s", True, (240, 243, 250)), (16, 16))

    if won and waiting_for_players:
        text = f"Finished in {tempo:.2f}s! Waiting for other players..."
    elif won:
        text = f"Level complete in {tempo:.2f}s! Press R to restart"
    elif dead:
        text = "You died - press R to restart"
    else:
        return
    message = font.render(text, True, (255, 255, 255))
    screen.blit(
        message,
        message.get_rect(center=(screen.get_width() / 2, screen.get_height() / 2)),
    )


def desenhar_contagem(
    screen: pygame.Surface,
    font: pygame.font.Font,
    text: str,
) -> None:
    """3, 2, 1, GO! no centro do ecrã."""
    color = (120, 240, 170) if text == "GO!" else (240, 243, 250)
    label = font.render(text, True, color)
    screen.blit(
        label,
        label.get_rect(center=(screen.get_width() / 2, screen.get_height() / 2)),
    )


def desenhar_pausa(
    screen: pygame.Surface,
    font: pygame.font.Font,
    frozen: bool,
    resume_button: pygame.Rect,
    lobby_button: pygame.Rect,
    quit_button: pygame.Rect,
) -> None:
    white = (240, 243, 250)
    if frozen:
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))
        title = font.render("Paused", True, white)
        screen.blit(
            title,
            title.get_rect(center=(resume_button.centerx, resume_button.top - 40)),
        )
    else:
        # Online: só um painel atrás dos botões, o jogo continua visível.
        box = resume_button.union(quit_button).inflate(40, 40)
        panel = pygame.Surface(box.size, pygame.SRCALPHA)
        panel.fill((0, 0, 0, 170))
        screen.blit(panel, box)

    for button, label in (
        (resume_button, "Back to game"),
        (lobby_button, "Back to lobby"),
        (quit_button, "Quit game"),
    ):
        color = (
            (83, 210, 153)
            if button.collidepoint(rato())
            else (60, 110, 150)
        )
        pygame.draw.rect(screen, color, button, border_radius=10)
        text = font.render(label, True, white)
        screen.blit(text, text.get_rect(center=button.center))


def desenhar_fantasma(
    screen: pygame.Surface,
    x: float,
    y: float,
    color: tuple[int, int, int],
    camera_y: float,
    radius: int = 18,
    camera_x: float = 0.0,
    diving: bool = False,
) -> None:
    """Bola de um adversário: semi-transparente e sem o mapa dele."""
    screen_x = x - camera_x
    screen_y = y - camera_y
    outside_x = screen_x < -radius or screen_x > screen.get_width() + radius
    outside_y = screen_y < -radius or screen_y > screen.get_height() + radius
    if outside_x or outside_y:
        arrow = pygame.Surface((24, 14), pygame.SRCALPHA)
        if outside_y:
            above = screen_y < 0
            points = (
                [(12, 0), (0, 14), (24, 14)]
                if above
                else [(0, 0), (24, 0), (12, 14)]
            )
            pygame.draw.polygon(arrow, (*color, 170), points)
            arrow_x = min(max(round(screen_x) - 12, 0), screen.get_width() - 24)
            arrow_y = 6 if above else screen.get_height() - 20
            screen.blit(arrow, (arrow_x, arrow_y))
        else:
            arrow = pygame.Surface((14, 24), pygame.SRCALPHA)
            left = screen_x < 0
            points = (
                [(0, 12), (14, 0), (14, 24)]
                if left
                else [(0, 0), (14, 12), (0, 24)]
            )
            pygame.draw.polygon(arrow, (*color, 170), points)
            arrow_x = 4 if left else screen.get_width() - 18
            arrow_y = min(
                max(round(screen_y) - 12, 0),
                screen.get_height() - 24,
            )
            screen.blit(arrow, (arrow_x, arrow_y))
        return

    if diving:
        # Igual à bola do jogador: esticada na vertical durante o dive.
        size = (round(radius * 1.5), round(radius * 2.5))
    else:
        size = (radius * 2, radius * 2)
    ghost = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.ellipse(ghost, (*color, GHOST_ALPHA), ghost.get_rect())
    screen.blit(ghost, ghost.get_rect(center=(round(screen_x), round(screen_y))))


def desenhar_lobby_online(
    screen: pygame.Surface,
    font: pygame.font.Font,
    player_id: int | None,
    players: list[int],
    full: bool,
    button: pygame.Rect,
    back_button: pygame.Rect,
    room_id: str,
    room_name: str,
    room_code: str,
    private: bool,
    map_name: str,
    host_id: int | None,
    is_host: bool,
    can_start: bool = True,
) -> None:
    limpar_ecra(screen)
    center_x = screen.get_width() / 2
    white = (240, 243, 250)

    title = font.render(f"{room_name or 'Room'}  #{room_id}", True, white)
    screen.blit(title, title.get_rect(center=(center_x, 105)))
    if private:
        visibility = f"Private room - code {room_code} (share it to invite)"
    else:
        visibility = "Public room"
    subtitle = font.render(visibility, True, (150, 155, 175))
    screen.blit(subtitle, subtitle.get_rect(center=(center_x, 135)))
    map_text = font.render(f"Map: {map_name}", True, (150, 155, 175))
    screen.blit(map_text, map_text.get_rect(center=(center_x, 160)))

    if full:
        status = "Lobby is full or a game is already running"
    elif player_id is None:
        status = "Looking for players..."
    else:
        status = f"Players connected: {len(players)}/{len(PLAYER_COLORS)}"
    status_text = font.render(status, True, white)
    screen.blit(status_text, status_text.get_rect(center=(center_x, 200)))

    for i, pid in enumerate(players):
        pos = (round(center_x + (i - (len(players) - 1) / 2) * 70), 260)
        pygame.draw.circle(screen, PLAYER_COLORS[pid - 1], pos, 18)
        if pid == player_id:
            pygame.draw.circle(screen, white, pos, 24, 2)
        if pid == host_id:
            host_label = font.render("host", True, (150, 155, 175))
            screen.blit(host_label, host_label.get_rect(center=(pos[0], pos[1] + 40)))

    enabled = can_start
    if not enabled:
        color = (80, 85, 100)
    elif button.collidepoint(rato()):
        color = (83, 210, 153)
    else:
        color = (60, 150, 110)
    pygame.draw.rect(screen, color, button, border_radius=10)
    label = font.render("START", True, white)
    screen.blit(label, label.get_rect(center=button.center))

    if enabled:
        hint_text = "Click or press Enter to start"
    elif not is_host:
        hint_text = "Waiting for the host to start..."
    else:
        hint_text = "Waiting for at least 2 players to start..."
    hint = font.render(hint_text, True, (150, 155, 175))
    screen.blit(hint, hint.get_rect(center=(center_x, (button.bottom + back_button.top) / 2)))

    back_color = (
        (83, 210, 153)
        if back_button.collidepoint(rato())
        else (60, 75, 100)
    )
    pygame.draw.rect(screen, back_color, back_button, border_radius=10)
    back_label = font.render("Leave room", True, white)
    screen.blit(back_label, back_label.get_rect(center=back_button.center))

    back_hint = font.render("Press Esc to go back to the room list", True, (150, 155, 175))
    screen.blit(
        back_hint,
        back_hint.get_rect(center=(center_x, back_button.bottom + 25)),
    )


def desenhar_lista_salas(
    screen: pygame.Surface,
    font: pygame.font.Font,
    rooms: list[tuple["Sala", pygame.Rect, bool, bool]],
    buttons: list[tuple[pygame.Rect, str]],
    age: float,
) -> None:
    """Cada sala: (sala, caixa, se dá para entrar, se temos o mapa dela).

    age: segundos desde que a lista foi pedida.
    """
    limpar_ecra(screen)
    center_x = screen.get_width() // 2
    white = (240, 243, 250)
    grey = (150, 155, 175)
    mouse = rato()

    title = font.render("Online Mode - Rooms", True, white)
    screen.blit(title, title.get_rect(center=(center_x, 80)))
    updated = font.render(f"Updated {int(age)}s ago", True, grey)
    screen.blit(updated, updated.get_rect(center=(center_x, 110)))

    if not rooms:
        empty = font.render("No public rooms yet. Create one!", True, grey)
        screen.blit(empty, empty.get_rect(center=(center_x, 200)))

    for number, (sala, rect, joinable, has_map) in enumerate(rooms, start=1):
        if not joinable:
            color = (50, 55, 70)
        elif rect.collidepoint(mouse):
            color = (83, 210, 153)
        else:
            color = (60, 110, 150)
        pygame.draw.rect(screen, color, rect, border_radius=10)
        text_color = white if joinable else grey
        name = font.render(f"{number}. {sala.title}", True, text_color)
        name_rect = screen.blit(name, name.get_rect(midleft=(rect.left + 18, rect.centery)))
        # O id distingue salas com o mesmo nome.
        tag = font.render(f"#{sala.room_id}", True, grey)
        screen.blit(tag, tag.get_rect(midleft=(name_rect.right + 10, rect.centery)))
        status = "playing" if sala.playing else f"{sala.players}/{len(PLAYER_COLORS)}"
        if sala.private:
            status = f"private  {status}"
        info = font.render(status, True, text_color)
        info_rect = screen.blit(info, info.get_rect(midright=(rect.right - 18, rect.centery)))
        # O mapa: a vermelho quando não o temos (ou é diferente) e não se pode entrar.
        map_label = (sala.map_name or "?")[:12]
        if has_map:
            map_text = font.render(map_label, True, grey)
        else:
            map_text = font.render(f"no map: {map_label}", True, (255, 130, 130))
        screen.blit(map_text, map_text.get_rect(midright=(info_rect.left - 16, rect.centery)))

    for button, label in buttons:
        color = (83, 210, 153) if button.collidepoint(mouse) else (60, 75, 100)
        pygame.draw.rect(screen, color, button, border_radius=10)
        text = font.render(label, True, white)
        screen.blit(text, text.get_rect(center=button.center))

    hint = font.render("1-5: join  |  C: create  |  R: refresh  |  Esc: back", True, grey)
    screen.blit(hint, hint.get_rect(center=(center_x, screen.get_height() - 30)))


def desenhar_formulario(
    screen: pygame.Surface,
    font: pygame.font.Font,
    title: str,
    fields: list[tuple[str, str, pygame.Rect, bool]],
    error_message: str | None,
    confirm: tuple[pygame.Rect, str],
    back: tuple[pygame.Rect, str],
    hint_text: str,
) -> None:
    """Ecrã com caixas de texto (criar sala, código de uma sala privada)."""
    limpar_ecra(screen)
    center_x = screen.get_width() // 2
    white = (240, 243, 250)
    grey = (150, 155, 175)
    mouse = rato()

    heading = font.render(title, True, white)
    screen.blit(heading, heading.get_rect(center=(center_x, 100)))

    # Cada campo: etiqueta por cima e caixa; o campo ativo tem borda verde e cursor.
    for label, text, rect, focused in fields:
        caption = font.render(label, True, grey)
        screen.blit(caption, caption.get_rect(midbottom=(rect.centerx, rect.top - 6)))
        border = (83, 210, 153) if focused else (60, 75, 100)
        pygame.draw.rect(screen, (32, 38, 58), rect, border_radius=8)
        pygame.draw.rect(screen, border, rect, 3, border_radius=8)
        value = font.render(text, True, white)
        screen.blit(value, value.get_rect(midleft=(rect.left + 14, rect.centery)))

    confirm_button = confirm[0]
    if error_message:
        error = font.render(error_message, True, (255, 130, 130))
        screen.blit(error, error.get_rect(center=(center_x, confirm_button.top - 30)))

    for button, label in (confirm, back):
        color = (83, 210, 153) if button.collidepoint(mouse) else (60, 75, 100)
        pygame.draw.rect(screen, color, button, border_radius=10)
        text_surface = font.render(label, True, white)
        screen.blit(text_surface, text_surface.get_rect(center=button.center))

    hint = font.render(hint_text, True, grey)
    screen.blit(hint, hint.get_rect(center=(center_x, screen.get_height() - 30)))


_moeda: pygame.Surface | None = None


def _sprite_moeda() -> pygame.Surface:
    global _moeda
    if _moeda is None:
        original = pygame.image.load(SPRITES_DIR / "coin.png").convert_alpha()
        recorte = original.subsurface(original.get_bounding_rect())
        _moeda = pygame.transform.scale_by(recorte, COIN_SCALE)
    return _moeda


def desenhar_moedas(
    screen: pygame.Surface,
    font: pygame.font.Font,
    coins: int,
) -> None:
    """Moeda no canto superior esquerdo com a quantidade à direita."""
    moeda = _sprite_moeda()
    rect = moeda.get_rect(topleft=(16, 16))
    screen.blit(moeda, rect)
    texto = font.render(str(coins), True, (255, 220, 90))
    screen.blit(texto, texto.get_rect(midleft=(rect.right + 10, rect.centery)))


def _desenhar_ganho_moedas(
    screen: pygame.Surface,
    font: pygame.font.Font,
    coins: int,
    center: tuple[float, float],
) -> None:
    if not coins:
        return
    moeda = _sprite_moeda()
    texto = font.render(f"+{coins}", True, (255, 220, 90))
    largura = moeda.get_width() + 8 + texto.get_width()
    x = round(center[0] - largura / 2)
    screen.blit(moeda, moeda.get_rect(midleft=(x, center[1])))
    screen.blit(
        texto,
        texto.get_rect(midleft=(x + moeda.get_width() + 8, center[1])),
    )


def desenhar_lobby_principal(
    screen: pygame.Surface,
    font: pygame.font.Font,
    online_button: pygame.Rect,
    local_button: pygame.Rect,
    map_editor_button: pygame.Rect,
    controls_button: pygame.Rect,
    error_message: str | None,
    coins: int = 0,
) -> None:
    limpar_ecra(screen)
    desenhar_moedas(screen, font, coins)
    center_x = screen.get_width() // 2
    white = (240, 243, 250)

    title = font.render("Bouncing Ball - Lobby", True, white)
    screen.blit(title, title.get_rect(center=(center_x, 150)))

    for button, label in (
        (online_button, "Online Mode"),
        (local_button, "Local Mode"),
        (map_editor_button, "Map Editor"),
        (controls_button, "Controls"),
    ):
        color = (
            (83, 210, 153)
            if button.collidepoint(rato())
            else (60, 110, 150)
        )
        pygame.draw.rect(screen, color, button, border_radius=10)
        text = font.render(label, True, white)
        screen.blit(text, text.get_rect(center=button.center))

    hint = font.render(
        "Online: O/1  |  Local: L/2  |  Editor: E/3  |  Controls: C/4", True, (150, 155, 175)
    )
    screen.blit(hint, hint.get_rect(center=(center_x, controls_button.bottom + 35)))

    if error_message:
        error = font.render(error_message[:90], True, (255, 130, 130))
        screen.blit(error, error.get_rect(center=(center_x, online_button.top - 25)))


def draw_local_result(
    screen: pygame.Surface,
    font: pygame.font.Font,
    tempo: float,
    won: bool,
    retry_button: pygame.Rect,
    back_button: pygame.Rect,
) -> None:
    limpar_ecra(screen)
    center_x = screen.get_width() // 2
    title_text = "Level complete!" if won else "Level failed"
    title_color = (120, 240, 170) if won else (255, 130, 130)
    title = font.render(title_text, True, title_color)
    screen.blit(title, title.get_rect(center=(center_x, 190)))

    result = font.render(f"Time: {tempo:.2f} seconds", True, (240, 243, 250))
    screen.blit(result, result.get_rect(center=(center_x, 250)))

    for button, label in (
        (retry_button, "Retry"),
        (back_button, "Back to lobby"),
    ):
        color = (
            (83, 210, 153)
            if button.collidepoint(rato())
            else (60, 110, 150)
        )
        pygame.draw.rect(screen, color, button, border_radius=10)
        text = font.render(label, True, (240, 243, 250))
        screen.blit(text, text.get_rect(center=button.center))

    hint = font.render("R: retry  |  Esc: back to lobby", True, (150, 155, 175))
    screen.blit(hint, hint.get_rect(center=(center_x, 490)))


def desenhar_scoreboard(
    screen: pygame.Surface,
    font: pygame.font.Font,
    results: list[tuple[int, float]],
    player_id: int | None,
    map_mode: str,
    retry_button: pygame.Rect,
    back_button: pygame.Rect,
    coins_earned: int = 0,
) -> None:
    limpar_ecra(screen)
    center_x = screen.get_width() / 2
    white = (240, 243, 250)
    _desenhar_ganho_moedas(
        screen, font, coins_earned, (center_x, retry_button.top - 22)
    )

    title_text = "Co-op victory!" if map_mode == "coop" else "Leaderboard"
    title = font.render(title_text, True, white)
    screen.blit(title, title.get_rect(center=(center_x, 110)))

    displayed_results = results if map_mode == "competition" else sorted(results)
    for place, (pid, tempo) in enumerate(displayed_results, start=1):
        y = 180 + (place - 1) * 60
        color = white if pid == player_id else (170, 175, 195)
        pygame.draw.circle(screen, PLAYER_COLORS[pid - 1], (round(center_x - 150), y), 18)
        prefix = f"{place}. " if map_mode == "competition" else ""
        name = prefix + f"Player {pid}" + (" (you)" if pid == player_id else "")
        screen.blit(font.render(name, True, color), (center_x - 115, y - 11))
        time_text = font.render(f"{tempo:.2f}s", True, color)
        screen.blit(time_text, time_text.get_rect(midright=(center_x + 190, y)))

    for button, label in (
        (retry_button, "Play again"),
        (back_button, "Back to lobby"),
    ):
        button_color = (
            (83, 210, 153)
            if button.collidepoint(rato())
            else (60, 110, 150)
        )
        pygame.draw.rect(screen, button_color, button, border_radius=10)
        button_text = font.render(label, True, white)
        screen.blit(button_text, button_text.get_rect(center=button.center))

    hint = font.render(
        "Enter: play again  |  Esc: back to lobby",
        True,
        (150, 155, 175),
    )
    screen.blit(hint, hint.get_rect(center=(center_x, screen.get_height() - 25)))


def desenhar_controlos(
    screen: pygame.Surface,
    font: pygame.font.Font,
    teclas: list[dict[str, int]],
    celulas: list[tuple[int, str, pygame.Rect]],
    a_mudar: tuple[int, str] | None,
    buttons: list[tuple[pygame.Rect, str]],
    mensagem: str | None,
) -> None:
    """Grelha jogador x ação com a tecla de cada um; a que está a mudar fica a amarelo."""
    limpar_ecra(screen)
    center_x = screen.get_width() // 2
    white = (240, 243, 250)
    grey = (150, 155, 175)
    mouse = rato()

    title = font.render("Controls", True, white)
    screen.blit(title, title.get_rect(center=(center_x, 55)))

    for jogador, acao, rect in celulas:
        if jogador == 0:
            header = font.render(acao.capitalize(), True, grey)
            screen.blit(header, header.get_rect(midbottom=(rect.centerx, rect.top - 10)))
        if acao == "left":
            pos = (rect.left - 150, rect.centery)
            pygame.draw.circle(screen, PLAYER_COLORS[jogador], pos, 14)
            label = font.render(f"Player {jogador + 1}", True, white)
            screen.blit(label, label.get_rect(midleft=(pos[0] + 24, pos[1])))

        if a_mudar == (jogador, acao):
            color, texto = (200, 160, 60), "..."
        else:
            color = (83, 210, 153) if rect.collidepoint(mouse) else (60, 110, 150)
            texto = pygame.key.name(teclas[jogador][acao]).upper()
        pygame.draw.rect(screen, color, rect, border_radius=10)
        text = font.render(texto, True, white)
        screen.blit(text, text.get_rect(center=rect.center))

    pad = font.render("Controller: stick/D-pad to move, A to dive, Start to pause", True, grey)
    screen.blit(pad, pad.get_rect(center=(center_x, celulas[-1][2].bottom + 30)))
    if mensagem:
        error = font.render(mensagem, True, (255, 130, 130))
        screen.blit(error, error.get_rect(center=(center_x, celulas[-1][2].bottom + 60)))

    for button, label in buttons:
        color = (83, 210, 153) if button.collidepoint(mouse) else (60, 75, 100)
        pygame.draw.rect(screen, color, button, border_radius=10)
        text = font.render(label, True, white)
        screen.blit(text, text.get_rect(center=button.center))

    hint_text = (
        "Press the new key  |  Esc: cancel"
        if a_mudar is not None
        else "Click a key to change it  |  Esc: back"
    )
    hint = font.render(hint_text, True, grey)
    screen.blit(hint, hint.get_rect(center=(center_x, screen.get_height() - 30)))
