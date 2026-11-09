from game.entities.plataforma import Plataforma


class PlataformaVitoria(Plataforma):
    def __init__(
        self,
        x: float,
        y: float,
        width: int,
    ) -> None:
        super().__init__(x, y, width, player_mask=15, shared=True)
