import pygame

from game.core.moedas import carregar_moedas
from game.input.command import (
    OpenControls,
    OpenMapProjects,
    SelectLocalMap,
    SelectOnlineMode,
)
from game.menus.estado import Estado
from game.rendering.desenho import desenhar_lobby_principal


class LobbyState(Estado):
    def __init__(self, engine) -> None:
        super().__init__(
            engine,
            {
                "online": SelectOnlineMode(engine),
                "local": SelectLocalMap(engine),
                "map_editor": OpenMapProjects(engine),
                "controls": OpenControls(engine),
            },
        )
        self.error_message: str | None = None
        self.coins = carregar_moedas()

    def on_event(self, event: pygame.event.Event, dt: float) -> None:
        engine = self.engine
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.input_handler.execute("quit", dt)
            elif event.key in (pygame.K_o, pygame.K_1):
                self.input_handler.execute("online", dt)
            elif event.key in (pygame.K_l, pygame.K_2):
                self.input_handler.execute("local", dt)
            elif event.key in (pygame.K_e, pygame.K_3):
                self.input_handler.execute("map_editor", dt)
            elif event.key in (pygame.K_c, pygame.K_4):
                self.input_handler.execute("controls", dt)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if engine.online_button.collidepoint(event.pos):
                self.input_handler.execute("online", dt)
            elif engine.local_button.collidepoint(event.pos):
                self.input_handler.execute("local", dt)
            elif engine.map_editor_button.collidepoint(event.pos):
                self.input_handler.execute("map_editor", dt)
            elif engine.controls_button.collidepoint(event.pos):
                self.input_handler.execute("controls", dt)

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
