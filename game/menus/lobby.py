import pygame

from game.core.moedas import carregar_moedas
from game.input.command import (
    OpenControls,
    OpenMapProjects,
    SelectLocalMap,
    SelectOnlineMode,
)
from game.input.input_handler import InputHandler
from game.menus.estado import Estado
from game.rendering.desenho import desenhar_lobby_principal


class LobbyState(Estado):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.error_message: str | None = None
        self.coins = carregar_moedas()
        engine.input_handler = InputHandler(
            [],
            engine,
            {
                "online": SelectOnlineMode(engine),
                "local": SelectLocalMap(engine),
                "map_editor": OpenMapProjects(engine),
                "controls": OpenControls(engine),
            },
        )

    def update(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        engine = self.engine
        for event in eventos:
            if event.type == pygame.QUIT:
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    engine.input_handler.execute("quit", dt)
                elif event.key in (pygame.K_o, pygame.K_1):
                    engine.input_handler.execute("online", dt)
                elif event.key in (pygame.K_l, pygame.K_2):
                    engine.input_handler.execute("local", dt)
                elif event.key in (pygame.K_e, pygame.K_3):
                    engine.input_handler.execute("map_editor", dt)
                elif event.key in (pygame.K_c, pygame.K_4):
                    engine.input_handler.execute("controls", dt)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if engine.online_button.collidepoint(event.pos):
                    engine.input_handler.execute("online", dt)
                elif engine.local_button.collidepoint(event.pos):
                    engine.input_handler.execute("local", dt)
                elif engine.map_editor_button.collidepoint(event.pos):
                    engine.input_handler.execute("map_editor", dt)
                elif engine.controls_button.collidepoint(event.pos):
                    engine.input_handler.execute("controls", dt)
            if engine.state is not self:
                return

    def draw(self) -> None:
        desenhar_lobby_principal(
            self.engine.screen,
            self.engine.font,
            self.engine.online_button,
            self.engine.local_button,
            self.engine.map_editor_button,
            self.engine.controls_button,
            self.error_message,
            self.coins,
        )
