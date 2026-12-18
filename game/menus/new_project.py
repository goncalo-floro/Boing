import pygame

from game.constantes import EDITOR_NEW_COLUMNS, EDITOR_NEW_ROWS, PROJECT_NAME_LENGTH
from game.core.projeto_mapa import MODES, ProjetoMapa, nome_projeto_aceita
from game.input.command import OpenMapEditor, OpenMapProjects
from game.input.input_handler import InputHandler
from game.menus.campo_texto import CampoTexto, Seletor, field_rects
from game.menus.estado import Estado
from game.rendering.desenho import desenhar_formulario


class NewProjectState(Estado):
    """Formulário de um projeto de mapa novo: nome e modo (competitivo/coop)."""

    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.name = CampoTexto("Project name", PROJECT_NAME_LENGTH, nome_projeto_aceita)
        self.mode = Seletor("Mode (left/right to change)", list(MODES))
        self.fields = [self.name, self.mode]
        self.field_rects = field_rects(engine.screen, len(self.fields))
        self.focus = 0
        self.error_message: str | None = None
        engine.input_handler = InputHandler(
            [],
            engine,
            {"back_to_projects": OpenMapProjects(engine)},
        )

    def update(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        engine = self.engine
        for event in eventos:
            if event.type == pygame.QUIT:
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    engine.input_handler.execute("back_to_projects", dt)
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self._try_create(dt)
                elif event.key in (pygame.K_TAB, pygame.K_DOWN, pygame.K_UP):
                    step = -1 if event.key == pygame.K_UP else 1
                    self.focus = (self.focus + step) % len(self.fields)
                elif self.fields[self.focus].handle_key(event):
                    self.error_message = None
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if engine.form_confirm_button.collidepoint(event.pos):
                    self._try_create(dt)
                elif engine.form_back_button.collidepoint(event.pos):
                    engine.input_handler.execute("back_to_projects", dt)
                else:
                    for index, rect in enumerate(self.field_rects):
                        if rect.collidepoint(event.pos):
                            self.focus = index
                            self.fields[index].click()
            if engine.state is not self:
                return

    def draw(self) -> None:
        engine = self.engine
        desenhar_formulario(
            engine.screen,
            engine.font,
            "New map project",
            [
                (field.label, field.display(index == self.focus), rect, index == self.focus)
                for index, (field, rect) in enumerate(zip(self.fields, self.field_rects))
            ],
            self.error_message,
            (engine.form_confirm_button, "Create"),
            (engine.form_back_button, "Back"),
            "Tab: next field  |  Enter: create  |  Esc: back",
        )

    def _try_create(self, dt: float) -> None:
        name = self.name.text.strip()
        if not name:
            self.error_message = "Give the project a name"
            self.focus = 0
            return
        projeto = ProjetoMapa.novo(name, self.mode.text, EDITOR_NEW_COLUMNS, EDITOR_NEW_ROWS)
        # Windows não distingue maiúsculas de minúsculas nos nomes de ficheiros.
        if projeto.caminho.exists():
            self.error_message = "A project with that name already exists"
            self.focus = 0
            return
        try:
            projeto.guardar()
        except OSError as error:
            self.error_message = f"Could not save: {error}"
            return
        OpenMapEditor(self.engine, projeto).execute(dt)
