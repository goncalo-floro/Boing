import pygame

from game.input.command import BackToLobby, Quit, ResumeGame
from game.input.input_handler import InputHandler
from game.menus.estado import Estado
from game.rendering.desenho import desenhar_pausa


class PauseState(Estado):
    """Menu empilhado por cima do PlayingState.

    Local: congela o jogo. Online: o jogo continua a correr por baixo
    (os outros jogadores não param) e só aparece o menu de saída.
    """

    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.frozen = not engine.rede.online
        # Handler próprio: o do PlayingState fica intacto para quando retomar.
        self.input_handler = InputHandler(
            [],
            engine,
            {
                "resume": ResumeGame(engine),
                "back_to_lobby": BackToLobby(engine),
                "quit": Quit(engine),
            },
        )
        self.buttons = (
            (engine.pause_resume_button, "resume"),
            (engine.pause_lobby_button, "back_to_lobby"),
            (engine.pause_quit_button, "quit"),
        )

    def update(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        for event in eventos:
            if event.type == pygame.QUIT:
                self.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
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
            if self.engine.state is not self:
                return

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
