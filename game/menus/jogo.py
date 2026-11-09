import time

from game.menus.estado import Estado
from game.menus.scoreboard import ScoreboardState


class PlayingState(Estado):
    def enter(self) -> None:
        # O tempo conta desde o START e não recomeça quando se morre (R).
        self.start_time = time.perf_counter()
        self.tempo = 0.0
        self.engine.new_game()

    def update(self, dt: float) -> None:
        engine = self.engine
        engine._process_events(dt)
        engine._process_input(dt)
        engine._process_controllers(dt)
        engine.jogo.update(dt)
        engine.rede.send_position(engine.jogo.ball)

        if engine.jogo.won:
            engine.rede.send_finish(self.tempo)
        else:
            self.tempo = time.perf_counter() - self.start_time

        # O servidor manda a classificação quando todos chegaram ao fim.
        if engine.rede.results is not None:
            engine.change_state(ScoreboardState(engine))

    def draw(self) -> None:
        self.engine._draw(self.tempo)
