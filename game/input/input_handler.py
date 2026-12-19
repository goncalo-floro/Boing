from collections.abc import Mapping

from game.input.command import (
    Command,
    Dive,
    Left,
    PauseGame,
    Quit,
    Restart,
    Right,
)


class InputHandler:
    """Associa nomes de ações a comandos (Command).

    Todos os ecrãs podem fechar o jogo (quit); o resto são os comandos que
    cada ecrã lhe dá.
    """

    def __init__(self, engine, commands: Mapping[str, Command] | None = None):
        self.commands: dict[str, Command] = {"quit": Quit(engine)}
        if commands is not None:
            self.commands.update(commands)

    def handle_input(self, key):
        return self.commands.get(key)

    def execute(self, key, dt) -> bool:
        command = self.handle_input(key)
        if command is None:
            return False
        command.execute(dt)
        return True


def input_do_jogo(estado) -> InputHandler:
    """O handler da partida (PlayingState): mover e dive da bola, e ainda
    restart e pausa, que só fazem sentido aqui."""
    engine = estado.engine
    ball = engine.jogo.ball
    return InputHandler(
        engine,
        {
            "left": Left(ball),
            "right": Right(ball),
            "dive": Dive(ball),
            "restart": Restart(estado),
            "pause": PauseGame(engine),
        },
    )
