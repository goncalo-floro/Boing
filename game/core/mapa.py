from collections.abc import Sequence
from os import PathLike

import pygame

from game.entities.laser import Laser
from game.entities.plataforma import Plataforma
from game.entities.plataforma_vitoria import PlataformaVitoria


SHARED_PLATFORM_CODE = 16
VICTORY_CODE = 17
LASER_CODE = 18
MAX_CODE = max(VICTORY_CODE, LASER_CODE)

# Cada píxel do BMP é uma célula do mapa. As cores têm de ser exatas:
#   branco (255, 255, 255)      -> vazio
#   azul   (0, 0, máscara * 17) -> plataforma dos jogadores da máscara (1-15)
#   cinza  (128, 128, 128)      -> plataforma comum
#   amarelo (255, 255, 0)       -> plataforma de vitória
#   vermelho (255, 0, 0)        -> laser
CORES_MAPA: dict[tuple[int, int, int], int] = {
    (255, 255, 255): 0,
    (128, 128, 128): SHARED_PLATFORM_CODE,
    (255, 255, 0): VICTORY_CODE,
    (255, 0, 0): LASER_CODE,
    **{(0, 0, mascara * 17): mascara for mascara in range(1, 16)},
}


def carregar_mapa_bmp(caminho: str | PathLike[str]) -> list[list[int]]:
    """Converte um ficheiro BMP numa grelha de códigos aceite por ler_mapa."""
    imagem = pygame.image.load(caminho)
    largura, altura = imagem.get_size()

    dados = []
    for linha in range(altura):
        celulas = []
        for coluna in range(largura):
            r, g, b, *_ = imagem.get_at((coluna, linha))
            try:
                celulas.append(CORES_MAPA[(r, g, b)])
            except KeyError:
                raise ValueError(
                    f"Cor desconhecida {(r, g, b)} no píxel ({coluna}, {linha}) "
                    f"de {caminho}."
                ) from None
        dados.append(celulas)
    return dados


def ler_mapa(
    dados: Sequence[Sequence[int]],
    largura_celula: int,
    altura_celula: int,
    *,
    deslocamento_y: int = 0,
    margem_plataforma: int = 0,
) -> list[Plataforma]:
    if not dados or not dados[0]:
        raise ValueError("O mapa não pode estar vazio.")
    if largura_celula <= 0 or altura_celula <= 0:
        raise ValueError("As dimensões das células têm de ser positivas.")
    if margem_plataforma < 0 or margem_plataforma * 2 >= largura_celula:
        raise ValueError("A margem da plataforma não cabe na célula.")

    largura_mapa = len(dados[0])
    plataformas = []
    for linha, celulas in enumerate(dados):
        if len(celulas) != largura_mapa:
            raise ValueError("Todas as linhas do mapa têm de ter a mesma largura.")

        for coluna, mascara in enumerate(celulas):
            if type(mascara) is not int or not 0 <= mascara <= MAX_CODE:
                raise ValueError(
                    f"Cada célula do mapa tem de ser um número entre 0 e {MAX_CODE}."
                )
            if mascara == 0:
                continue

            x = coluna * largura_celula + margem_plataforma
            y = deslocamento_y + linha * altura_celula
            largura = largura_celula - margem_plataforma * 2
            if mascara == LASER_CODE:
                plataforma = Laser(x, y, largura)
            elif mascara == VICTORY_CODE:
                plataforma = PlataformaVitoria(x, y, largura)
            else:
                partilhada = mascara == SHARED_PLATFORM_CODE
                plataforma = Plataforma(
                    x,
                    y,
                    largura,
                    15 if partilhada else mascara,
                    shared=partilhada,
                )
            plataformas.append(plataforma)

    return plataformas
