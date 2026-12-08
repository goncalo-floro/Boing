from typing import TYPE_CHECKING

import pygame

from game.constantes import (
    EDITOR_CELL_HEIGHT,
    EDITOR_CELL_WIDTH,
    MOVING_PLATFORM_CODE,
    PLAYER_COLORS,
    SHARED_PLATFORM_CODE,
    START_PLATFORM_CODE,
)
from game.rendering.desenho import _sprite_plataforma, limpar_ecra

if TYPE_CHECKING:
    from game.menus.map_editor import MapEditorState


WHITE = (240, 243, 250)
GREY = (150, 155, 175)
DARK = (60, 75, 100)
HOVER = (83, 210, 153)
ERROR = (255, 130, 130)
OK = (120, 240, 170)
MAP_BG = (30, 36, 56)
GRID_LINE = (44, 52, 76)
PANEL_BG = (30, 35, 52)
PATH_COLOR = (80, 200, 255)

# Sprite de cada código que não é de jogador.
CODE_SPRITES = {
    SHARED_PLATFORM_CODE: "unbreakable",
    START_PLATFORM_CODE: "unbreakable",
    17: "victory",
    18: "laser",
    19: "jumper",
    21: "inverse",
}

PLATFORM_W = EDITOR_CELL_WIDTH - 6
PLATFORM_H = 9


def _button(
    screen: pygame.Surface,
    font: pygame.font.Font,
    rect: pygame.Rect,
    label: str,
    color: tuple[int, int, int] = DARK,
) -> None:
    if rect.collidepoint(pygame.mouse.get_pos()):
        color = HOVER
    pygame.draw.rect(screen, color, rect, border_radius=8)
    text = font.render(label, True, WHITE)
    screen.blit(text, text.get_rect(center=rect.center))


def desenhar_lista_projetos(
    screen: pygame.Surface,
    font: pygame.font.Font,
    rows: list[tuple[int, str, pygame.Rect]],
    total: int,
    buttons: list[tuple[pygame.Rect, str]],
    error_message: str | None,
) -> None:
    limpar_ecra(screen)
    center_x = screen.get_width() // 2
    mouse = pygame.mouse.get_pos()

    title = font.render("Map Editor - Projects", True, WHITE)
    screen.blit(title, title.get_rect(center=(center_x, 55)))
    if not rows:
        empty = font.render("No projects yet. Create one!", True, GREY)
        screen.blit(empty, empty.get_rect(center=(center_x, 200)))

    first = rows[0][0] if rows else 0
    for index, name, rect in rows:
        color = HOVER if rect.collidepoint(mouse) else (60, 110, 150)
        pygame.draw.rect(screen, color, rect, border_radius=10)
        label = font.render(f"{index - first + 1}. {name}", True, WHITE)
        screen.blit(label, label.get_rect(midleft=(rect.left + 18, rect.centery)))
    if total > len(rows):
        more = font.render(f"{first + 1}-{first + len(rows)} of {total}", True, GREY)
        screen.blit(more, more.get_rect(midright=(rows[-1][2].right, rows[-1][2].bottom + 14)))

    for button, label in buttons:
        _button(screen, font, button, label)

    if error_message:
        error = font.render(error_message[:70], True, ERROR)
        screen.blit(error, error.get_rect(center=(center_x, buttons[0][0].top - 20)))

    hint = font.render("1-6: open  |  N: new  |  Wheel: scroll  |  Esc: back", True, GREY)
    screen.blit(hint, hint.get_rect(center=(center_x, screen.get_height() - 30)))


def _platform_rect(cell: pygame.Rect, zoom: float) -> pygame.Rect:
    """A plataforma dentro da casa, à escala do zoom."""
    rect = pygame.Rect(
        0, 0, max(4, round(PLATFORM_W * zoom)), max(3, round(PLATFORM_H * zoom))
    )
    rect.center = cell.center
    return rect


def _player_dots(
    screen: pygame.Surface, platform: pygame.Rect, mask: int
) -> None:
    """Quatro quadradinhos por baixo: que jogadores têm esta plataforma."""
    for player in range(4):
        dot = pygame.Rect(platform.left + 3 + player * 8, platform.bottom + 3, 6, 4)
        color = PLAYER_COLORS[player] if mask & (1 << player) else (55, 60, 80)
        pygame.draw.rect(screen, color, dot)


def _draw_cell(
    screen: pygame.Surface,
    editor: "MapEditorState",
    linha: int,
    coluna: int,
    cell: pygame.Rect,
) -> None:
    code = editor.projeto.celulas[linha][coluna]
    if code == 0:
        return
    zoom = editor.zoom_factor
    platform = _platform_rect(cell, zoom)

    if code == MOVING_PLATFORM_CODE:
        bad = (linha, coluna) in editor.problemas.casas
        color = ERROR if bad else PATH_COLOR
        celulas = editor.projeto.celulas
        # Liga às casas vizinhas do mesmo caminho.
        for dl, dc in ((0, 1), (1, 0)):
            nl, nc = linha + dl, coluna + dc
            if nl < editor.projeto.linhas and nc < editor.projeto.colunas:
                if celulas[nl][nc] == MOVING_PLATFORM_CODE:
                    end = (cell.centerx + dc * editor.cell_w, cell.centery + dl * editor.cell_h)
                    pygame.draw.line(screen, color, cell.center, end, max(1, round(3 * zoom)))
        pygame.draw.circle(screen, color, cell.center, max(2, round(5 * zoom)))
        return

    if 1 <= code <= 15:
        if code & (1 << editor.view):
            screen.blit(_sprite_plataforma("default", platform.size), platform)
        else:
            # De outro jogador: só um contorno, para se saber que há ali algo.
            pygame.draw.rect(screen, (70, 76, 100), platform, 1)
        if zoom >= 0.7:
            _player_dots(screen, platform, code)
        else:
            # Pequeno demais para os 4 quadradinhos: um traço com a cor do 1.º jogador.
            first = (code & -code).bit_length() - 1
            pygame.draw.line(
                screen, PLAYER_COLORS[first], platform.bottomleft, platform.bottomright
            )
        return

    screen.blit(_sprite_plataforma(CODE_SPRITES[code], platform.size), platform)
    if code == START_PLATFORM_CODE:
        # A bola do jogador da vista em cima da plataforma inicial.
        radius = max(2, round(6 * zoom))
        pygame.draw.circle(
            screen, PLAYER_COLORS[editor.view], (platform.centerx, platform.top - radius), radius
        )
    if (linha, coluna) in editor.problemas.casas:
        pygame.draw.rect(screen, ERROR, cell, 2)


def _draw_grid(screen: pygame.Surface, editor: "MapEditorState") -> None:
    area = editor.grid_area
    screen.set_clip(area)
    map_rect = pygame.Rect(editor.map_origin, editor.map_size)
    pygame.draw.rect(screen, MAP_BG, map_rect)

    first_col = max(0, (area.left - map_rect.left) // editor.cell_w)
    last_col = min(editor.projeto.colunas, (area.right - map_rect.left) // editor.cell_w + 1)
    first_row = max(0, (area.top - map_rect.top) // editor.cell_h)
    last_row = min(editor.projeto.linhas, (area.bottom - map_rect.top) // editor.cell_h + 1)

    for coluna in range(first_col, last_col + 1):
        x = map_rect.left + coluna * editor.cell_w
        pygame.draw.line(screen, GRID_LINE, (x, map_rect.top), (x, map_rect.bottom))
    for linha in range(first_row, last_row + 1):
        y = map_rect.top + linha * editor.cell_h
        pygame.draw.line(screen, GRID_LINE, (map_rect.left, y), (map_rect.right, y))

    for linha in range(first_row, last_row):
        for coluna in range(first_col, last_col):
            _draw_cell(screen, editor, linha, coluna, editor.cell_rect(linha, coluna))

    hovered = editor.cell_at(pygame.mouse.get_pos())
    if hovered is not None and not editor.moving_view:
        pygame.draw.rect(screen, WHITE, editor.cell_rect(*hovered), 1)

    # A borda do mapa tem a cor do jogador da vista.
    pygame.draw.rect(screen, PLAYER_COLORS[editor.view], map_rect, 2)
    screen.set_clip(None)


def _draw_top_bar(
    screen: pygame.Surface, font: pygame.font.Font, small: pygame.font.Font, editor: "MapEditorState"
) -> None:
    pygame.draw.rect(screen, PANEL_BG, (0, 0, screen.get_width(), editor.grid_area.top))
    for index, tab in enumerate(editor.view_tabs):
        color = PLAYER_COLORS[index]
        if index == editor.view:
            pygame.draw.rect(screen, color, tab, border_radius=8)
            text_color = (20, 24, 36)
        else:
            pygame.draw.rect(screen, color, tab, 2, border_radius=8)
            text_color = color
        label = small.render(f"P{index + 1}", True, text_color)
        screen.blit(label, label.get_rect(center=tab.center))

    mode = "Competition" if editor.projeto.modo == "competition" else "Co-op"
    _button(screen, small, editor.mode_button, mode, (60, 110, 150))

    # Place (pintar) / Move (arrastar a vista): o ativo fica destacado.
    moving = editor.moving_view
    for button, label, active in (
        (editor.place_button, "Place", not moving),
        (editor.move_button, "Move", moving),
    ):
        _button(screen, small, button, label, (83, 150, 120) if active else DARK)

    _button(screen, small, editor.zoom_out_button, "-")
    _button(screen, small, editor.zoom_in_button, "+")
    zoom = small.render(f"{round(editor.zoom_factor * 100)}%", True, WHITE)
    middle = (editor.zoom_out_button.right + editor.zoom_in_button.left) // 2
    screen.blit(zoom, zoom.get_rect(center=(middle, editor.zoom_in_button.centery)))

    name = editor.projeto.nome + (" *" if editor.dirty else "")
    text = small.render(name[:22], True, WHITE)
    screen.blit(text, text.get_rect(midleft=(editor.panel_rect.left + 8, editor.mode_button.centery)))


def _draw_panel(
    screen: pygame.Surface, small: pygame.font.Font, editor: "MapEditorState"
) -> None:
    from game.menus.map_editor import TOOLS

    pygame.draw.rect(screen, PANEL_BG, editor.panel_rect)
    pygame.draw.line(
        screen, GRID_LINE, editor.panel_rect.topleft, (editor.panel_rect.left, screen.get_height())
    )
    left = editor.tool_rects[0].left
    mouse = pygame.mouse.get_pos()

    screen.blit(small.render("Platforms", True, GREY), (left, editor.tool_rects[0].top - 20))
    for index, (tool, rect) in enumerate(zip(TOOLS, editor.tool_rects)):
        if index == editor.tool:
            pygame.draw.rect(screen, (60, 110, 150), rect, border_radius=6)
        elif rect.collidepoint(mouse):
            pygame.draw.rect(screen, (45, 55, 80), rect, border_radius=6)
        icon = pygame.Rect(rect.left + 6, rect.centery - PLATFORM_H // 2, PLATFORM_W, PLATFORM_H)
        if tool.codigo == MOVING_PLATFORM_CODE:
            pygame.draw.line(screen, PATH_COLOR, icon.midleft, icon.midright, 3)
            pygame.draw.circle(screen, PATH_COLOR, icon.center, 5)
        elif tool.sprite is not None:
            screen.blit(_sprite_plataforma(tool.sprite, icon.size), icon)
            if tool.codigo == START_PLATFORM_CODE:
                pygame.draw.circle(screen, WHITE, (icon.centerx, icon.top - 4), 4)
        else:
            pygame.draw.line(screen, ERROR, icon.topleft, icon.bottomright, 2)
            pygame.draw.line(screen, ERROR, icon.bottomleft, icon.topright, 2)
        label = small.render(tool.nome, True, WHITE)
        screen.blit(label, label.get_rect(midleft=(icon.right + 10, rect.centery)))

    # Jogadores da plataforma: escolhem-se só na plataforma de jogador.
    choosing = editor.current_tool.codigo is None
    caption = "Players" if choosing else "Players (all, automatic)"
    screen.blit(small.render(caption, True, GREY), (left, editor.player_boxes[0].top - 20))
    mask = editor.shown_mask()
    for index, box in enumerate(editor.player_boxes):
        color = PLAYER_COLORS[index] if choosing else (90, 95, 115)
        if mask & (1 << index):
            pygame.draw.rect(screen, color, box, border_radius=6)
            text_color = (20, 24, 36)
        else:
            pygame.draw.rect(screen, color, box, 2, border_radius=6)
            text_color = color
        label = small.render(f"P{index + 1}", True, text_color)
        screen.blit(label, label.get_rect(center=box.center))

    sizes = {"Columns": editor.projeto.colunas, "Rows": editor.projeto.linhas}
    for label, minus, plus, _ in editor.size_rows:
        text = small.render(f"{label}: {sizes[label]}", True, WHITE)
        screen.blit(text, text.get_rect(midleft=(left, minus.centery)))
        _button(screen, small, minus, "-")
        _button(screen, small, plus, "+")

    _button(screen, small, editor.save_button, "Save (Ctrl+S)")
    export_color = (60, 110, 150) if editor.problemas.ok else (70, 60, 70)
    _button(screen, small, editor.export_button, "Export (Ctrl+E)", export_color)
    _button(screen, small, editor.back_button, "Back (Esc)")


def _draw_status(
    screen: pygame.Surface, small: pygame.font.Font, editor: "MapEditorState"
) -> None:
    rect = editor.status_rect
    pygame.draw.rect(screen, PANEL_BG, rect)
    screen.set_clip(rect)
    if editor.message is not None:
        text, color, _ = editor.message
    elif editor.problemas.ok:
        text, color = "Rules OK - ready to export", OK
    else:
        mensagens = editor.problemas.mensagens
        text = mensagens[0] + (f" (+{len(mensagens) - 1} more)" if len(mensagens) > 1 else "")
        color = ERROR
    label = small.render(text, True, color)
    screen.blit(label, label.get_rect(midleft=(rect.left + 10, rect.centery)))
    screen.set_clip(None)


def desenhar_editor(
    screen: pygame.Surface,
    font: pygame.font.Font,
    small: pygame.font.Font,
    editor: "MapEditorState",
) -> None:
    limpar_ecra(screen)
    _draw_grid(screen, editor)
    _draw_top_bar(screen, font, small, editor)
    _draw_panel(screen, small, editor)
    _draw_status(screen, small, editor)
