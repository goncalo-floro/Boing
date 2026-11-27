"""Colisões círculo-retângulo feitas só com matemática (sem depender do pygame),
para a lógica do jogo poder ser reaproveitada noutra engine."""

import math


def circulo_intersecta_retangulo(
    cx: float,
    cy: float,
    raio: float,
    left: float,
    top: float,
    width: float,
    height: float,
) -> bool:
    """True se o círculo (cx, cy, raio) toca o retângulo."""
    mais_proximo_x = min(max(cx, left), left + width)
    mais_proximo_y = min(max(cy, top), top + height)
    dx = cx - mais_proximo_x
    dy = cy - mais_proximo_y
    return dx * dx + dy * dy <= raio * raio


def alcance_vertical(cx: float, raio: float, left: float, right: float) -> float | None:
    """Quanto o círculo se estende na vertical (a partir do centro) sobre o
    segmento horizontal [left, right].

    Se o centro está por cima do segmento devolve o raio; se está ao lado,
    devolve a altura do círculo na aresta mais próxima (contacto no canto).
    Devolve None se o círculo nem chega ao segmento.
    """
    if left <= cx <= right:
        return raio
    dx = left - cx if cx < left else cx - right
    if dx >= raio:
        return None
    return math.sqrt(raio * raio - dx * dx)
