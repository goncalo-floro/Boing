from dataclasses import dataclass

import pygame

from game.constantes import (
    BOUNCY_PLATFORM_CODE,
    EDITOR_CELL_HEIGHT,
    EDITOR_CELL_WIDTH,
    EDITOR_PANEL_WIDTH,
    EDITOR_SCROLL_SPEED,
    EDITOR_STATUS_BAR,
    EDITOR_TOP_BAR,
    EDITOR_UNDO_LIMIT,
    INVERTED_PLATFORM_CODE,
    LASER_CODE,
    MAX_PLAYERS,
    MOVING_PLATFORM_CODE,
    SHARED_PLATFORM_CODE,
    START_PLATFORM_CODE,
    VICTORY_CODE,
)
from game.core.projeto_mapa import ALL_PLAYERS, MODES, Problemas, ProjetoMapa
from game.input.command import OpenMapProjects
from game.input.input_handler import InputHandler
from game.menus.estado import Estado
from game.rendering.editor import desenhar_editor


@dataclass(frozen=True)
class Ferramenta:
    """Uma entrada da paleta. codigo None = plataforma de jogador (máscara)."""

    nome: str
    codigo: int | None
    sprite: str | None


TOOLS = (
    Ferramenta("Player platform", None, "default"),
    Ferramenta("Common", SHARED_PLATFORM_CODE, "unbreakable"),
    Ferramenta("Start", START_PLATFORM_CODE, "unbreakable"),
    Ferramenta("Victory", VICTORY_CODE, "victory"),
    Ferramenta("Laser", LASER_CODE, "laser"),
    Ferramenta("Bouncy", BOUNCY_PLATFORM_CODE, "jumper"),
    Ferramenta("Inverse", INVERTED_PLATFORM_CODE, "inverse"),
    Ferramenta("Moving path", MOVING_PLATFORM_CODE, "moving"),
    Ferramenta("Eraser", 0, None),
)

MESSAGE_SECONDS = 4.0
OK_COLOR = (120, 240, 170)
ERROR_COLOR = (255, 130, 130)


class MapEditorState(Estado):
    """Editor de um projeto de mapa.

    - Vistas P1-P4: o mapa como cada jogador o vê. Só as plataformas de
      jogador (códigos 1-15) mudam de uma vista para a outra.
    - Paleta: escolhe o que se pinta. Na plataforma de jogador escolhem-se
      os jogadores (P1-P4); as outras são de todos automaticamente.
    - Botão esquerdo pinta, direito apaga, do meio copia a casa.
    - As regras são as mesmas que o jogo aplica ao abrir um mapa, e só se
      exporta para maps/ um mapa que as cumpra.
    """

    def __init__(self, engine, projeto: ProjetoMapa) -> None:
        super().__init__(engine)
        self.projeto = projeto
        self.view = 0  # índice do jogador da vista (0-3)
        self.tool = 0
        self.player_mask = 1
        self.scroll_x = 0.0
        self.scroll_y = float("inf")  # começa em baixo, onde está a partida
        self.undo_stack: list[list[list[int]]] = []
        self.stroke: int | None = None  # botão do rato a pintar/apagar
        self.stroke_changed = False
        self.last_cell: tuple[int, int] | None = None
        self.dirty = False
        self.confirm_export = False
        self.leave_unsaved = False
        self.message: tuple[str, tuple[int, int, int], float] | None = None
        self._problemas: Problemas | None = None
        self._layout(engine.screen)
        self._clamp_scroll()
        engine.input_handler = InputHandler(
            [],
            engine,
            {"back_to_projects": OpenMapProjects(engine)},
        )

    # --- Layout -------------------------------------------------------------

    def _layout(self, screen: pygame.Surface) -> None:
        width, height = screen.get_size()
        panel_x = width - EDITOR_PANEL_WIDTH
        self.grid_area = pygame.Rect(
            0,
            EDITOR_TOP_BAR,
            panel_x,
            height - EDITOR_TOP_BAR - EDITOR_STATUS_BAR,
        )
        self.status_rect = pygame.Rect(0, self.grid_area.bottom, panel_x, EDITOR_STATUS_BAR)
        self.panel_rect = pygame.Rect(panel_x, EDITOR_TOP_BAR, EDITOR_PANEL_WIDTH, height)
        self.view_tabs = [pygame.Rect(8 + i * 62, 7, 56, 30) for i in range(MAX_PLAYERS)]
        self.mode_button = pygame.Rect(264, 7, 170, 30)

        left = panel_x + 8
        inner = EDITOR_PANEL_WIDTH - 16
        self.tool_rects = [
            pygame.Rect(left, EDITOR_TOP_BAR + 28 + i * 28, inner, 26)
            for i in range(len(TOOLS))
        ]
        y = self.tool_rects[-1].bottom + 26
        self.player_boxes = [
            pygame.Rect(left + i * 49, y, 43, 26) for i in range(MAX_PLAYERS)
        ]
        y = self.player_boxes[0].bottom + 12
        self.size_rows = []  # (etiqueta, botão -, botão +, mudança)
        for label, change in (("Columns", self.projeto.mudar_colunas), ("Rows", self.projeto.mudar_linhas)):
            minus = pygame.Rect(left + inner - 58, y, 26, 24)
            plus = pygame.Rect(left + inner - 26, y, 26, 24)
            self.size_rows.append((label, minus, plus, change))
            y += 30
        y += 6
        self.save_button = pygame.Rect(left, y, inner, 32)
        self.export_button = pygame.Rect(left, y + 38, inner, 32)
        self.back_button = pygame.Rect(left, y + 76, inner, 32)

    @property
    def map_size(self) -> tuple[int, int]:
        return (
            self.projeto.colunas * EDITOR_CELL_WIDTH,
            self.projeto.linhas * EDITOR_CELL_HEIGHT,
        )

    @property
    def map_origin(self) -> tuple[int, int]:
        """Canto superior esquerdo do mapa no ecrã (centrado se couber)."""
        map_w, map_h = self.map_size
        area = self.grid_area
        if map_w <= area.width:
            x = area.x + (area.width - map_w) // 2
        else:
            x = area.x - round(self.scroll_x)
        if map_h <= area.height:
            y = area.y + (area.height - map_h) // 2
        else:
            y = area.y - round(self.scroll_y)
        return x, y

    def cell_rect(self, linha: int, coluna: int) -> pygame.Rect:
        x, y = self.map_origin
        return pygame.Rect(
            x + coluna * EDITOR_CELL_WIDTH,
            y + linha * EDITOR_CELL_HEIGHT,
            EDITOR_CELL_WIDTH,
            EDITOR_CELL_HEIGHT,
        )

    def cell_at(self, pos: tuple[int, int]) -> tuple[int, int] | None:
        if not self.grid_area.collidepoint(pos):
            return None
        x, y = self.map_origin
        coluna = (pos[0] - x) // EDITOR_CELL_WIDTH
        linha = (pos[1] - y) // EDITOR_CELL_HEIGHT
        if 0 <= linha < self.projeto.linhas and 0 <= coluna < self.projeto.colunas:
            return linha, coluna
        return None

    def _clamp_scroll(self) -> None:
        map_w, map_h = self.map_size
        self.scroll_x = min(max(self.scroll_x, 0.0), max(0, map_w - self.grid_area.width))
        self.scroll_y = min(max(self.scroll_y, 0.0), max(0, map_h - self.grid_area.height))

    # --- Estado do editor ---------------------------------------------------

    @property
    def current_tool(self) -> Ferramenta:
        return TOOLS[self.tool]

    @property
    def problemas(self) -> Problemas:
        if self._problemas is None:
            self._problemas = self.projeto.problemas()
        return self._problemas

    def _changed(self) -> None:
        self._problemas = None
        self.dirty = True
        self.confirm_export = False

    def _say(self, text: str, color: tuple[int, int, int] = OK_COLOR) -> None:
        self.message = (text, color, MESSAGE_SECONDS)

    def _push_undo(self) -> None:
        self.undo_stack.append([list(linha) for linha in self.projeto.celulas])
        del self.undo_stack[:-EDITOR_UNDO_LIMIT]

    def _undo(self) -> None:
        if not self.undo_stack:
            self._say("Nothing to undo", ERROR_COLOR)
            return
        linhas_antes = self.projeto.linhas
        self.projeto.celulas = self.undo_stack.pop()
        # Linhas acrescentadas/tiradas em cima: a vista não salta.
        self.scroll_y += (self.projeto.linhas - linhas_antes) * EDITOR_CELL_HEIGHT
        self._clamp_scroll()
        self._changed()

    def _paint_code(self, button: int) -> int | None:
        if button == 3:
            return 0
        tool = self.current_tool
        if tool.codigo is not None:
            return tool.codigo
        if not self.player_mask:
            self._say("Choose at least one player (P1-P4) for this platform", ERROR_COLOR)
            return None
        # Os 4 jogadores numa plataforma de jogador continuam a ser 15:
        # parte-se para cada um, ao contrário da comum (16).
        return self.player_mask

    def _paint(self, cell: tuple[int, int], button: int) -> None:
        code = self._paint_code(button)
        if code is None:
            return
        cells = [cell]
        if self.last_cell is not None:
            cells = _cells_between(self.last_cell, cell)
        self.last_cell = cell
        for linha, coluna in cells:
            if self.projeto.pintar(linha, coluna, code):
                self.stroke_changed = True
                self._changed()

    def _pick(self, cell: tuple[int, int]) -> None:
        """Botão do meio: escolhe a ferramenta (e jogadores) da casa."""
        code = self.projeto.celulas[cell[0]][cell[1]]
        for index, tool in enumerate(TOOLS):
            if tool.codigo == code:
                self.tool = index
                return
        self.tool = 0
        self.player_mask = code

    def _resize(self, change, delta: int, label: str) -> None:
        self._push_undo()
        if not change(delta):
            self.undo_stack.pop()
            self._say(f"{label} can't go further", ERROR_COLOR)
            return
        if label == "Rows":
            self.scroll_y += delta * EDITOR_CELL_HEIGHT
        self._clamp_scroll()
        self._changed()

    def _toggle_mode(self) -> None:
        index = MODES.index(self.projeto.modo)
        self.projeto.modo = MODES[(index + 1) % len(MODES)]
        self._changed()

    def _save(self) -> bool:
        try:
            self.projeto.guardar()
        except OSError as error:
            self._say(f"Could not save: {error}", ERROR_COLOR)
            return False
        self.dirty = False
        return True

    def _export(self) -> None:
        if not self.problemas.ok:
            self._say("Fix the rules first (bottom bar) to export", ERROR_COLOR)
            return
        if self.projeto.exportacao_substitui_outro() and not self.confirm_export:
            self.confirm_export = True
            self._say(
                f"maps/{self.projeto.nome}.csv exists: Export again to replace it",
                ERROR_COLOR,
            )
            return
        self.confirm_export = False
        try:
            self.projeto.exportar()
        except (OSError, ValueError) as error:
            self._say(f"Could not export: {error}", ERROR_COLOR)
            return
        self._save()
        self._say(f"Exported to maps/{self.projeto.nome}.csv - play it in Local/Online mode")

    def _leave(self, dt: float) -> None:
        # Sai sempre a guardar; se não der, avisa e só sai sem guardar à segunda.
        if self._save() or self.leave_unsaved:
            self.engine.input_handler.execute("back_to_projects", dt)
            return
        self.leave_unsaved = True
        text, color, left = self.message
        self.message = (f"{text} - Back again leaves without saving", color, left)

    # --- Ciclo --------------------------------------------------------------

    def update(self, dt: float) -> None:
        engine = self.engine
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._save()
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                self._key(event, dt)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self._mouse_down(event, dt)
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == self.stroke:
                    if not self.stroke_changed:
                        self.undo_stack.pop()
                    self.stroke = None
                    self.last_cell = None
            elif event.type == pygame.MOUSEMOTION and self.stroke is not None:
                cell = self.cell_at(event.pos)
                if cell is not None:
                    self._paint(cell, self.stroke)
                else:
                    self.last_cell = None
            elif event.type == pygame.MOUSEWHEEL:
                if self.grid_area.collidepoint(pygame.mouse.get_pos()):
                    horizontal = pygame.key.get_mods() & pygame.KMOD_SHIFT
                    dx = event.x * EDITOR_CELL_WIDTH
                    dy = -event.y * EDITOR_CELL_HEIGHT
                    if horizontal:
                        dx, dy = -event.y * EDITOR_CELL_WIDTH, 0
                    self.scroll_x += dx
                    self.scroll_y += dy
                    self._clamp_scroll()
            if engine.state is not self:
                return

        keys = pygame.key.get_pressed()
        dx = keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]
        dy = keys[pygame.K_DOWN] - keys[pygame.K_UP]
        if dx or dy:
            self.scroll_x += dx * EDITOR_SCROLL_SPEED * dt
            self.scroll_y += dy * EDITOR_SCROLL_SPEED * dt
            self._clamp_scroll()

        if self.message is not None:
            text, color, left = self.message
            left -= dt
            self.message = (text, color, left) if left > 0 else None

    def _key(self, event: pygame.event.Event, dt: float) -> None:
        ctrl = event.mod & pygame.KMOD_CTRL
        if event.key == pygame.K_ESCAPE:
            self._leave(dt)
        elif ctrl and event.key == pygame.K_z:
            if self.stroke is None:
                self._undo()
        elif ctrl and event.key == pygame.K_s:
            if self._save():
                self._say("Saved")
        elif ctrl and event.key == pygame.K_e:
            self._export()
        elif pygame.K_1 <= event.key < pygame.K_1 + MAX_PLAYERS:
            self.view = event.key - pygame.K_1
        elif event.key == pygame.K_m:
            self._toggle_mode()

    def _mouse_down(self, event: pygame.event.Event, dt: float) -> None:
        if event.button not in (1, 2, 3) or self.stroke is not None:
            return
        pos = event.pos
        cell = self.cell_at(pos)
        if cell is not None:
            if event.button == 2:
                self._pick(cell)
                return
            self._push_undo()
            self.stroke = event.button
            self.stroke_changed = False
            self.last_cell = None
            self._paint(cell, event.button)
            return
        if event.button != 1:
            return

        for index, tab in enumerate(self.view_tabs):
            if tab.collidepoint(pos):
                self.view = index
                return
        if self.mode_button.collidepoint(pos):
            self._toggle_mode()
            return
        for index, rect in enumerate(self.tool_rects):
            if rect.collidepoint(pos):
                self.tool = index
                return
        for index, box in enumerate(self.player_boxes):
            if box.collidepoint(pos):
                if self.current_tool.codigo is None:
                    self.player_mask ^= 1 << index
                else:
                    self._say(
                        "Only player platforms choose players; the others are for everyone",
                        ERROR_COLOR,
                    )
                return
        for label, minus, plus, change in self.size_rows:
            if minus.collidepoint(pos):
                self._resize(change, -1, label)
                return
            if plus.collidepoint(pos):
                self._resize(change, 1, label)
                return
        if self.save_button.collidepoint(pos):
            if self._save():
                self._say("Saved")
        elif self.export_button.collidepoint(pos):
            self._export()
        elif self.back_button.collidepoint(pos):
            self._leave(dt)

    def shown_mask(self) -> int:
        """Os jogadores das caixas P1-P4: os escolhidos, ou todos se a
        ferramenta não for a plataforma de jogador."""
        return self.player_mask if self.current_tool.codigo is None else ALL_PLAYERS

    def draw(self) -> None:
        engine = self.engine
        desenhar_editor(engine.screen, engine.font, engine.debug_font, self)


def _cells_between(
    start: tuple[int, int], end: tuple[int, int]
) -> list[tuple[int, int]]:
    """Casas de start a end (inclusive), para um arrasto rápido não saltar casas."""
    (r0, c0), (r1, c1) = start, end
    steps = max(abs(r1 - r0), abs(c1 - c0))
    if steps == 0:
        return [end]
    cells = []
    for step in range(1, steps + 1):
        t = step / steps
        cell = (round(r0 + (r1 - r0) * t), round(c0 + (c1 - c0) * t))
        if not cells or cells[-1] != cell:
            cells.append(cell)
    return cells
