PLATFORM_WIDTH = 110


class Plataforma:
    def __init__(
        self,
        x: float,
        y: float,
        width: int = PLATFORM_WIDTH,
        player_mask: int = 1,
    ) -> None:
        self.x = x
        self.y = y
        self.width = width
        self.height = 18
        self.player_mask = player_mask
        self.destroyed = False
