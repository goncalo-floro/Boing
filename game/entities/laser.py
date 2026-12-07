from game.entities.plataforma import Plataforma


class Laser(Plataforma):
    """Não se aterra nele: tocar-lhe em qualquer parte mata."""

    sprite = "laser"
    colide_por_cima = False
    pode_comecar = False

    def ao_tocar(self, bola, jogo) -> None:
        bola.dead = True
