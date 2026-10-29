PLATFORM_WIDTH = 110
PLAYER_COLORS = (
    (83, 210, 153),
    (91, 166, 255),
    (224, 120, 255),
    (255, 116, 116),
)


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
