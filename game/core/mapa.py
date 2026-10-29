from collections.abc import Sequence

from game.entities.plataforma import Plataforma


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
            if type(mascara) is not int or not 0 <= mascara <= 15:
                raise ValueError("Cada célula do mapa tem de ser um número entre 0 e 15.")
            if mascara == 0:
                continue

            plataformas.append(
                Plataforma(
                    coluna * largura_celula + margem_plataforma,
                    deslocamento_y + linha * altura_celula,
                    largura_celula - margem_plataforma * 2,
                    mascara,
                )
            )

    return plataformas
