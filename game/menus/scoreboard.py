import pygame

from game.input.command import Quit, RestartOnlineGame, ReturnToOnlineMode
from game.menus.estado import Estado
from game.rendering.desenho import desenhar_scoreboard


class ScoreboardState(Estado):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.quit_command = Quit(engine)
        self.restart_command = RestartOnlineGame(engine)
        self.return_command = ReturnToOnlineMode(engine)

    def update(self, dt: float) -> None:
        engine = self.engine
        if engine.rede is None:
            raise RuntimeError("A classificação online não tem uma ligação ao servidor.")
        engine.rede.update_lobby()  # mantém a ligação viva
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                self.quit_command.execute(dt)
            elif (event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN) or (
                event.type == pygame.CONTROLLERBUTTONDOWN
                and event.button == pygame.CONTROLLER_BUTTON_START
            ):
                self.restart_command.execute(dt)

        # Quando alguém volta ao lobby, o servidor passa a mandar "lobby".
        if not engine.rede.started:
            self.return_command.execute(dt)

    def draw(self) -> None:
        engine = self.engine
        if engine.rede is None:
            raise RuntimeError("A classificação online não tem uma ligação ao servidor.")
        desenhar_scoreboard(
            engine.screen,
            engine.font,
            engine.rede.results or [],
            engine.rede.player_id,
        )
