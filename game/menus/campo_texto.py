from collections.abc import Callable

import pygame
from game.constantes import FIELD_GAP, FIELD_HEIGHT, FIELD_TOP, FIELD_WIDTH


def field_rects(screen: pygame.Surface, count: int) -> list[pygame.Rect]:
    """Posições das caixas de texto de um formulário, centradas no ecrã."""
    rects = []
    for index in range(count):
        rect = pygame.Rect(0, 0, FIELD_WIDTH, FIELD_HEIGHT)
        rect.midtop = (screen.get_width() // 2, FIELD_TOP + index * FIELD_GAP)
        rects.append(rect)
    return rects


class CampoTexto:
    """Caixa de texto reutilizável pelos menus: escrever, apagar e limite.

    Quem a usa decide que caracteres são aceites (accepts) e se o texto fica
    em maiúsculas; o desenho fica a cargo de desenho.py.
    """

    def __init__(
        self,
        label: str,
        max_length: int,
        accepts: Callable[[str], bool],
        upper: bool = False,
        text: str = "",
    ) -> None:
        self.label = label
        self.max_length = max_length
        self.accepts = accepts
        self.upper = upper
        self.text = text

    def handle_key(self, event: pygame.event.Event) -> bool:
        """Trata uma tecla; devolve True se o texto mudou."""
        if event.key == pygame.K_BACKSPACE:
            if not self.text:
                return False
            self.text = self.text[:-1]
            return True
        char = event.unicode.upper() if self.upper else event.unicode
        if not char or not self.accepts(char) or len(self.text) >= self.max_length:
            return False
        self.text += char
        return True

    def click(self) -> None:
        pass  # clicar só dá o foco à caixa

    def display(self, focused: bool) -> str:
        return self.text + ("|" if focused else "")


class Seletor:
    """Campo de formulário que escolhe uma opção de uma lista (setas ou clique).

    Tem a mesma interface que CampoTexto (handle_key, click, display), por
    isso o formulário trata os dois da mesma maneira.
    """

    def __init__(self, label: str, options: list[str]) -> None:
        self.label = label
        self.options = options
        self.index = 0

    @property
    def text(self) -> str:
        return self.options[self.index] if self.options else ""

    def handle_key(self, event: pygame.event.Event) -> bool:
        """Esquerda/direita mudam a opção; devolve True se mudou."""
        if not self.options or event.key not in (pygame.K_LEFT, pygame.K_RIGHT):
            return False
        step = -1 if event.key == pygame.K_LEFT else 1
        self.index = (self.index + step) % len(self.options)
        return True

    def click(self) -> None:
        if self.options:
            self.index = (self.index + 1) % len(self.options)

    def display(self, focused: bool) -> str:
        if not self.options:
            return "(no maps)"
        return f"<  {self.text}  >"
