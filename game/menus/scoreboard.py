import pygame

from game.menus.estado import Estado
from game.rendering.desenho import desenhar_scoreboard


class ScoreboardState(Estado):
    def update(self, dt: float) -> None:
        engine = self.engine
        engine.rede.update_lobby()  # mantém a ligação viva
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                engine.running = False
            elif (event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN) or (
                event.type == pygame.CONTROLLERBUTTONDOWN
                and event.button == pygame.CONTROLLER_BUTTON_START
            ):
                engine.rede.restart()

        # Quando alguém volta ao lobby, o servidor passa a mandar "lobby".
        if not engine.rede.started:
            # Import aqui para evitar import circular (lobby -> jogo -> scoreboard).
            from game.menus.lobby import LobbyState

            engine.change_state(LobbyState(engine))

    def draw(self) -> None:
        engine = self.engine
        desenhar_scoreboard(
            engine.screen,
            engine.font,
            engine.rede.results or [],
            engine.rede.player_id,
        )
