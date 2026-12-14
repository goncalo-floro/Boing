import time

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
            self.engine.new_game()

    def pause(self) -> None:
        self.paused_at = time.perf_counter()

    def resume(self) -> None:
        # Em local o tempo em pausa não conta; online o jogo nunca parou.
        if not self.engine.online:
            self.start_time += time.perf_counter() - self.paused_at

    def update(self, dt: float, eventos: list) -> None:
        engine = self.engine
        engine._process_events(dt, eventos)
        if engine.state is not self:
            return  # pausa empilhada ou mudança de estado
        if engine.jogo.running:
            engine._process_input(dt)
            engine._process_controllers(dt)
        self.simulate(dt)

    def simulate(self, dt: float) -> None:
        """Avança o jogo sem ler input (também usado pelo menu online)."""
        engine = self.engine
        engine.jogo.update(dt)
        if not self.timer_started and engine.jogo.running:
            # Chegou o GO: o cronómetro começa agora.
            self.timer_started = True
            self.start_time = time.perf_counter()

        if engine.online:
            if engine.rede is None:
                raise RuntimeError("Online mode has no network connection.")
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
