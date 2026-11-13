import time

from game.menus.estado import Estado
from game.menus.resultado_local import LocalResultState
from game.menus.scoreboard import ScoreboardState


class PlayingState(Estado):
    def __init__(self, engine, *, initialize_game: bool = True) -> None:
        super().__init__(engine)
        self.initialize_game = initialize_game

    def enter(self) -> None:
        # O tempo conta desde o START e não recomeça quando se morre (R).
        self.start_time = time.perf_counter()
        self.tempo = 0.0
        if self.initialize_game:
            self.engine.new_game()

    def update(self, dt: float) -> None:
        engine = self.engine
        engine._process_events(dt)
        engine._process_input(dt)
        engine._process_controllers(dt)
        engine.jogo.update(dt)

        if engine.online:
            if engine.rede is None:
                raise RuntimeError("O modo online não tem uma ligação ao servidor.")
            engine.rede.send_position(engine.jogo.ball)
            if engine.jogo.won:
                engine.rede.send_finish(self.tempo)
            else:
                self.tempo = time.perf_counter() - self.start_time

            if engine.rede.results is not None:
                engine.change_state(ScoreboardState(engine))
        else:
            self.tempo = time.perf_counter() - self.start_time
            if engine.jogo.won or engine.jogo.ball.dead:
                engine.change_state(
                    LocalResultState(engine, self.tempo, engine.jogo.won)
                )

    def draw(self) -> None:
        self.engine._draw(self.tempo)
