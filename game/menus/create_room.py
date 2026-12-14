import pygame

from game.constantes import ROOM_CODE_LENGTH, ROOM_NAME_LENGTH
from game.core.mapa import mapas_disponiveis
from game.input.command import BackToRoomList, JoinRoom
from game.input.input_handler import InputHandler
from game.menus.campo_texto import CampoTexto, Seletor, field_rects
from game.menus.estado import Estado
from game.rede import new_room_id, room_code_accepts, room_name_accepts
from game.rendering.desenho import desenhar_formulario


class CreateRoomState(Estado):
    """Formulário para criar uma sala: nome, mapa e código opcional.

    Sem código a sala é pública; com código é privada e quem quiser entrar
    tem de o escrever. O mapa sai da pasta maps/: só entra na sala quem
    tiver lá o mesmo ficheiro.
    """

    def __init__(self, engine) -> None:
        super().__init__(engine)
        self.maps = mapas_disponiveis()
        self.name = CampoTexto("Room name", ROOM_NAME_LENGTH, room_name_accepts)
        self.map = Seletor("Map (left/right to change)", [m.name for m in self.maps])
        self.code = CampoTexto(
            "Code (optional, makes it private)", ROOM_CODE_LENGTH, room_code_accepts,
            upper=True,
        )
        self.fields = [self.name, self.map, self.code]
        self.field_rects = field_rects(engine.screen, len(self.fields))
        self.focus = 0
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
                    self._try_create(dt)
                elif event.key in (pygame.K_TAB, pygame.K_DOWN, pygame.K_UP):
                    step = -1 if event.key == pygame.K_UP else 1
                    self.focus = (self.focus + step) % len(self.fields)
                elif self.fields[self.focus].handle_key(event):
                    self.error_message = None
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if engine.form_confirm_button.collidepoint(event.pos):
                    self._try_create(dt)
                elif engine.form_back_button.collidepoint(event.pos):
                    engine.input_handler.execute("back_to_rooms", dt)
                else:
                    for index, rect in enumerate(self.field_rects):
                        if rect.collidepoint(event.pos):
                            self.focus = index
                            self.fields[index].click()
            if engine.state is not self:
                return

    def draw(self) -> None:
        engine = self.engine
        kind = "private" if self.code.text else "public"
        desenhar_formulario(
            engine.screen,
            engine.font,
            f"Create room ({kind})",
            [
                (field.label, field.display(index == self.focus), rect, index == self.focus)
                for index, (field, rect) in enumerate(zip(self.fields, self.field_rects))
            ],
            self.error_message,
            (engine.form_confirm_button, "Create"),
            (engine.form_back_button, "Back"),
            "Tab: next field  |  Enter: create  |  Esc: back",
        )

    def _try_create(self, dt: float) -> None:
        engine = self.engine
        if engine.rede is None:
            raise RuntimeError("Create room screen has no network connection.")
        name = self.name.text.strip()
        if not name:
            self.error_message = "Give the room a name"
            self.focus = 0
            return
        if not self.maps:
            self.error_message = "No valid maps in the maps folder"
            return
        room_id = new_room_id()
        while engine.rede.find_room(room_id) is not None:
            room_id = new_room_id()
        mapa = self.maps[self.map.index]
        JoinRoom(engine, room_id, name, self.code.text, mapa, as_host=True).execute(dt)
