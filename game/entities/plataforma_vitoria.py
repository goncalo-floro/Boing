from game.entities.plataforma import Plataforma


class PlataformaVitoria(Plataforma):
    """Aterrar nela ganha o jogo."""

    sprite = "victory"
    pode_comecar = False

    def ao_aterrar(self, bola, jogo, topo: float) -> bool:
        bola.y = topo
        jogo.ganhar()
        return True
