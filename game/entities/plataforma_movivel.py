import math
import random
from collections.abc import Sequence

from game.entities.plataforma import Plataforma


class PlataformaMovivel(Plataforma):
    def __init__(
        self,
        caminho: Sequence[tuple[float, float]],
        width: int,
        speed: float = 120.0,
        rng: random.Random | None = None,
    ) -> None:
        if len(caminho) < 2:
            raise ValueError("O caminho de uma plataforma móvel precisa de 2 casas.")

        self.caminho = tuple(caminho)
        # Online, rng vem da semente da partida, para todos os PCs a verem
        # começar no mesmo sítio. Em local basta o random do módulo.
        rng = rng or random
        self.indice = rng.randrange(len(self.caminho))
        self.direcao = rng.choice((-1, 1))
        if self.indice == 0 and self.direcao < 0:
            self.direcao = 1
        elif self.indice == len(self.caminho) - 1 and self.direcao > 0:
            self.direcao = -1
        self.alvo = self.indice + self.direcao
        self.speed = speed
        x, y = self.caminho[self.indice]
        super().__init__(x, y, width, player_mask=15, shared=True)

    def update(self, dt: float) -> None:
        self.previous_x = self.x
        self.previous_y = self.y
        distancia_restante = self.speed * max(dt, 0.0)

        while distancia_restante > 0:
            alvo_x, alvo_y = self.caminho[self.alvo]
            dx = alvo_x - self.x
            dy = alvo_y - self.y
            distancia = math.hypot(dx, dy)
            passo = min(distancia_restante, distancia)
            if distancia:
                self.x += dx / distancia * passo
                self.y += dy / distancia * passo
            distancia_restante -= passo

            if passo < distancia:
                break

            self.indice = self.alvo
            if self.indice in (0, len(self.caminho) - 1):
                self.direcao *= -1
            self.alvo = self.indice + self.direcao
