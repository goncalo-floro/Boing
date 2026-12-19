from game.entities.plataforma import Plataforma


class PlataformaSaltitante(Plataforma):
    """Faz a bola saltar mais alto."""

    sprite = "jumper"
    multiplicador_salto = 1.5
