import pygame

from game.menus.estado import Estado
from game.menus.jogo import PlayingState
from game.rendering.desenho import desenhar_lobby


class LobbyState(Estado):
    def update(self, dt: float) -> None:
        engine = self.engine
        engine.rede.update_lobby()
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                engine.running = False
            elif (
                (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
                    and engine.start_button.collidepoint(event.pos)
                )
                or (event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN)
                or (
                    event.type == pygame.CONTROLLERBUTTONDOWN
                    and event.button == pygame.CONTROLLER_BUTTON_START
                )
            ):
                engine.rede.start()
            elif event.type in (
                pygame.CONTROLLERDEVICEADDED,
                pygame.CONTROLLERDEVICEREMOVED,
            ):
                engine._refresh_controllers()

        # O servidor começa a mandar posições quando alguém carrega em START.
        if engine.rede.started:
            engine.change_state(PlayingState(engine))

    def draw(self) -> None:
        engine = self.engine
        desenhar_lobby(
            engine.screen,
            engine.font,
            engine.rede.player_id,
            engine.rede.lobby_players,
            engine.rede.full,
            engine.start_button,
        )
