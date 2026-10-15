from game.input.command import Left, Quit, Restart, Right


MAX_PLAYERS = 4


class InputHandler:
    def __init__(self, balls, engine):
        if len(balls) > MAX_PLAYERS:
            raise ValueError(f"No máximo {MAX_PLAYERS} jogadores.")

        self.commands = {
            "quit": Quit(engine),
            "restart": Restart(engine),
        }
        self.player_commands = [
            {"left": Left(ball), "right": Right(ball)}
            for ball in balls
        ]

    def handle_input(self, key, player=None):
        if player is None:
            return self.commands.get(key)
        if player < len(self.player_commands):
            return self.player_commands[player].get(key)
        return None
