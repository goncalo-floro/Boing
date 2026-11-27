import time

import pygame

from game.core.mapa import MapaDisponivel, encontrar_mapa, mapas_disponiveis
from game.input.command import (
    AskRoomCode,
    BackToLobby,
    CreateRoom,
    JoinRoom,
    RefreshRoomList,
)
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
REFRESH_INTERVAL = 3.0  # segundos entre pedidos automáticos da lista de salas
FIRST_REFRESH_DELAY = 1.0  # o 2.º pedido, logo depois de abrir o menu


def can_join(sala: Sala) -> bool:
    return not sala.playing and sala.players < MAX_PLAYERS


def local_map(maps: list[MapaDisponivel], sala: Sala) -> MapaDisponivel | None:
    """O nosso ficheiro do mapa da sala (mesmo nome e conteúdo), se o tivermos."""
    return encontrar_mapa(maps, sala.map_name, sala.map_signature)


class RoomListState(Estado):
    """Menu online: mostra as salas da rede e deixa criar ou entrar numa.

    Sala pública: entra-se logo. Sala privada: pede-se o código primeiro.
    Só se entra em salas cujo mapa também temos na pasta maps/.

    A lista não é lida em cada frame: é pedida à Rede de REFRESH_INTERVAL em
    REFRESH_INTERVAL segundos (ou com R / Refresh), como se pede a um
    servidor, e entre pedidos mostra-se a última resposta.
    """

    def __init__(self, engine) -> None:
        super().__init__(engine)
        # Lê-se a pasta uma vez ao abrir o menu, não em cada frame.
        self.maps = mapas_disponiveis()
        self.rooms: list[Sala] = []
        self.room_rects: list[pygame.Rect] = []
        self.refreshed_at = 0.0
        self.next_refresh = 0.0
        engine.input_handler = InputHandler(
            [],
            engine,
            {
                "create_room": CreateRoom(engine),
                "back_to_lobby": BackToLobby(engine),
                "refresh_rooms": RefreshRoomList(self),
            },
        )

    def enter(self) -> None:
        self.refresh()
        # Acabados de chegar à rede ainda não ouvimos nenhum "hello": o
        # segundo pedido vem mais cedo para a lista não ficar vazia 3 s.
        self.next_refresh = self.refreshed_at + FIRST_REFRESH_DELAY

    def refresh(self) -> None:
        """Pede a lista de salas à Rede e guarda a resposta até ao próximo pedido."""
        engine = self.engine
        if engine.rede is None:
            raise RuntimeError("Room list has no network connection.")
        self.rooms = engine.rede.request_room_list()[:MAX_VISIBLE_ROOMS]
        self.room_rects = [self._row_rect(i) for i in range(len(self.rooms))]
        self.refreshed_at = time.perf_counter()
        self.next_refresh = self.refreshed_at + REFRESH_INTERVAL

    def update(self, dt: float) -> None:
        engine = self.engine
        if time.perf_counter() >= self.next_refresh:
            engine.input_handler.execute("refresh_rooms", dt)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    engine.input_handler.execute("back_to_lobby", dt)
                elif event.key == pygame.K_c:
                    engine.input_handler.execute("create_room", dt)
                elif event.key == pygame.K_r:
                    engine.input_handler.execute("refresh_rooms", dt)
                elif pygame.K_1 <= event.key <= pygame.K_9:
                    self._join(event.key - pygame.K_1, dt)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if engine.create_room_button.collidepoint(event.pos):
                    engine.input_handler.execute("create_room", dt)
                elif engine.refresh_rooms_button.collidepoint(event.pos):
                    engine.input_handler.execute("refresh_rooms", dt)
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
                (engine.refresh_rooms_button, "Refresh"),
                (engine.room_list_back_button, "Back to lobby"),
            ],
            time.perf_counter() - self.refreshed_at,
        )

    def _joinable(self, sala: Sala) -> bool:
        return can_join(sala) and local_map(self.maps, sala) is not None

    def _join(self, index: int, dt: float) -> None:
        if index >= len(self.rooms):
            return
        # A lista mostrada pode ter até alguns segundos: antes de entrar
        # confirma-se o estado atual da sala, como um servidor validaria o
        # pedido. Se já não der, a lista é atualizada.
        sala = self.engine.rede.find_room(self.rooms[index].room_id)
        if sala is None or not self._joinable(sala):
            self.engine.input_handler.execute("refresh_rooms", dt)
            return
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
