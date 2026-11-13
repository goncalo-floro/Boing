import csv
from collections.abc import Sequence
from pathlib import Path

from game.entities.laser import Laser
from game.entities.plataforma import Plataforma
from game.entities.plataforma_vitoria import PlataformaVitoria


SHARED_PLATFORM_CODE = 16
VICTORY_CODE = 17
LASER_CODE = 18
MAX_CODE = max(VICTORY_CODE, LASER_CODE)
DEFAULT_MAP_PATH = Path(__file__).resolve().parents[2] / "maps" / "default.csv"


def carregar_dados_mapa(caminho: str | Path) -> tuple[tuple[int, ...], ...]:
    linhas = []
    with Path(caminho).open(encoding="utf-8", newline="") as ficheiro:
        leitor = csv.reader(ficheiro)
        next(leitor, None)
        for numero_linha, celulas in enumerate(leitor, start=2):
            if not celulas:
                continue

            linha = []
            for numero_coluna, valor in enumerate(celulas, start=1):
                try:
                    codigo = int(valor.strip())
                except ValueError as erro:
                    raise ValueError(
                        f"Código inválido na linha {numero_linha}, "
                        f"coluna {numero_coluna}: {valor!r}."
                    ) from erro
                if not 0 <= codigo <= MAX_CODE:
                    raise ValueError(
                        f"Código fora do intervalo 0-{MAX_CODE} na linha "
                        f"{numero_linha}, coluna {numero_coluna}: {codigo}."
                    )
                linha.append(codigo)

            linhas.append(tuple(linha))

    if not linhas or not linhas[0]:
        raise ValueError("O ficheiro CSV do mapa está vazio.")

    largura = len(linhas[0])
    for numero_linha, linha in enumerate(linhas, start=2):
        if len(linha) != largura:
            raise ValueError(
                f"A linha {numero_linha} tem {len(linha)} células; "
                f"eram esperadas {largura}."
            )

    return tuple(linhas)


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
