from collections.abc import Sequence

from game.entities.laser import Laser
from game.entities.plataforma import Plataforma
from game.entities.plataforma_vitoria import PlataformaVitoria


SHARED_PLATFORM_CODE = 16
VICTORY_CODE = 17
LASER_CODE = 18
MAX_CODE = max(VICTORY_CODE, LASER_CODE)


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
