import pygame

from game.input.command import BackToLobby, EnterOnlineGame, StartOnlineGame
from game.menus.estado import Estado
from game.rendering.desenho import desenhar_lobby_online


class OnlineModeState(Estado):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.start_command = StartOnlineGame(engine)
        self.enter_game_command = EnterOnlineGame(engine)
        self.back_command = BackToLobby(engine)

    def update(self, dt: float) -> None:
        engine = self.engine
        if engine.rede is None:
            raise RuntimeError("O lobby online não tem uma ligação ao servidor.")
        engine.rede.update_lobby()
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                self.back_command.execute(dt)
            elif (
                (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
                    and engine.start_button.collidepoint(event.pos)
                )
                or (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
                    and engine.online_back_button.collidepoint(event.pos)
                )
                or (event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN)
                or (
                    event.type == pygame.CONTROLLERBUTTONDOWN
                    and event.button == pygame.CONTROLLER_BUTTON_START
                )
            ):
                if (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and engine.online_back_button.collidepoint(event.pos)
                ):
                    self.back_command.execute(dt)
                else:
                    self.start_command.execute(dt)
            elif event.type in (
                pygame.CONTROLLERDEVICEADDED,
                pygame.CONTROLLERDEVICEREMOVED,
            ):
                engine._refresh_controllers()

        if engine.state is not self:
            return
        if engine.rede is not None and engine.rede.started:
            self.enter_game_command.execute(dt)

    def draw(self) -> None:
        engine = self.engine
        if engine.rede is None:
            raise RuntimeError("O lobby online não tem uma ligação ao servidor.")
        desenhar_lobby_online(
            engine.screen,
            engine.font,
            engine.rede.player_id,
            engine.rede.lobby_players,
            engine.rede.full,
            engine.start_button,
            engine.online_back_button,
        )
