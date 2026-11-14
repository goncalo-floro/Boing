import pygame

from game.input.command import BackToLobby, RestartOnlineGame, ReturnToOnlineMode
from game.input.input_handler import InputHandler
from game.menus.estado import Estado
from game.rendering.desenho import desenhar_scoreboard


class ScoreboardState(Estado):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        engine.input_handler = InputHandler(
            [],
            engine,
            {
                "restart_online": RestartOnlineGame(engine),
                "return_online": ReturnToOnlineMode(engine),
                "back_to_lobby": BackToLobby(engine),
            },
        )

    def update(self, dt: float) -> None:
        engine = self.engine
        if engine.rede is None:
            raise RuntimeError("Online scoreboard has no server connection.")
        engine.rede.update_lobby()  # mantém a ligação viva
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    engine.input_handler.execute("back_to_lobby", dt)
                elif event.key == pygame.K_RETURN:
                    engine.input_handler.execute("restart_online", dt)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if engine.scoreboard_retry_button.collidepoint(event.pos):
                    engine.input_handler.execute("restart_online", dt)
                elif engine.scoreboard_back_button.collidepoint(event.pos):
                    engine.input_handler.execute("back_to_lobby", dt)
            elif event.type == pygame.CONTROLLERBUTTONDOWN:
                if event.button == pygame.CONTROLLER_BUTTON_START:
                    engine.input_handler.execute("restart_online", dt)
                elif event.button == pygame.CONTROLLER_BUTTON_B:
                    engine.input_handler.execute("back_to_lobby", dt)

            if engine.state is not self:
                return

        # Quando alguém volta ao lobby, o servidor passa a mandar "lobby".
        if engine.rede is not None and not engine.rede.started:
            engine.input_handler.execute("return_online", dt)

    def draw(self) -> None:
        engine = self.engine
        if engine.rede is None:
            raise RuntimeError("Online scoreboard has no server connection.")
        desenhar_scoreboard(
            engine.screen,
            engine.font,
            engine.rede.results or [],
            engine.rede.player_id,
            engine.jogo.map_mode,
            engine.scoreboard_retry_button,
            engine.scoreboard_back_button,
        )
