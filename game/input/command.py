from game.core.jogo import PLAYER_SPEED


class Command:
    def execute(self, dt):
        raise NotImplementedError("Subclasses must implement this method.")

    def undo(self):
        raise NotImplementedError("Subclasses must implement this method.")


class MoveCommand(Command):
    def __init__(self, receiver, speed):
        self.receiver = receiver
        self.speed = speed
        self.last_move = 0.0

    def execute(self, dt):
        self.last_move = self.speed * dt
        self.receiver.move(self.last_move)

    def undo(self):
        self.receiver.move(-self.last_move)


class Left(MoveCommand):
    def __init__(self, receiver):
        super().__init__(receiver, -PLAYER_SPEED)


class Right(MoveCommand):
    def __init__(self, receiver):
        super().__init__(receiver, PLAYER_SPEED)


class Quit(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        self.receiver.running = False


class Restart(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        if self.receiver.jogo.ball.dead:
            self.receiver.new_game()
