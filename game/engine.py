import os
from pathlib import Path

import pygame
from pygame._sdl2 import controller

from game.constantes import (
    CONTROLLER_DEADZONE,
    COUNTDOWN_SECONDS,
    DEFAULT_MAP_PATH,
    FPS,
    PLAYER_COLORS,
    WORLD_WIDTH,
)
from game.core.controlos import Controlos
from game.core.jogo import Jogo
from game.input.input_handler import InputHandler
from game.menus.estado import Estado
from game.menus.jogo import PlayingState
from game.menus.lobby import LobbyState
from game.menus.room_list import RoomListState
from game.rede import Rede
from game.rendering.debug import desenhar_debug
from game.rendering.janela import Janela
from game.rendering.desenho import (
    desenhar_bola,
    desenhar_contagem,
    desenhar_fantasma,
    desenhar_interface,
    desenhar_plataforma,
    desenhar_seta_vitoria,
    limpar_ecra,
)


class EnginePygame:
    def __init__(self) -> None:
        os.environ["SDL_WINDOWS_DPI_AWARENESS"] = "permonitorv2"
        pygame.init()
        pygame.display.set_caption("Bola Saltitante")
        self.janela = Janela()
        self.screen = self.janela.ecra
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 32)
        self.big_font = pygame.font.Font(None, 110)
        self.debug_font = pygame.font.Font(None, 22)
        self.debug = False
        self.frame_ms = 0.0
        controller.init()
        self.controllers: list[controller.Controller] = []
        self.controller_players: dict[int, int] = {}
        self.controlos = Controlos.carregar()
        self.running = True
        self.online = False
        self.rede: Rede | None = None
        self.map_path: str | Path = DEFAULT_MAP_PATH
        self.online_button = pygame.Rect(0, 0, 250, 58)
        self.online_button.center = (WORLD_WIDTH // 2, 240)
        self.local_button = pygame.Rect(0, 0, 250, 58)
        self.local_button.center = (WORLD_WIDTH // 2, 315)
        self.map_editor_button = pygame.Rect(0, 0, 250, 58)
        self.map_editor_button.center = (WORLD_WIDTH // 2, 390)
        self.controls_button = pygame.Rect(0, 0, 250, 58)
        self.controls_button.center = (WORLD_WIDTH // 2, 465)
        self.start_button = pygame.Rect(0, 0, 200, 56)
        self.start_button.center = (WORLD_WIDTH // 2, 345)
        self.online_back_button = pygame.Rect(0, 0, 200, 56)
        self.online_back_button.center = (WORLD_WIDTH // 2, 465)
        self.create_room_button = pygame.Rect(0, 0, 200, 56)
        self.create_room_button.center = (WORLD_WIDTH // 2 - 220, 490)
        self.refresh_rooms_button = pygame.Rect(0, 0, 200, 56)
        self.refresh_rooms_button.center = (WORLD_WIDTH // 2, 490)
        self.room_list_back_button = pygame.Rect(0, 0, 200, 56)
        self.room_list_back_button.center = (WORLD_WIDTH // 2 + 220, 490)
        # Botões dos formulários (criar sala e entrar por código), abaixo dos campos.
        self.form_confirm_button = pygame.Rect(0, 0, 200, 56)
        self.form_confirm_button.center = (WORLD_WIDTH // 2 - 110, 475)
        self.form_back_button = pygame.Rect(0, 0, 200, 56)
        self.form_back_button.center = (WORLD_WIDTH // 2 + 110, 475)
        self.retry_button = pygame.Rect(0, 0, 220, 56)
        self.retry_button.center = (WORLD_WIDTH // 2 - 120, 400)
        self.back_button = pygame.Rect(0, 0, 220, 56)
        self.back_button.center = (WORLD_WIDTH // 2 + 120, 400)
        self.scoreboard_retry_button = pygame.Rect(0, 0, 220, 56)
        self.scoreboard_retry_button.center = (WORLD_WIDTH // 2 - 120, 455)
        self.scoreboard_back_button = pygame.Rect(0, 0, 220, 56)
        self.scoreboard_back_button.center = (WORLD_WIDTH // 2 + 120, 455)
        self.pause_resume_button = pygame.Rect(0, 0, 240, 56)
        self.pause_resume_button.center = (WORLD_WIDTH // 2, 270)
        self.pause_lobby_button = pygame.Rect(0, 0, 240, 56)
        self.pause_lobby_button.center = (WORLD_WIDTH // 2, 340)
        self.pause_quit_button = pygame.Rect(0, 0, 240, 56)
        self.pause_quit_button.center = (WORLD_WIDTH // 2, 410)
        self.states: list[Estado] = []
        self.change_state(LobbyState(self))

    def _ler_eventos(self) -> list[pygame.event.Event]:
        """Lê a fila do pygame uma vez por frame, com o rato já em coordenadas do jogo."""
        eventos = pygame.event.get()
        for event in eventos:
            self.janela.converter_evento(event)
            if event.type in (pygame.CONTROLLERDEVICEADDED, pygame.CONTROLLERDEVICEREMOVED):
                self._refresh_controllers()
        return eventos

    @property
    def state(self) -> Estado:
        """Estado ativo: o topo da pilha."""
        return self.states[-1]

    def change_state(self, state: Estado) -> None:
        """Substitui toda a pilha pelo novo estado."""
        while self.states:
            self.states.pop().exit()
        self.states.append(state)
        state.enter()

    def push_state(self, state: Estado) -> None:
        """Coloca um estado por cima do atual (ex.: pausa), sem o terminar."""
        self.state.pause()
        self.states.append(state)
        state.enter()

    def pop_state(self) -> None:
        """Remove o estado do topo e retoma o que estava por baixo."""
        if len(self.states) < 2:
            raise RuntimeError("Cannot pop the last state.")
        self.states.pop().exit()
        self.state.resume()

    def new_game(self, countdown: float = COUNTDOWN_SECONDS) -> None:
        seed = self.rede.seed if self.online and self.rede is not None else None
        self.jogo = Jogo(self.map_path, countdown=countdown, seed=seed)
        if self.rede is not None and self.rede.player_id is not None:
            self.jogo.ball.color = PLAYER_COLORS[self.rede.player_id - 1]
        self.input_handler = InputHandler([self.jogo.ball], self)

    def start_online(self) -> None:
        if self.rede is not None:
            self.rede.close()
            self.rede = None
        self.rede = Rede()
        self.online = True
        self.map_path = DEFAULT_MAP_PATH
        self.change_state(RoomListState(self))

    def start_local_game(self, map_path: str | Path) -> None:
        jogo = Jogo(map_path)
        self.online = False
        self.map_path = map_path
        self.jogo = jogo
        self.input_handler = InputHandler([self.jogo.ball], self)
        self.change_state(PlayingState(self, initialize_game=False))

    def run(self) -> None:
        while self.running:
            self.frame_ms = self.clock.tick(FPS)
            dt = min(self.frame_ms / 1000, 0.033)
            if self.rede is not None:
                self.rede.update()
            self.state.update(dt, self._ler_eventos())
            self.state.draw()
            self.janela.apresentar()

        if self.rede is not None:
            self.rede.close()
        pygame.quit()

    def _refresh_controllers(self) -> None:
        self.controllers = [
            controller.Controller(i)
            for i in range(controller.get_count())
            if controller.is_controller(i)
        ]
        # Os eventos dos comandos trazem o instance_id; isto diz de que jogador é.
        self.controller_players = {
            pad.as_joystick().get_instance_id(): player
            for player, pad in enumerate(self.controllers)
        }

    def _process_events(self, dt: float, eventos: list[pygame.event.Event]) -> None:
        state_at_start = self.state
        for event in eventos:
            if event.type == pygame.QUIT:
                self.input_handler.execute("quit", dt)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.input_handler.execute("pause", dt)
                elif (
                    not self.online
                    and event.key == pygame.K_g
                    and event.mod & pygame.KMOD_CTRL
                    and event.mod & pygame.KMOD_SHIFT
                ):
                    self.debug = not self.debug
                elif event.key == pygame.K_r:
                    self.input_handler.execute("restart", dt)
                elif self.jogo.running:
                    player = self.controlos.jogador_do_dive(event.key)
                    if player is not None:
                        self.input_handler.execute("dive", dt, player)
            elif event.type == pygame.CONTROLLERBUTTONDOWN:
                if event.button == pygame.CONTROLLER_BUTTON_START:
                    if self.jogo.ball.dead or self.jogo.won:
                        self.input_handler.execute("restart", dt)
                    else:
                        self.input_handler.execute("pause", dt)
                elif event.button == pygame.CONTROLLER_BUTTON_A and self.jogo.running:
                    player = self.controller_players.get(event.instance_id)
                    if player is not None:
                        self.input_handler.execute("dive", dt, player)
            if self.state is not state_at_start:
                return  

    def _process_input(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        for player, teclas in enumerate(self.controlos.teclas):
            for action in ("left", "right"):
                if keys[teclas[action]]:
                    self.input_handler.execute(action, dt, player)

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

            self.input_handler.execute(action, dt, player)

    def _draw(self, tempo: float, show_countdown: bool = True) -> None:
        limpar_ecra(self.screen)
        for platform in self.jogo.platforms:
            desenhar_plataforma(
                self.screen,
                platform,
                self.jogo.camera_y,
                self.jogo.camera_x,
            )
        if self.rede is not None:
            for pid, fantasma in self.rede.others.items():
                if not fantasma.dead:
                    desenhar_fantasma(
                        self.screen,
                        fantasma.draw_x,
                        fantasma.draw_y,
                        PLAYER_COLORS[pid - 1],
                        self.jogo.camera_y,
                        camera_x=self.jogo.camera_x,
                        diving=fantasma.diving,
                    )
        for ball in self.jogo.balls:
            desenhar_bola(
                self.screen,
                ball,
                self.jogo.camera_y,
                self.jogo.camera_x,
            )
        desenhar_seta_vitoria(
            self.screen,
            self.jogo.platforms,
            self.jogo.ball,
            self.jogo.camera_y,
            self.jogo.camera_x,
        )
        desenhar_interface(
            self.screen,
            tempo,
            self.jogo.ball.dead,
            self.jogo.won,
            self.font,
            waiting_for_players=self.online,
        )
        match_text = self.jogo.estado.hud_text()
        if show_countdown and match_text is not None:
            desenhar_contagem(self.screen, self.big_font, match_text)
        if self.debug and not self.online:
            desenhar_debug(
                self.screen,
                self.debug_font,
                self.jogo,
                self.clock.get_fps(),
                self.frame_ms,
            )
