from game.entities.plataforma import Plataforma


class PlataformaInversa(Plataforma):
    """Só colide por baixo: a bola, a subir, bate nela e ressalta para baixo."""

    sprite = "inverse"
    colide_por_cima = False
    colide_por_baixo = True

    def ao_bater_por_baixo(self, bola, jogo, base: float) -> None:
        bola.y = base
        bola.velocity_y = abs(bola.velocity_y)
