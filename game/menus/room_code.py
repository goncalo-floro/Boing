import pygame

from game.constantes import ROOM_CODE_LENGTH
from game.core.mapa import MapaDisponivel
from game.input.command import BackToRoomList, JoinRoom
from game.input.input_handler import InputHandler
from game.menus.campo_texto import CampoTexto, field_rects
from game.menus.estado import Estado
from game.menus.room_list import can_join
from game.rede import Sala, room_code_accepts
from game.rendering.desenho import desenhar_formulario


class RoomCodeState(Estado):
    """Pede o código de uma sala privada antes de entrar."""

    def __init__(self, engine, sala: Sala, mapa: MapaDisponivel) -> None:
        super().__init__(engine)
        self.sala = sala
        self.mapa = mapa  # o nosso ficheiro do mapa da sala
        self.code = CampoTexto("Code", ROOM_CODE_LENGTH, room_code_accepts, upper=True)
        self.field_rect = field_rects(engine.screen, 1)[0]
        self.error_message: str | None = None
        engine.input_handler = InputHandler(
            [],
            engine,
            {"back_to_rooms": BackToRoomList(engine)},
        )

    def update(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        engine = self.engine
        for event in eventos:
            if event.type == pygame.QUIT:
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    engine.input_handler.execute("back_to_rooms", dt)
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self._try_join(dt)
                elif self.code.handle_key(event):
                    self.error_message = None
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if engine.form_confirm_button.collidepoint(event.pos):
                    self._try_join(dt)
                elif engine.form_back_button.collidepoint(event.pos):
                    engine.input_handler.execute("back_to_rooms", dt)
            if engine.state is not self:
                return

    def draw(self) -> None:
        engine = self.engine
        desenhar_formulario(
            engine.screen,
            engine.font,
            f"{self.sala.title} #{self.sala.room_id} is private",
            [(self.code.label, self.code.display(True), self.field_rect, True)],
            self.error_message,
            (engine.form_confirm_button, "Join"),
            (engine.form_back_button, "Back"),
            "Type the code  |  Enter: join  |  Esc: back",
        )

    def _try_join(self, dt: float) -> None:
        engine = self.engine
        if engine.rede is None:
            raise RuntimeError("Room code screen has no network connection.")
        # A sala pode ter mudado (ou desaparecido) desde que foi escolhida.
        sala = engine.rede.find_room(self.sala.room_id)
        if sala is None:
            self.error_message = "The room no longer exists"
        elif not can_join(sala):
            self.error_message = "The room is full or already playing"
        elif sala.map_signature != self.mapa.signature:
            self.error_message = "The room's map changed"
        elif not sala.accepts_code(self.code.text):
            self.error_message = "Wrong code"
        else:
            JoinRoom(engine, sala.room_id, sala.name, self.code.text, self.mapa).execute(dt)
