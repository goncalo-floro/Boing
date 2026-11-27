import pygame

from game.core.mapa import MapaDisponivel, encontrar_mapa, mapas_disponiveis
from game.input.command import AskRoomCode, BackToLobby, CreateRoom, JoinRoom
from game.input.input_handler import InputHandler
from game.menus.estado import Estado
from game.rede import Sala
from game.rede.partida import MAX_PLAYERS
from game.rendering.desenho import desenhar_lista_salas


MAX_VISIBLE_ROOMS = 5
ROOM_ROW_TOP = 140
ROOM_ROW_HEIGHT = 48
ROOM_ROW_GAP = 10
ROOM_ROW_WIDTH = 600


def can_join(sala: Sala) -> bool:
    return not sala.playing and sala.players < MAX_PLAYERS


def local_map(maps: list[MapaDisponivel], sala: Sala) -> MapaDisponivel | None:
    """O nosso ficheiro do mapa da sala (mesmo nome e conteúdo), se o tivermos."""
    return encontrar_mapa(maps, sala.map_name, sala.map_signature)


class RoomListState(Estado):
    """Menu online: mostra as salas da rede e deixa criar ou entrar numa.

    Sala pública: entra-se logo. Sala privada: pede-se o código primeiro.
    Só se entra em salas cujo mapa também temos na pasta maps/.
    """

    def __init__(self, engine) -> None:
        super().__init__(engine)
        # Lê-se a pasta uma vez ao abrir o menu, não em cada frame.
        self.maps = mapas_disponiveis()
        self.rooms: list[Sala] = []
        self.room_rects: list[pygame.Rect] = []
        engine.input_handler = InputHandler(
            [],
            engine,
            {
                "create_room": CreateRoom(engine),
                "back_to_lobby": BackToLobby(engine),
            },
        )

    def update(self, dt: float) -> None:
        engine = self.engine
        if engine.rede is None:
            raise RuntimeError("Room list has no network connection.")
        self.rooms = engine.rede.room_list()[:MAX_VISIBLE_ROOMS]
        self.room_rects = [self._row_rect(i) for i in range(len(self.rooms))]

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    engine.input_handler.execute("back_to_lobby", dt)
                elif event.key == pygame.K_c:
                    engine.input_handler.execute("create_room", dt)
                elif pygame.K_1 <= event.key <= pygame.K_9:
                    self._join(event.key - pygame.K_1, dt)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if engine.create_room_button.collidepoint(event.pos):
                    engine.input_handler.execute("create_room", dt)
                elif engine.room_list_back_button.collidepoint(event.pos):
                    engine.input_handler.execute("back_to_lobby", dt)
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
            [
                (sala, rect, self._joinable(sala), local_map(self.maps, sala) is not None)
                for sala, rect in zip(self.rooms, self.room_rects)
            ],
            [
                (engine.create_room_button, "Create room"),
                (engine.room_list_back_button, "Back to lobby"),
            ],
        )

    def _joinable(self, sala: Sala) -> bool:
        return can_join(sala) and local_map(self.maps, sala) is not None

    def _join(self, index: int, dt: float) -> None:
        if index >= len(self.rooms) or not self._joinable(self.rooms[index]):
            return
        sala = self.rooms[index]
        mapa = local_map(self.maps, sala)
        if mapa is None:
            return
        if sala.private:
            AskRoomCode(self.engine, sala, mapa).execute(dt)
        else:
            JoinRoom(self.engine, sala.room_id, sala.name, "", mapa).execute(dt)

    def _row_rect(self, index: int) -> pygame.Rect:
        rect = pygame.Rect(0, 0, ROOM_ROW_WIDTH, ROOM_ROW_HEIGHT)
        rect.midtop = (
            self.engine.screen.get_width() // 2,
            ROOM_ROW_TOP + index * (ROOM_ROW_HEIGHT + ROOM_ROW_GAP),
        )
        return rect
