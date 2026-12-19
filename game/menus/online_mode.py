import pygame

from game.input.command import (
    BackToRoomList,
    EnterOnlineGame,
    StartOnlineGame,
)
from game.menus.estado import Estado
from game.rendering.desenho import desenhar_lobby_online


class OnlineModeState(Estado):
    def __init__(self, engine) -> None:
        super().__init__(
            engine,
            {
                "start_online": StartOnlineGame(engine),
                "enter_online_game": EnterOnlineGame(engine),
                "back_to_rooms": BackToRoomList(engine),
            },
        )

    def on_event(self, event: pygame.event.Event, dt: float) -> None:
        engine = self.engine
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.input_handler.execute("back_to_rooms", dt)
            elif event.key == pygame.K_RETURN:
                self.input_handler.execute("start_online", dt)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if engine.online_back_button.collidepoint(event.pos):
                self.input_handler.execute("back_to_rooms", dt)
            elif engine.start_button.collidepoint(event.pos):
                self.input_handler.execute("start_online", dt)
        elif event.type == pygame.CONTROLLERBUTTONDOWN:
            if event.button == pygame.CONTROLLER_BUTTON_START:
                self.input_handler.execute("start_online", dt)

    def on_update(self, dt: float) -> None:
        engine = self.engine
        if engine.rede.started:
            self.input_handler.execute("enter_online_game", dt)

    def draw(self) -> None:
        engine = self.engine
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
