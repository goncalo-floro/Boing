import time

import pygame

from game.constantes import CONTROLLER_DEADZONE, COUNTDOWN_SECONDS
from game.input.input_handler import input_do_jogo
from game.menus.estado import Estado
from game.menus.local_result import LocalResultState
from game.menus.scoreboard import ScoreboardState


class PlayingState(Estado):
    def __init__(self, engine, *, initialize_game: bool = True) -> None:
        super().__init__(engine)
        self.initialize_game = initialize_game

    def enter(self) -> None:
        # O tempo conta desde o GO da contagem e não recomeça quando se morre (R).
        self.start_time = time.perf_counter()
        self.timer_started = False
        self.tempo = 0.0
        if self.initialize_game:
            self.new_game()
        else:
            self.input_handler = input_do_jogo(self)

    def new_game(self, countdown: float = COUNTDOWN_SECONDS) -> None:
        self.engine.new_game(countdown)
        # A bola é nova: os comandos têm de apontar para ela.
        self.input_handler = input_do_jogo(self)

    def pause(self) -> None:
        self.paused_at = time.perf_counter()

    def resume(self) -> None:
        # Em local o tempo em pausa não conta; online o jogo nunca parou.
        if not self.engine.rede.online:
            self.start_time += time.perf_counter() - self.paused_at

    def on_event(self, event: pygame.event.Event, dt: float) -> None:
        engine = self.engine
        jogo = engine.jogo
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.input_handler.execute("pause", dt)
            elif (
                not engine.rede.online
                and event.key == pygame.K_g
                and event.mod & pygame.KMOD_CTRL
                and event.mod & pygame.KMOD_SHIFT
            ):
                engine.debug = not engine.debug
            elif event.key == pygame.K_r:
                self.input_handler.execute("restart", dt)
            elif jogo.running and event.key == engine.controlos.teclas["dive"]:
                self.input_handler.execute("dive", dt)
        elif event.type == pygame.CONTROLLERBUTTONDOWN:
            if event.button == pygame.CONTROLLER_BUTTON_START:
                if jogo.ball.dead or jogo.won:
                    self.input_handler.execute("restart", dt)
                else:
                    self.input_handler.execute("pause", dt)
            elif event.button == pygame.CONTROLLER_BUTTON_A and jogo.running:
                self.input_handler.execute("dive", dt)

    def on_update(self, dt: float) -> None:
        if self.engine.jogo.running:
            self._process_keys(dt)
            self._process_controllers(dt)
        self.simulate(dt)

    def _process_keys(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        for action in ("left", "right"):
            if keys[self.engine.controlos.teclas[action]]:
                self.input_handler.execute(action, dt)

    def _process_controllers(self, dt: float) -> None:
        # Qualquer comando ligado controla a bola.
        for pad in self.engine.controllers:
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

            self.input_handler.execute(action, dt)

    def simulate(self, dt: float) -> None:
        """Avança o jogo sem ler input (também usado pelo menu online)."""
        engine = self.engine
        engine.jogo.update(dt)
        if not self.timer_started and engine.jogo.running:
            # Chegou o GO: o cronómetro começa agora.
            self.timer_started = True
            self.start_time = time.perf_counter()

        if engine.rede.online:
            engine.rede.sync_ball(engine.jogo.ball, engine.jogo.running, dt)
            if engine.jogo.won:
                engine.rede.send_finish(self.tempo)
            elif self.timer_started:
                self.tempo = time.perf_counter() - self.start_time

            if engine.rede.results is not None:
                engine.change_state(ScoreboardState(engine))
        else:
            if self.timer_started:
                self.tempo = time.perf_counter() - self.start_time
            if engine.jogo.won or engine.jogo.ball.dead:
                engine.change_state(
                    LocalResultState(engine, self.tempo, engine.jogo.won)
                )

    def draw(self) -> None:
        self.engine._draw(self.tempo)
