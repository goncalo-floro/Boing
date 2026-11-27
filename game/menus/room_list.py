import pygame

from game.input.command import BackToLobby, CreateRoom, EnterRoomCode, JoinRoom
from game.input.input_handler import InputHandler
from game.menus.estado import Estado
from game.rede import Sala
from game.rede.partida import MAX_PLAYERS
from game.rendering.desenho import desenhar_lista_salas


MAX_VISIBLE_ROOMS = 4
ROOM_ROW_TOP = 140
ROOM_ROW_HEIGHT = 48
ROOM_ROW_GAP = 10
ROOM_ROW_WIDTH = 420


def can_join(sala: Sala) -> bool:
    return not sala.playing and sala.players < MAX_PLAYERS


class RoomListState(Estado):
    """Menu online: mostra as salas públicas da rede e deixa criar ou entrar."""

    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.rooms: list[Sala] = []
        self.room_rects: list[pygame.Rect] = []
        engine.input_handler = InputHandler(
            [],
            engine,
            {
                "create_public": CreateRoom(engine, public=True),
                "create_private": CreateRoom(engine, public=False),
                "enter_code": EnterRoomCode(engine),
                "back_to_lobby": BackToLobby(engine),
            },
        )
        self.buttons = {
            "create_public": engine.create_public_button,
            "create_private": engine.create_private_button,
            "enter_code": engine.enter_code_button,
            "back_to_lobby": engine.room_list_back_button,
        }

    def update(self, dt: float) -> None:
        engine = self.engine
        if engine.rede is None:
            raise RuntimeError("Room list has no network connection.")
        self.rooms = engine.rede.room_list()[:MAX_VISIBLE_ROOMS]
        self.room_rects = [self._row_rect(i) for i in range(len(self.rooms))]

        keys = {
            pygame.K_ESCAPE: "back_to_lobby",
            pygame.K_c: "create_public",
            pygame.K_p: "create_private",
            pygame.K_e: "enter_code",
        }
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                if event.key in keys:
                    engine.input_handler.execute(keys[event.key], dt)
                elif pygame.K_1 <= event.key <= pygame.K_9:
                    self._join(event.key - pygame.K_1, dt)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for action, button in self.buttons.items():
                    if button.collidepoint(event.pos):
                        engine.input_handler.execute(action, dt)
                        break
                else:
                    for index, rect in enumerate(self.room_rects):
                        if rect.collidepoint(event.pos):
                            self._join(index, dt)
            elif event.type in (
                pygame.CONTROLLERDEVICEADDED,
                pygame.CONTROLLERDEVICEREMOVED,
            ):
                engine._refresh_controllers()
            if engine.state is not self:
                return

    def draw(self) -> None:
        engine = self.engine
        desenhar_lista_salas(
            engine.screen,
            engine.font,
            [(sala, rect, can_join(sala)) for sala, rect in zip(self.rooms, self.room_rects)],
            [
                (engine.create_public_button, "Create public"),
                (engine.create_private_button, "Create private"),
                (engine.enter_code_button, "Enter code"),
                (engine.room_list_back_button, "Back to lobby"),
            ],
        )

    def _join(self, index: int, dt: float) -> None:
        if index < len(self.rooms) and can_join(self.rooms[index]):
            JoinRoom(self.engine, self.rooms[index].code, public=True).execute(dt)

    def _row_rect(self, index: int) -> pygame.Rect:
        rect = pygame.Rect(0, 0, ROOM_ROW_WIDTH, ROOM_ROW_HEIGHT)
        rect.midtop = (
            self.engine.screen.get_width() // 2,
            ROOM_ROW_TOP + index * (ROOM_ROW_HEIGHT + ROOM_ROW_GAP),
        )
        return rect
