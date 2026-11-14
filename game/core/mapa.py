import csv
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from game.entities.laser import Laser
from game.entities.plataforma_movivel import PlataformaMovivel
from game.entities.plataforma import Plataforma
from game.entities.plataforma_inicial import PlataformaInicial
from game.entities.plataforma_inversa import PlataformaInversa
from game.entities.plataforma_saltitante import PlataformaSaltitante
from game.entities.plataforma_vitoria import PlataformaVitoria


SHARED_PLATFORM_CODE = 16
START_PLATFORM_CODE = -1
VICTORY_CODE = 17
LASER_CODE = 18
BOUNCY_PLATFORM_CODE = 19
MOVING_PLATFORM_CODE = 20
INVERTED_PLATFORM_CODE = 21
MAX_CODE = INVERTED_PLATFORM_CODE
DEFAULT_MAP_PATH = Path(__file__).resolve().parents[2] / "maps" / "default.csv"


@dataclass(frozen=True)
class DadosMapa:
    descricao: str
    celulas: tuple[tuple[int, ...], ...]

    @property
    def modo(self) -> str:
        return "competition" if "competition" in self.descricao.casefold() else "coop"


def carregar_dados_mapa(caminho: str | Path) -> DadosMapa:
    linhas = []
    with Path(caminho).open(encoding="utf-8", newline="") as ficheiro:
        leitor = csv.reader(ficheiro)
        descricao = ", ".join(
            celula.strip() for celula in next(leitor, []) if celula.strip()
        )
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
                if codigo != START_PLATFORM_CODE and not 0 <= codigo <= MAX_CODE:
                    raise ValueError(
                        f"Código inválido na linha {numero_linha}, "
                        f"coluna {numero_coluna}: {codigo}. Use -1 ou um código "
                        f"entre 0 e {MAX_CODE}."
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

    return DadosMapa(descricao, tuple(linhas))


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
    celulas_moveis = []
    for linha, celulas in enumerate(dados):
        if len(celulas) != largura_mapa:
            raise ValueError("Todas as linhas do mapa têm de ter a mesma largura.")

        for coluna, mascara in enumerate(celulas):
            if type(mascara) is not int or (
                mascara != START_PLATFORM_CODE and not 0 <= mascara <= MAX_CODE
            ):
                raise ValueError(
                    f"Cada célula do mapa tem de ser -1 ou um número entre "
                    f"0 e {MAX_CODE}."
                )
            if mascara == 0:
                continue

            x = coluna * largura_celula + margem_plataforma
            y = deslocamento_y + linha * altura_celula
            largura = largura_celula - margem_plataforma * 2
            if mascara == START_PLATFORM_CODE:
                plataforma = PlataformaInicial(x, y, largura)
            elif mascara == INVERTED_PLATFORM_CODE:
                plataforma = PlataformaInversa(x, y, largura)
            elif mascara == LASER_CODE:
                plataforma = Laser(x, y, largura)
            elif mascara == VICTORY_CODE:
                plataforma = PlataformaVitoria(x, y, largura)
            elif mascara == BOUNCY_PLATFORM_CODE:
                plataforma = PlataformaSaltitante(x, y, largura)
            elif mascara == MOVING_PLATFORM_CODE:
                celulas_moveis.append((linha, coluna))
                continue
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

    for caminho in _agrupar_caminhos_moveis(celulas_moveis):
        posicoes = [
            (
                coluna * largura_celula + margem_plataforma,
                deslocamento_y + linha * altura_celula,
            )
            for linha, coluna in caminho
        ]
        plataformas.append(PlataformaMovivel(posicoes, largura))

    return plataformas


def _agrupar_caminhos_moveis(
    celulas: Sequence[tuple[int, int]],
) -> list[tuple[tuple[int, int], ...]]:
    restantes = set(celulas)
    caminhos = []
    while restantes:
        inicio = restantes.pop()
        componente = {inicio}
        pendentes = [inicio]
        while pendentes:
            linha, coluna = pendentes.pop()
            vizinhos = (
                (linha - 1, coluna),
                (linha + 1, coluna),
                (linha, coluna - 1),
                (linha, coluna + 1),
            )
            for vizinho in vizinhos:
                if vizinho in restantes:
                    restantes.remove(vizinho)
                    componente.add(vizinho)
                    pendentes.append(vizinho)

        linhas = {linha for linha, _ in componente}
        colunas = {coluna for _, coluna in componente}
        if len(componente) < 2:
            raise ValueError("Cada caminho móvel precisa de pelo menos 2 casas.")
        if len(linhas) == 1:
            caminho = tuple(sorted(componente, key=lambda celula: celula[1]))
        elif len(colunas) == 1:
            caminho = tuple(sorted(componente))
        else:
            raise ValueError(
                "Cada caminho móvel tem de ser uma linha reta horizontal ou vertical."
            )
        caminhos.append(caminho)

    return caminhos
