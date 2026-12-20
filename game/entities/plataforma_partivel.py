from game.constantes import PLATFORM_WIDTH
from game.entities.plataforma import Plataforma


class PlataformaPartivel(Plataforma):
    """Códigos 1 a 15: só existe para os jogadores do bitmask e parte-se.

    Quando o jogador local (bit 1) a pisa, deixa de existir para ele; o dive
    atravessa a primeira que partir.
    """

    sprite = "default"
    pode_comecar = False

    def __init__(
        self,
        x: float,
        y: float,
        width: int = PLATFORM_WIDTH,
        player_mask: int = 1,
    ) -> None:
        super().__init__(x, y, width)
        self.player_mask = player_mask

    def ao_aterrar(self, bola, jogo, topo: float) -> bool:
        self.player_mask &= ~jogo.bit_jogador
        self.destroyed = self.player_mask == 0
        if bola.pierce():
            return False
        return super().ao_aterrar(bola, jogo, topo)
