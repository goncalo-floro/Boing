from collections.abc import Mapping

from game.constantes import MAX_PLAYERS
from game.input.command import Command, Dive, Left, Quit, Restart, Right, PauseGame


class InputHandler:
    def __init__(
        self,
        balls,
        engine,
        commands: Mapping[str, Command] | None = None,
    ):
        if len(balls) > MAX_PLAYERS:
            raise ValueError(f"Maximum of {MAX_PLAYERS} players supported.")

        self.commands = {
            "quit": Quit(engine),
            "restart": Restart(engine),
            "pause": PauseGame(engine),
        }
        if commands is not None:
            self.commands.update(commands)
        self.player_commands = [
            {"left": Left(ball), "right": Right(ball), "dive": Dive(ball)}
            for ball in balls
        ]

    def handle_input(self, key, player=None):
        if player is None:
            return self.commands.get(key)
        if player < len(self.player_commands):
            return self.player_commands[player].get(key)
        return None

    def execute(self, key, dt, player=None) -> bool:
        command = self.handle_input(key, player)
        if command is None:
            return False
        command.execute(dt)
        return True
