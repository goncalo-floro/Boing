import pygame

from game.input.command import BackToLobby, Quit, RetryLocalGame
from game.menus.estado import Estado
from game.rendering.desenho import desenhar_resultado_local


class LocalResultState(Estado):
    def __init__(self, engine, tempo: float, won: bool) -> None:
        super().__init__(engine)
        self.tempo = tempo
        self.won = won
        self.quit_command = Quit(engine)
        self.retry_command = RetryLocalGame(engine)
        self.back_command = BackToLobby(engine)

    def update(self, dt: float) -> None:
        engine = self.engine
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit_command.execute(dt)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r or event.key == pygame.K_RETURN:
                    self.retry_command.execute(dt)
                elif event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    self.back_command.execute(dt)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if engine.retry_button.collidepoint(event.pos):
                    self.retry_command.execute(dt)
                elif engine.back_button.collidepoint(event.pos):
                    self.back_command.execute(dt)
            elif event.type == pygame.CONTROLLERBUTTONDOWN:
                if event.button == pygame.CONTROLLER_BUTTON_START:
                    self.retry_command.execute(dt)
                elif event.button == pygame.CONTROLLER_BUTTON_B:
                    self.back_command.execute(dt)

    def draw(self) -> None:
        desenhar_resultado_local(
            self.engine.screen,
            self.engine.font,
            self.tempo,
            self.won,
            self.engine.retry_button,
            self.engine.back_button,
        )
