from dataclasses import dataclass

import pygame

from game.constantes import (
    BOUNCY_PLATFORM_CODE,
    EDITOR_CELL_HEIGHT,
    EDITOR_CELL_WIDTH,
    EDITOR_PANEL_WIDTH,
    EDITOR_SCROLL_MARGIN,
    EDITOR_SCROLL_SPEED,
    EDITOR_STATUS_BAR,
    EDITOR_TOP_BAR,
    EDITOR_UNDO_LIMIT,
    EDITOR_ZOOMS,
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
from game.input.editor_commands import CommandHistory, PaintCell, ResizeMap, Stroke
from game.input.input_handler import InputHandler
from game.menus.estado import Estado
from game.rendering.editor import desenhar_editor
from game.rendering.janela import rato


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
    - Modo Place: botão esquerdo pinta, direito apaga, do meio copia a casa.
      Modo Move (ou Espaço premido): arrastar move a vista.
    - Zoom (Ctrl + roda, ou botões -/+) para ver mapas grandes inteiros.
    - As regras são as mesmas que o jogo aplica ao abrir um mapa, e só se
      exporta para maps/ um mapa que as cumpra.
    """

    def __init__(self, engine, projeto: ProjetoMapa) -> None:
        super().__init__(engine)
        self.projeto = projeto
        self.view = 0  # índice do jogador da vista (0-3)
        self.tool = 0
        self.player_mask = 1
        self.move_mode = False  # False: Place (pintar); True: Move (arrastar a vista)
        self.dragging = False
        self._cursor = pygame.SYSTEM_CURSOR_ARROW
        self.zoom = EDITOR_ZOOMS.index(1.0)
        self.scroll_x = 0.0
        self.scroll_y = float("inf")  # começa em baixo, onde está a partida
        self.history = CommandHistory(EDITOR_UNDO_LIMIT)
        self.stroke: Stroke | None = None  # traço a ser pintado/apagado
        self.stroke_button: int | None = None  # botão do rato que o começou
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

    def exit(self) -> None:
        _set_cursor(pygame.SYSTEM_CURSOR_ARROW)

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
        self.view_tabs = [pygame.Rect(8 + i * 48, 7, 44, 30) for i in range(MAX_PLAYERS)]
        self.mode_button = pygame.Rect(204, 7, 118, 30)
        self.place_button = pygame.Rect(334, 7, 64, 30)
        self.move_button = pygame.Rect(402, 7, 64, 30)
        self.zoom_out_button = pygame.Rect(478, 7, 26, 30)
        self.zoom_in_button = pygame.Rect(556, 7, 26, 30)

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
    def cell_w(self) -> int:
        return round(EDITOR_CELL_WIDTH * EDITOR_ZOOMS[self.zoom])

    @property
    def cell_h(self) -> int:
        return round(EDITOR_CELL_HEIGHT * EDITOR_ZOOMS[self.zoom])

    @property
    def zoom_factor(self) -> float:
        return EDITOR_ZOOMS[self.zoom]

    @property
    def map_size(self) -> tuple[int, int]:
        return (
            self.projeto.colunas * self.cell_w,
            self.projeto.linhas * self.cell_h,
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
            x + coluna * self.cell_w,
            y + linha * self.cell_h,
            self.cell_w,
            self.cell_h,
        )

    def cell_at(self, pos: tuple[int, int]) -> tuple[int, int] | None:
        if not self.grid_area.collidepoint(pos):
            return None
        x, y = self.map_origin
        coluna = (pos[0] - x) // self.cell_w
        linha = (pos[1] - y) // self.cell_h
        if 0 <= linha < self.projeto.linhas and 0 <= coluna < self.projeto.colunas:
            return linha, coluna
        return None

    def _clamp_scroll(self) -> None:
        # Com margem à volta, para as casas da borda não ficarem coladas ao painel.
        map_w, map_h = self.map_size
        margin = EDITOR_SCROLL_MARGIN
        self.scroll_x = min(
            max(self.scroll_x, -margin), max(0, map_w - self.grid_area.width + margin)
        )
        self.scroll_y = min(
            max(self.scroll_y, -margin), max(0, map_h - self.grid_area.height + margin)
        )

    def _set_zoom(self, step: int, anchor: tuple[int, int] | None = None) -> None:
        """Muda o zoom mantendo o ponto `anchor` (o rato) no mesmo sítio."""
        new = min(max(self.zoom + step, 0), len(EDITOR_ZOOMS) - 1)
        if new == self.zoom:
            return
        if anchor is None or not self.grid_area.collidepoint(anchor):
            anchor = self.grid_area.center
        origin_x, origin_y = self.map_origin
        cells_x = (anchor[0] - origin_x) / self.cell_w
        cells_y = (anchor[1] - origin_y) / self.cell_h
        self.zoom = new
        self.scroll_x = self.grid_area.x - (anchor[0] - cells_x * self.cell_w)
        self.scroll_y = self.grid_area.y - (anchor[1] - cells_y * self.cell_h)
        self._clamp_scroll()

    @property
    def moving_view(self) -> bool:
        """Modo Move ligado, ou Espaço premido (atalho temporário)."""
        return self.move_mode or bool(pygame.key.get_pressed()[pygame.K_SPACE])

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
        self.leave_unsaved = False

    def _say(self, text: str, color: tuple[int, int, int] = OK_COLOR) -> None:
        self.message = (text, color, MESSAGE_SECONDS)

    def _undo(self) -> None:
        self._step_history(self.history.undo, "Nothing to undo")

    def _redo(self) -> None:
        self._step_history(self.history.redo, "Nothing to redo")

    def _step_history(self, step, nothing: str) -> None:
        linhas_antes = self.projeto.linhas
        if not step():
            self._say(nothing, ERROR_COLOR)
            return
        # Linhas acrescentadas/tiradas em cima: a vista não salta.
        self.scroll_y += (self.projeto.linhas - linhas_antes) * self.cell_h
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
            if self.stroke.paint(PaintCell(self.projeto, linha, coluna, code)):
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
        if not self.history.execute(ResizeMap(self.projeto, change, delta)):
            self._say(f"{label} can't go further", ERROR_COLOR)
            return
        if label == "Rows":
            self.scroll_y += delta * self.cell_h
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
        self._say(f"Exported to maps/{self.projeto.nome}.csv - play it in Local/Online mode")

    def _leave(self, dt: float) -> None:
        # Não guarda sozinho: com alterações por guardar avisa, e só sai
        # (perdendo-as) se carregar Back outra vez.
        if not self.dirty or self.leave_unsaved:
            self.engine.input_handler.execute("back_to_projects", dt)
            return
        self.leave_unsaved = True
        self._say("Unsaved changes! Back again to leave without saving", ERROR_COLOR)

    # --- Ciclo --------------------------------------------------------------

    def update(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        engine = self.engine
        for event in eventos:
            if event.type == pygame.QUIT:
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                self._key(event, dt)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self._mouse_down(event, dt)
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button in (1, 3):
                    self.dragging = False
                if self.stroke is not None and event.button == self.stroke_button:
                    if self.stroke.commands:
                        self.history.add(self.stroke)
                    self.stroke = None
                    self.last_cell = None
            elif event.type == pygame.MOUSEMOTION and self.dragging:
                self.scroll_x -= event.rel[0]
                self.scroll_y -= event.rel[1]
                self._clamp_scroll()
            elif event.type == pygame.MOUSEMOTION and self.stroke is not None:
                cell = self.cell_at(event.pos)
                if cell is not None:
                    self._paint(cell, self.stroke_button)
                else:
                    self.last_cell = None
            elif event.type == pygame.MOUSEWHEEL:
                mouse = rato()
                if pygame.key.get_mods() & pygame.KMOD_CTRL:
                    self._set_zoom(1 if event.y > 0 else -1, mouse)
                elif self.grid_area.collidepoint(mouse):
                    horizontal = pygame.key.get_mods() & pygame.KMOD_SHIFT
                    dx = event.x * self.cell_w
                    dy = -event.y * self.cell_h
                    if horizontal:
                        dx, dy = -event.y * self.cell_w, 0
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

        # Cursor de "mover" por cima do mapa no modo Move.
        over_grid = self.grid_area.collidepoint(rato())
        cursor = (
            pygame.SYSTEM_CURSOR_SIZEALL
            if self.moving_view and over_grid
            else pygame.SYSTEM_CURSOR_ARROW
        )
        if cursor != self._cursor:
            self._cursor = cursor
            _set_cursor(cursor)

        if self.message is not None:
            text, color, left = self.message
            left -= dt
            self.message = (text, color, left) if left > 0 else None

    def _key(self, event: pygame.event.Event, dt: float) -> None:
        ctrl = event.mod & pygame.KMOD_CTRL
        if event.key == pygame.K_ESCAPE:
            self._leave(dt)
        elif ctrl and event.key in (pygame.K_z, pygame.K_y):
            if self.stroke is None:
                if event.key == pygame.K_y or event.mod & pygame.KMOD_SHIFT:
                    self._redo()
                else:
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
        elif event.key == pygame.K_TAB:
            self.move_mode = not self.move_mode
        elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self._set_zoom(-1)
        elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
            self._set_zoom(1)

    def _mouse_down(self, event: pygame.event.Event, dt: float) -> None:
        if event.button not in (1, 2, 3) or self.stroke is not None or self.dragging:
            return
        pos = event.pos
        if self.grid_area.collidepoint(pos) and event.button != 2 and self.moving_view:
            self.dragging = True
            return
        cell = self.cell_at(pos)
        if cell is not None:
            if event.button == 2:
                self._pick(cell)
                return
            self.stroke = Stroke()
            self.stroke_button = event.button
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
        if self.place_button.collidepoint(pos) or self.move_button.collidepoint(pos):
            self.move_mode = self.move_button.collidepoint(pos)
            return
        if self.zoom_out_button.collidepoint(pos) or self.zoom_in_button.collidepoint(pos):
            self._set_zoom(1 if self.zoom_in_button.collidepoint(pos) else -1)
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


def _set_cursor(cursor: int) -> None:
    # Sem janela a sério (ex.: testes com o driver "dummy") não há cursor.
    try:
        pygame.mouse.set_cursor(cursor)
    except pygame.error:
        pass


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
