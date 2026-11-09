import pygame
from pygame._sdl2 import controller

from game.rendering.desenho import (
    desenhar_bola,
    desenhar_interface,
    desenhar_plataforma,
    limpar_ecra,
)
from game.input.input_handler import InputHandler
from game.core.jogo import Jogo, WORLD_HEIGHT, WORLD_WIDTH


FPS = 60

PLAYER_KEYS = [
    {pygame.K_a: "left", pygame.K_d: "right"},
    {pygame.K_LEFT: "left", pygame.K_RIGHT: "right"},
    {pygame.K_j: "left", pygame.K_l: "right"},
    {pygame.K_KP4: "left", pygame.K_KP6: "right"},
]

# Os eixos do controller vão de -32768 a 32767.
CONTROLLER_DEADZONE = 16000


class EnginePygame:
    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((WORLD_WIDTH, WORLD_HEIGHT))
        pygame.display.set_caption("Bola Saltitante")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 32)
        controller.init()
        self.controllers: list[controller.Controller] = []
        self.running = True
        self.new_game()

    def new_game(self) -> None:
        self.jogo = Jogo()
        self.input_handler = InputHandler([self.jogo.ball], self)

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000, 0.033)
            self._process_events(dt)
            self._process_input(dt)
            self._process_controllers(dt)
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
            elif event.type == pygame.CONTROLLERBUTTONDOWN:
                if event.button == pygame.CONTROLLER_BUTTON_START:
                    self.input_handler.handle_input("restart").execute(dt)
            elif event.type in (
                pygame.CONTROLLERDEVICEADDED,
                pygame.CONTROLLERDEVICEREMOVED,
            ):
                self.controllers = [
                    controller.Controller(i)
                    for i in range(controller.get_count())
                    if controller.is_controller(i)
                ]

    def _process_input(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        for player, player_keys in enumerate(PLAYER_KEYS):
            for key, action in player_keys.items():
                command = self.input_handler.handle_input(action, player)
                if command and keys[key]:
                    command.execute(dt)

    def _process_controllers(self, dt: float) -> None:
        for player, pad in enumerate(self.controllers):
            x = pad.get_axis(pygame.CONTROLLER_AXIS_LEFTX)

            if x < -CONTROLLER_DEADZONE or pad.get_button(
                pygame.CONTROLLER_BUTTON_DPAD_LEFT
            ):
                action = "left"
            elif x > CONTROLLER_DEADZONE or pad.get_button(
                pygame.CONTROLLER_BUTTON_DPAD_RIGHT
            ):
                action = "right"
            else:
                continue

            command = self.input_handler.handle_input(action, player)
            if command:
                command.execute(dt)

    def _draw(self) -> None:
        limpar_ecra(self.screen)
        for platform in self.jogo.platforms:
            desenhar_plataforma(self.screen, platform, self.jogo.camera_y)
        for ball in self.jogo.balls:
            desenhar_bola(self.screen, ball, self.jogo.camera_y)
        desenhar_interface(
            self.screen,
            self.jogo.score,
            self.jogo.ball.dead,
            self.font,
        )
