import pygame
from pygame._sdl2 import controller

from game.rendering.desenho import (
    desenhar_bola,
    desenhar_fantasma,
    desenhar_interface,
    desenhar_plataforma,
    limpar_ecra,
)
from game.input.input_handler import InputHandler
from game.core.jogo import Jogo, WORLD_HEIGHT, WORLD_WIDTH
from game.entities.plataforma import PLAYER_COLORS
from game.menus.estado import Estado
from game.menus.lobby import LobbyState
from game.rede import Rede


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
    def __init__(self, host: str = "127.0.0.1") -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((WORLD_WIDTH, WORLD_HEIGHT))
        pygame.display.set_caption("Bola Saltitante")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 32)
        controller.init()
        self.controllers: list[controller.Controller] = []
        self.running = True
        self.rede = Rede(host)
        self.start_button = pygame.Rect(0, 0, 200, 56)
        self.start_button.center = (WORLD_WIDTH // 2, 380)
        self.change_state(LobbyState(self))

    def change_state(self, state: Estado) -> None:
        self.state = state
        self.state.enter()

    def new_game(self) -> None:
        self.jogo = Jogo()
        if self.rede.player_id is not None:
            self.jogo.ball.color = PLAYER_COLORS[self.rede.player_id - 1]
        self.input_handler = InputHandler([self.jogo.ball], self)

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000, 0.033)
            self.state.update(dt)
            self.state.draw()
            pygame.display.flip()

        self.rede.close()
        pygame.quit()

    def _refresh_controllers(self) -> None:
        self.controllers = [
            controller.Controller(i)
            for i in range(controller.get_count())
            if controller.is_controller(i)
        ]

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
                self._refresh_controllers()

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

    def _draw(self, tempo: float) -> None:
        limpar_ecra(self.screen)
        for platform in self.jogo.platforms:
            desenhar_plataforma(self.screen, platform, self.jogo.camera_y)
        for pid, (x, y, dead) in self.rede.others.items():
            if not dead:
                desenhar_fantasma(
                    self.screen, x, y, PLAYER_COLORS[pid - 1], self.jogo.camera_y
                )
        for ball in self.jogo.balls:
            desenhar_bola(self.screen, ball, self.jogo.camera_y)
        desenhar_interface(
            self.screen,
            tempo,
            self.jogo.ball.dead,
            self.jogo.won,
            self.font,
        )
