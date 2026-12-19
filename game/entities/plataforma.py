from game.constantes import PLATFORM_WIDTH


class Plataforma:
    """Plataforma base (código 16): existe para todos e nunca se parte.

    Os outros tipos herdam desta e só reescrevem o que muda. O Jogo deteta
    as colisões e chama os ganchos (ao_aterrar, ao_bater_por_baixo,
    ao_tocar), sem perguntar o tipo.
    """

    sprite = "unbreakable"
    colide_por_cima = True
    colide_por_baixo = False
    inicial = False
    pode_comecar = True
    multiplicador_salto = 1.0

    def __init__(self, x: float, y: float, width: int = PLATFORM_WIDTH) -> None:
        self.x = x
        self.y = y
        self.previous_x = x
        self.previous_y = y
        self.width = width
        self.height = 18
        self.player_mask = 15
        self.destroyed = False

    def update(self, dt: float) -> None:
        """Update Method: as plataformas fixas não fazem nada."""

    def ao_aterrar(self, bola, jogo, topo: float) -> bool:
        """A bola caiu em cima desta plataforma (topo: y do centro da bola).

        Devolve False se a bola a atravessou (dive), True se ficou nela.
        """
        bola.y = topo
        bola.land(self.multiplicador_salto)
        return True

    def ao_bater_por_baixo(self, bola, jogo, base: float) -> None:
        """A bola, a subir, bateu na aresta de baixo (só se colide_por_baixo)."""

    def ao_tocar(self, bola, jogo) -> None:
        """A bola toca nesta plataforma (em qualquer parte)."""
