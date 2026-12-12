import pygame

from game.input.command import (
    BackToRoomList,
    EnterOnlineGame,
    StartOnlineGame,
)
from game.input.input_handler import InputHandler
from game.menus.estado import Estado
from game.rendering.desenho import desenhar_lobby_online


class OnlineModeState(Estado):
    def __init__(self, engine) -> None:
        super().__init__(engine)
        engine.input_handler = InputHandler(
            [],
            engine,
            {
                "start_online": StartOnlineGame(engine),
                "enter_online_game": EnterOnlineGame(engine),
                "back_to_rooms": BackToRoomList(engine),
            },
        )

    def update(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        engine = self.engine
        for event in eventos:
            if event.type == pygame.QUIT:
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                engine.input_handler.execute("back_to_rooms", dt)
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
                    engine.input_handler.execute("back_to_rooms", dt)
                else:
                    engine.input_handler.execute("start_online", dt)
            elif event.type in (
                pygame.CONTROLLERDEVICEADDED,
                pygame.CONTROLLERDEVICEREMOVED,
            ):
                engine._refresh_controllers()
            if engine.state is not self:
                return

        if engine.rede is not None and engine.rede.started:
            engine.input_handler.execute("enter_online_game", dt)

    def draw(self) -> None:
        engine = self.engine
        if engine.rede is None:
            raise RuntimeError("Online mode has no network connection.")
        desenhar_lobby_online(
            engine.screen,
            engine.font,
            engine.rede.player_id,
            engine.rede.lobby_players,
            engine.rede.full,
            engine.start_button,
            engine.online_back_button,
            engine.rede.room or "",
            engine.rede.room_name,
            engine.rede.room_code,
            engine.rede.room_is_private,
            engine.rede.room_map_name,
            engine.rede.host_id,
            engine.rede.is_host,
            engine.rede.can_start,
        )
