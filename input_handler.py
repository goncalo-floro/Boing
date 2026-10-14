from command import Left, Quit, Restart, Right


class InputHandler:
    def __init__(self, ball, engine):
        self.commands = {
            "left": Left(ball),
            "right": Right(ball),
            "quit": Quit(engine),
            "restart": Restart(engine),
        }

    def handle_input(self, key):
        return self.commands.get(key)
