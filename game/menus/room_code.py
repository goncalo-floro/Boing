import pygame

from game.input.command import BackToRoomList, JoinRoom
from game.input.input_handler import InputHandler
from game.menus.estado import Estado
from game.menus.room_list import can_join
from game.rede import ROOM_CHARS, ROOM_CODE_LENGTH
from game.rendering.desenho import desenhar_codigo_sala


class RoomCodeState(Estado):
    """Caixa para escrever o código de uma sala (pública ou privada)."""

    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.code = ""
        self.error_message: str | None = None
        engine.input_handler = InputHandler(
            [],
            engine,
            {"back_to_rooms": BackToRoomList(engine)},
        )

    def update(self, dt: float) -> None:
        engine = self.engine
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                engine.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    engine.input_handler.execute("back_to_rooms", dt)
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self._try_join(dt)
                elif event.key == pygame.K_BACKSPACE:
                    self.code = self.code[:-1]
                    self.error_message = None
                else:
                    self._type(event.unicode)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if engine.code_join_button.collidepoint(event.pos):
                    self._try_join(dt)
                elif engine.code_back_button.collidepoint(event.pos):
                    engine.input_handler.execute("back_to_rooms", dt)
            if engine.state is not self:
                return

    def draw(self) -> None:
        engine = self.engine
        desenhar_codigo_sala(
            engine.screen,
            engine.font,
            self.code,
            ROOM_CODE_LENGTH,
            self.error_message,
            engine.code_join_button,
            engine.code_back_button,
        )

    def _type(self, char: str) -> None:
        char = char.upper()
        if char and char in ROOM_CHARS and len(self.code) < ROOM_CODE_LENGTH:
            self.code += char
            self.error_message = None

    def _try_join(self, dt: float) -> None:
        engine = self.engine
        if engine.rede is None:
            raise RuntimeError("Room code screen has no network connection.")
        if len(self.code) < ROOM_CODE_LENGTH:
            self.error_message = f"The code has {ROOM_CODE_LENGTH} characters"
            return
        sala = engine.rede.find_room(self.code)
        if sala is None:
            self.error_message = f"Room {self.code} not found"
        elif not can_join(sala):
            self.error_message = f"Room {self.code} is full or already playing"
        else:
            JoinRoom(engine, sala.code, sala.public).execute(dt)
