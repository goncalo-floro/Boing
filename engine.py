import pygame

from desenho import (
    desenhar_bola,
    desenhar_interface,
    desenhar_plataforma,
    limpar_ecra,
)
from input_handler import InputHandler
from jogo import Jogo, WORLD_HEIGHT, WORLD_WIDTH


FPS = 60


class EnginePygame:
    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((WORLD_WIDTH, WORLD_HEIGHT))
        pygame.display.set_caption("Bola Saltitante")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 32)
        self.running = True
        self.new_game()

    def new_game(self) -> None:
        self.jogo = Jogo()
        self.input_handler = InputHandler(self.jogo.ball, self)

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000, 0.033)
            self._process_events(dt)
            self._process_input(dt)
            self.jogo.update(dt)
            self._draw()
            pygame.display.flip()

        pygame.quit()

    def _process_events(self, dt: float) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.input_handler.handle_input("quit").execute(dt)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.input_handler.handle_input("quit").execute(dt)
                elif event.key == pygame.K_r:
                    self.input_handler.handle_input("restart").execute(dt)

    def _process_input(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.input_handler.handle_input("left").execute(dt)
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.input_handler.handle_input("right").execute(dt)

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
