import pygame

from game.input.command import Quit, SelectLocalMap, SelectOnlineMode
from game.menus.estado import Estado
from game.rendering.desenho import desenhar_lobby_principal


class LobbyState(Estado):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.error_message: str | None = None
        self.quit_command = Quit(engine)
        self.online_command = SelectOnlineMode(engine)
        self.local_command = SelectLocalMap(engine)

    def update(self, dt: float) -> None:
        engine = self.engine
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit_command.execute(dt)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.quit_command.execute(dt)
                elif event.key in (pygame.K_o, pygame.K_1):
                    self.online_command.execute(dt)
                elif event.key in (pygame.K_l, pygame.K_2):
                    self.local_command.execute(dt)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if engine.online_button.collidepoint(event.pos):
                    self.online_command.execute(dt)
                elif engine.local_button.collidepoint(event.pos):
                    self.local_command.execute(dt)
            elif event.type in (
                pygame.CONTROLLERDEVICEADDED,
                pygame.CONTROLLERDEVICEREMOVED,
            ):
                engine._refresh_controllers()

    def draw(self) -> None:
        desenhar_lobby_principal(
            self.engine.screen,
            self.engine.font,
            self.engine.online_button,
            self.engine.local_button,
            self.error_message,
        )
