from collections.abc import Mapping

import pygame

from game.input.command import Command
from game.input.input_handler import InputHandler


class Estado:
    """Um ecrã do jogo (menu, partida, pausa...).

    O update() é um Template Method: o ciclo de eventos, igual em todos os
    ecrãs, está só aqui. Cada ecrã diz o que faz com cada evento, em
    on_event(), e o que avança em cada frame, em on_update().
    """

    def __init__(self, engine, commands: Mapping[str, Command] | None = None) -> None:
        self.engine = engine
        # Cada ecrã tem os seus comandos: empilhar ou trocar de ecrã não
        # estraga os dos outros.
        self.input_handler = InputHandler(engine, commands)

    def enter(self) -> None:
        pass

    def exit(self) -> None:
        pass

    def pause(self) -> None:
        pass

    def resume(self) -> None:
        pass

    def update(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        """Avança o estado; `eventos` são os eventos do frame, lidos pelo motor."""
        self.handle_events(dt, eventos)
        if self.engine.state is self:
            self.on_update(dt)

    def handle_events(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        for event in eventos:
            if event.type == pygame.QUIT:
                self.input_handler.execute("quit", dt)
            else:
                self.on_event(event, dt)
            if self.engine.state is not self:
                return  # o comando mudou de ecrã: o resto já não é para este

    def on_event(self, event: pygame.event.Event, dt: float) -> None:
        pass

    def on_update(self, dt: float) -> None:
        pass

    def draw(self) -> None:
        raise NotImplementedError("Subclasses must implement this method.")
