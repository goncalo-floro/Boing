import pygame

from game.input.command import BackToLobby, RetryLocalGame
from game.input.input_handler import InputHandler
from game.menus.estado import Estado
from game.rendering.desenho import draw_local_result


class LocalResultState(Estado):
    def __init__(self, engine, tempo: float, won: bool) -> None:
        super().__init__(engine)
        self.tempo = tempo
        self.won = won
        engine.input_handler = InputHandler(
            [],
            engine,
            {
                "retry_local": RetryLocalGame(engine),
                "back_to_lobby": BackToLobby(engine),
            },
        )

    def update(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        engine = self.engine
        for event in eventos:
            if event.type == pygame.QUIT:
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r or event.key == pygame.K_RETURN:
                    engine.input_handler.execute("retry_local", dt)
                elif event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    engine.input_handler.execute("back_to_lobby", dt)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if engine.retry_button.collidepoint(event.pos):
                    engine.input_handler.execute("retry_local", dt)
                elif engine.back_button.collidepoint(event.pos):
                    engine.input_handler.execute("back_to_lobby", dt)
            elif event.type == pygame.CONTROLLERBUTTONDOWN:
                if event.button == pygame.CONTROLLER_BUTTON_START:
                    engine.input_handler.execute("retry_local", dt)
                elif event.button == pygame.CONTROLLER_BUTTON_B:
                    engine.input_handler.execute("back_to_lobby", dt)
            if engine.state is not self:
                return

    def draw(self) -> None:
        draw_local_result(
            self.engine.screen,
            self.engine.font,
            self.tempo,
            self.won,
            self.engine.retry_button,
            self.engine.back_button,
        )
