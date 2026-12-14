"""Janela do jogo com resolução virtual fixa (letterboxing).

O jogo desenha sempre em `ecra`, uma imagem de WORLD_WIDTH x WORLD_HEIGHT, sem
saber o tamanho da janela. No fim de cada frame, `apresentar()` amplia essa
imagem para o tamanho atual da janela, mantendo a proporção, e o que sobra
fica preto. O rato faz o caminho inverso com `para_jogo()`.
"""

import pygame

from game.constantes import WORLD_HEIGHT, WORLD_WIDTH

BARRAS = (0, 0, 0)

# Janela aberta, para o desenho saber onde está o rato (ver rato()).
_atual: "Janela | None" = None


class Janela:
    def __init__(self) -> None:
        global _atual
        _atual = self
        pygame.display.set_mode((WORLD_WIDTH, WORLD_HEIGHT), pygame.RESIZABLE)
        self.ecra = pygame.Surface((WORLD_WIDTH, WORLD_HEIGHT))
        self.escala = 1.0
        self.area = self.ecra.get_rect()

    def apresentar(self) -> None:
        """Amplia o ecrã do jogo para o tamanho atual da janela e mostra-o."""
        janela = pygame.display.get_surface()
        largura, altura = janela.get_size()
        self.escala = min(largura / WORLD_WIDTH, altura / WORLD_HEIGHT)
        self.area = pygame.Rect(0, 0, WORLD_WIDTH * self.escala, WORLD_HEIGHT * self.escala)
        self.area.center = (largura // 2, altura // 2)
        janela.fill(BARRAS)
        janela.blit(pygame.transform.smoothscale(self.ecra, self.area.size), self.area)
        pygame.display.flip()

    def para_jogo(self, pos: tuple[int, int]) -> tuple[int, int]:
        """Posição na janela -> posição no jogo."""
        return (
            int((pos[0] - self.area.x) / self.escala),
            int((pos[1] - self.area.y) / self.escala),
        )

    def converter_evento(self, event: pygame.event.Event) -> None:
        """Põe as posições de um evento do rato em coordenadas do jogo."""
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            event.pos = self.para_jogo(event.pos)
        if event.type == pygame.MOUSEMOTION:
            event.rel = (event.rel[0] / self.escala, event.rel[1] / self.escala)


def rato() -> tuple[int, int]:
    """Posição do rato em coordenadas do jogo (substitui pygame.mouse.get_pos)."""
    return _atual.para_jogo(pygame.mouse.get_pos())
