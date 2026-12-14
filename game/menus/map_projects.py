from pathlib import Path

import pygame

from game.constantes import (
    MAX_VISIBLE_PROJECTS,
    ROOM_ROW_GAP,
    ROOM_ROW_HEIGHT,
    ROOM_ROW_TOP,
    ROOM_ROW_WIDTH,
)
from game.core.projeto_mapa import ProjetoMapa, listar_projetos
from game.input.command import BackToLobby, NewMapProject, OpenMapEditor
from game.input.input_handler import InputHandler
from game.menus.estado import Estado
from game.rendering.editor import desenhar_lista_projetos


class MapProjectsState(Estado):
    """Lista dos projetos de mapas deste computador: abrir um ou criar outro."""

    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.projects: list[Path] = listar_projetos()
        self.scroll = 0
        self.error_message: str | None = None
        engine.input_handler = InputHandler(
            [],
            engine,
            {
                "new_project": NewMapProject(engine),
                "back_to_lobby": BackToLobby(engine),
            },
        )

    def _visible(self) -> list[tuple[int, Path, pygame.Rect]]:
        visible = self.projects[self.scroll : self.scroll + MAX_VISIBLE_PROJECTS]
        rows = []
        for offset, path in enumerate(visible):
            rect = pygame.Rect(0, 0, ROOM_ROW_WIDTH, ROOM_ROW_HEIGHT)
            rect.midtop = (
                self.engine.screen.get_width() // 2,
                ROOM_ROW_TOP - 30 + offset * (ROOM_ROW_HEIGHT + ROOM_ROW_GAP),
            )
            rows.append((self.scroll + offset, path, rect))
        return rows

    def _scroll(self, step: int) -> None:
        max_scroll = max(0, len(self.projects) - MAX_VISIBLE_PROJECTS)
        self.scroll = min(max(self.scroll + step, 0), max_scroll)

    def _open(self, index: int, dt: float) -> None:
        if not 0 <= index < len(self.projects):
            return
        try:
            projeto = ProjetoMapa.carregar(self.projects[index])
        except (OSError, ValueError) as error:
            self.error_message = f"Could not open project: {error}"
            return
        OpenMapEditor(self.engine, projeto).execute(dt)

    def update(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        engine = self.engine
        for event in eventos:
            if event.type == pygame.QUIT:
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    engine.input_handler.execute("back_to_lobby", dt)
                elif event.key == pygame.K_n:
                    engine.input_handler.execute("new_project", dt)
                elif event.key in (pygame.K_UP, pygame.K_DOWN):
                    self._scroll(-1 if event.key == pygame.K_UP else 1)
                elif pygame.K_1 <= event.key < pygame.K_1 + MAX_VISIBLE_PROJECTS:
                    self._open(self.scroll + event.key - pygame.K_1, dt)
            elif event.type == pygame.MOUSEWHEEL:
                self._scroll(-event.y)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if engine.create_room_button.collidepoint(event.pos):
                    engine.input_handler.execute("new_project", dt)
                elif engine.room_list_back_button.collidepoint(event.pos):
                    engine.input_handler.execute("back_to_lobby", dt)
                else:
                    for index, _, rect in self._visible():
                        if rect.collidepoint(event.pos):
                            self._open(index, dt)
                            break
            if engine.state is not self:
                return

    def draw(self) -> None:
        engine = self.engine
        desenhar_lista_projetos(
            engine.screen,
            engine.font,
            [(index, path.stem, rect) for index, path, rect in self._visible()],
            len(self.projects),
            [
                (engine.create_room_button, "New project"),
                (engine.room_list_back_button, "Back"),
            ],
            self.error_message,
        )
