import pygame

from game.core.controlos import ACOES
from game.input.command import BackToLobby
from game.input.input_handler import InputHandler
from game.menus.estado import Estado
from game.rendering.desenho import desenhar_controlos

CELL_WIDTH = 170
CELL_HEIGHT = 48
COLUMN_GAP = 190
ROW_TOP = 200


class ControlsState(Estado):
    """Teclas do jogador: clica-se numa e carrega-se na nova para a mudar."""

    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.a_mudar: str | None = None  # ação à espera de tecla
        self.mensagem: str | None = None
        engine.input_handler = InputHandler(
            engine,
            {"back_to_lobby": BackToLobby(engine)},
        )

    def _celulas(self) -> list[tuple[str, pygame.Rect]]:
        """Um botão por ação, numa linha centrada."""
        centro = self.engine.screen.get_width() // 2
        primeira_coluna = centro - COLUMN_GAP * (len(ACOES) - 1) // 2
        celulas = []
        for coluna, acao in enumerate(ACOES):
            rect = pygame.Rect(0, 0, CELL_WIDTH, CELL_HEIGHT)
            rect.midtop = (primeira_coluna + coluna * COLUMN_GAP, ROW_TOP)
            celulas.append((acao, rect))
        return celulas

    def _escolher_tecla(self, tecla: int) -> None:
        acao = self.a_mudar
        self.a_mudar = None
        if tecla == pygame.K_ESCAPE:
            return  # cancelado
        if tecla == pygame.K_r:
            self.mensagem = "R is used to restart the game"
            return
        self.engine.controlos.mudar(acao, tecla)
        self.engine.controlos.guardar()

    def _repor(self) -> None:
        self.a_mudar = None
        self.mensagem = None
        self.engine.controlos.repor()
        self.engine.controlos.guardar()

    def update(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        engine = self.engine
        for event in eventos:
            if event.type == pygame.QUIT:
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                if self.a_mudar is not None:
                    self._escolher_tecla(event.key)
                elif event.key == pygame.K_ESCAPE:
                    engine.input_handler.execute("back_to_lobby", dt)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if engine.room_list_back_button.collidepoint(event.pos):
                    engine.input_handler.execute("back_to_lobby", dt)
                elif engine.create_room_button.collidepoint(event.pos):
                    self._repor()
                else:
                    for acao, rect in self._celulas():
                        if rect.collidepoint(event.pos):
                            self.a_mudar = acao
                            self.mensagem = None
                            break
            if engine.state is not self:
                return

    def draw(self) -> None:
        engine = self.engine
        desenhar_controlos(
            engine.screen,
            engine.font,
            engine.controlos.teclas,
            self._celulas(),
            self.a_mudar,
            [
                (engine.create_room_button, "Reset"),
                (engine.room_list_back_button, "Back"),
            ],
            self.mensagem,
        )
