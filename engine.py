import pygame

from desenho import (
    desenhar_bola,
    desenhar_interface,
    desenhar_plataforma,
    limpar_ecra,
)
from jogo import Jogo, WORLD_HEIGHT, WORLD_WIDTH


FPS = 60


class EnginePygame:
    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((WORLD_WIDTH, WORLD_HEIGHT))
        pygame.display.set_caption("Bola Saltitante")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 32)
        self.jogo = Jogo()
        self.running = True

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000, 0.033)
            self._process_events()
            self.jogo.update(dt, self._get_move_direction())
            self._draw()
            pygame.display.flip()

        pygame.quit()

    def _process_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_r and self.jogo.ball.dead:
                    self.jogo = Jogo()

    @staticmethod
    def _get_move_direction() -> int:
        keys = pygame.key.get_pressed()
        return int(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - int(
            keys[pygame.K_LEFT] or keys[pygame.K_a]
        )

    def _draw(self) -> None:
        limpar_ecra(self.screen)
        for platform in self.jogo.platforms:
            desenhar_plataforma(self.screen, platform, self.jogo.camera_y)
        desenhar_bola(self.screen, self.jogo.ball, self.jogo.camera_y)
        desenhar_interface(
            self.screen,
            self.jogo.score,
            self.jogo.ball.dead,
            self.font,
        )
