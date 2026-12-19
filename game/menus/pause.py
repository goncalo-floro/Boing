import pygame

from game.input.command import BackToLobby, ResumeGame
from game.menus.estado import Estado
from game.rendering.desenho import desenhar_pausa


class PauseState(Estado):
    """Menu empilhado por cima do PlayingState.

    Local: congela o jogo. Online: o jogo continua a correr por baixo
    (os outros jogadores não param) e só aparece o menu de saída.
    """

    def __init__(self, engine) -> None:
        super().__init__(
            engine,
            {
                "resume": ResumeGame(engine),
                "back_to_lobby": BackToLobby(engine),
            },
        )
        self.frozen = not engine.rede.online
        self.buttons = (
            (engine.pause_resume_button, "resume"),
            (engine.pause_lobby_button, "back_to_lobby"),
            (engine.pause_quit_button, "quit"),
        )

    def on_event(self, event: pygame.event.Event, dt: float) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.input_handler.execute("resume", dt)
        elif (
            event.type == pygame.CONTROLLERBUTTONDOWN
            and event.button == pygame.CONTROLLER_BUTTON_START
        ):
            self.input_handler.execute("resume", dt)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button, action in self.buttons:
                if button.collidepoint(event.pos):
                    self.input_handler.execute(action, dt)
                    break

    def on_update(self, dt: float) -> None:
        if not self.frozen:
            self.engine.states[-2].simulate(dt)

    def draw(self) -> None:
        # Desenha o jogo por baixo (sem a contagem, que ficava atrás dos
        # botões) e o menu por cima.
        engine = self.engine
        engine._draw(engine.states[-2].tempo, show_countdown=False)
        desenhar_pausa(
            engine.screen,
            engine.font,
            self.frozen,
            engine.pause_resume_button,
            engine.pause_lobby_button,
            engine.pause_quit_button,
        )
