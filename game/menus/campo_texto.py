from collections.abc import Callable

import pygame


FIELD_TOP = 185
FIELD_GAP = 100
FIELD_WIDTH = 380
FIELD_HEIGHT = 50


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
