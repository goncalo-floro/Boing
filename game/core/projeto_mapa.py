from dataclasses import dataclass, field
from pathlib import Path

from game.constantes import (
    EDITOR_MAX_COLUMNS,
    EDITOR_MAX_ROWS,
    EDITOR_MIN_SIZE,
    MAP_CELL_HEIGHT,
    MAP_CELL_WIDTH,
    MAP_OFFSET_Y,
    MAP_PLATFORM_INSET,
    MAPS_DIR,
    MOVING_PLATFORM_CODE,
    PROJECTS_DIR,
    START_PLATFORM_CODE,
    VICTORY_CODE,
)
from game.core.mapa import (
    caminho_movel_invalido,
    carregar_dados_mapa,
    componentes_moveis,
    ler_mapa,
    plataforma_de_inicio,
)

MODES = ("competition", "coop")
# Códigos que só podem aparecer uma vez no mapa (e são obrigatórios).
UNICAS = {
    START_PLATFORM_CODE: "inicial (Start, -1)",
    VICTORY_CODE: "de vitória (Victory, 17)",
}
ALL_PLAYERS = 15  # máscara com os 4 jogadores


def nome_projeto_aceita(char: str) -> bool:
    """Carateres que um nome de projeto pode ter.

    O nome passa a nome de ficheiro e é anunciado na rede quando o mapa é
    usado numa sala, por isso ficam de fora "," e ":" (e tudo o que não é
    seguro num nome de ficheiro).
    """
    return char.isalnum() or char in "_- "


@dataclass
class Problemas:
    """O que impede o mapa de ser exportado, e as casas onde está o problema."""

    mensagens: list[str] = field(default_factory=list)
    casas: set[tuple[int, int]] = field(default_factory=set)

    @property
    def ok(self) -> bool:
        return not self.mensagens


@dataclass
class ProjetoMapa:
    """Um mapa em construção no editor.

    Guarda-se em map_projects/<nome>.csv, no mesmo formato dos mapas do
    jogo; só vai para maps/ (e passa a dar para jogar) quando é exportado.
    """

    nome: str
    modo: str
    celulas: list[list[int]]

    @classmethod
    def novo(cls, nome: str, modo: str, colunas: int, linhas: int) -> "ProjetoMapa":
        celulas = [[0] * colunas for _ in range(linhas)]
        # Um ponto de partida para o mapa já nascer com uma regra cumprida.
        celulas[-1][0] = START_PLATFORM_CODE
        return cls(nome, modo, celulas)

    @classmethod
    def carregar(cls, caminho: Path) -> "ProjetoMapa":
        dados = carregar_dados_mapa(caminho)
        return cls(caminho.stem, dados.modo, [list(linha) for linha in dados.celulas])

    @property
    def caminho(self) -> Path:
        return PROJECTS_DIR / f"{self.nome}.csv"

    @property
    def caminho_exportado(self) -> Path:
        return MAPS_DIR / f"{self.nome}.csv"

    @property
    def colunas(self) -> int:
        return len(self.celulas[0])

    @property
    def linhas(self) -> int:
        return len(self.celulas)

    @property
    def descricao(self) -> str:
        # A primeira linha do CSV: o jogo só procura "competition" nela.
        return f"{self.modo}, 4 players"

    def texto_csv(self) -> str:
        linhas = [self.descricao, *(",".join(map(str, linha)) for linha in self.celulas)]
        return "\n".join(linhas) + "\n"

    def copia_celulas(self) -> tuple[tuple[int, ...], ...]:
        return tuple(tuple(linha) for linha in self.celulas)

    # --- Edição -------------------------------------------------------------

    def pintar(self, linha: int, coluna: int, codigo: int) -> list[tuple[int, int, int]]:
        """Põe um código numa casa.

        Devolve as casas que mudaram, como (linha, coluna, código anterior):
        é o que o editor precisa para desfazer. Vazia se nada mudou.
        """
        anterior = self.celulas[linha][coluna]
        if anterior == codigo:
            return []
        mudadas = [(linha, coluna, anterior)]
        if codigo in UNICAS:
            # Só pode haver uma inicial e uma de vitória: a nova substitui a antiga.
            for l, celulas in enumerate(self.celulas):
                for c, valor in enumerate(celulas):
                    if valor == codigo:
                        celulas[c] = 0
                        mudadas.append((l, c, valor))
        self.celulas[linha][coluna] = codigo
        return mudadas

    def mudar_colunas(self, delta: int) -> bool:
        """Acrescenta/tira colunas à direita."""
        novo = self.colunas + delta
        if not EDITOR_MIN_SIZE <= novo <= EDITOR_MAX_COLUMNS:
            return False
        for linha in self.celulas:
            if delta > 0:
                linha.extend([0] * delta)
            else:
                del linha[novo:]
        return True

    def mudar_linhas(self, delta: int) -> bool:
        """Acrescenta/tira linhas no topo (a partida fica em baixo, como no jogo)."""
        novo = self.linhas + delta
        if not EDITOR_MIN_SIZE <= novo <= EDITOR_MAX_ROWS:
            return False
        if delta > 0:
            self.celulas[:0] = [[0] * self.colunas for _ in range(delta)]
        else:
            del self.celulas[:-delta]
        return True

    # --- Regras -------------------------------------------------------------

    def problemas(self) -> Problemas:
        """As mesmas regras que o jogo aplica ao carregar um mapa, e ainda
        exatamente uma plataforma inicial e uma de vitória."""""
        problemas = Problemas()

        moveis = [
            (linha, coluna)
            for linha, celulas in enumerate(self.celulas)
            for coluna, codigo in enumerate(celulas)
            if codigo == MOVING_PLATFORM_CODE
        ]
        for componente in componentes_moveis(moveis):
            erro = caminho_movel_invalido(componente)
            if erro is not None:
                problemas.casas |= componente
                if erro not in problemas.mensagens:
                    problemas.mensagens.append(erro)

        # Exatamente uma plataforma inicial e uma de vitória.
        for codigo_unico, nome in UNICAS.items():
            casas = [
                (linha, coluna)
                for linha, celulas in enumerate(self.celulas)
                for coluna, codigo in enumerate(celulas)
                if codigo == codigo_unico
            ]
            if not casas:
                problemas.mensagens.append(f"O mapa precisa de uma plataforma {nome}.")
            elif len(casas) > 1:
                problemas.casas.update(casas)
                problemas.mensagens.append(f"O mapa só pode ter uma plataforma {nome}.")

        if not problemas.casas:
            # Os caminhos estão bons: o resto é o que o jogo verifica ao abrir.
            try:
                plataformas = ler_mapa(
                    self.celulas,
                    MAP_CELL_WIDTH,
                    MAP_CELL_HEIGHT,
                    deslocamento_y=MAP_OFFSET_Y,
                    margem_plataforma=MAP_PLATFORM_INSET,
                )
                plataforma_de_inicio(plataformas)
            except ValueError as erro:
                problemas.mensagens.insert(0, str(erro))
        return problemas

    # --- Ficheiros ----------------------------------------------------------

    def guardar(self) -> None:
        PROJECTS_DIR.mkdir(exist_ok=True)
        self.caminho.write_text(self.texto_csv(), encoding="utf-8")

    def exportar(self) -> Path:
        """Escreve o mapa em maps/, onde o modo local e as salas o encontram."""
        problemas = self.problemas()
        if not problemas.ok:
            raise ValueError(problemas.mensagens[0])
        MAPS_DIR.mkdir(exist_ok=True)
        self.caminho_exportado.write_text(self.texto_csv(), encoding="utf-8")
        return self.caminho_exportado

    def exportacao_substitui_outro(self) -> bool:
        """True se exportar vai apagar um mapa diferente que já está em maps/."""
        destino = self.caminho_exportado
        if not destino.exists():
            return False
        try:
            return destino.read_text(encoding="utf-8") != self.texto_csv()
        except OSError:
            return True


def listar_projetos() -> list[Path]:
    """Projetos guardados, o mais recente primeiro."""
    if not PROJECTS_DIR.is_dir():
        return []
    return sorted(
        PROJECTS_DIR.glob("*.csv"),
        key=lambda caminho: caminho.stat().st_mtime,
        reverse=True,
    )
