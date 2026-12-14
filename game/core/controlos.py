"""Teclas de cada jogador, guardadas neste computador em controls.json.

As teclas são números (os códigos das teclas), por isso este módulo não
depende de nenhuma biblioteca gráfica.
"""

import json

from game.constantes import CONTROLS_PATH, PLAYER_KEYS

ACOES = ("left", "right", "dive")


class Controlos:
    def __init__(self) -> None:
        self.repor()

    def repor(self) -> None:
        """Volta às teclas por omissão."""
        # teclas[jogador][ação] = código da tecla
        self.teclas = [dict(teclas) for teclas in PLAYER_KEYS]

    @classmethod
    def carregar(cls) -> "Controlos":
        """Lê o ficheiro; se faltar ou estiver estragado, usa as teclas por omissão."""
        controlos = cls()
        try:
            dados = json.loads(CONTROLS_PATH.read_text(encoding="utf-8"))
            for jogador, teclas in enumerate(dados[: len(controlos.teclas)]):
                for acao in ACOES:
                    controlos.teclas[jogador][acao] = int(teclas[acao])
        except (OSError, ValueError, KeyError, TypeError):
            return cls()
        return controlos

    def guardar(self) -> None:
        CONTROLS_PATH.write_text(json.dumps(self.teclas, indent=2), encoding="utf-8")

    def mudar(self, jogador: int, acao: str, tecla: int) -> None:
        """Dá `tecla` a esta ação. Se já era de outra ação, as duas trocam."""
        antiga = self.teclas[jogador][acao]
        for teclas in self.teclas:
            for outra, valor in teclas.items():
                if valor == tecla:
                    teclas[outra] = antiga
        self.teclas[jogador][acao] = tecla

    def jogador_do_dive(self, tecla: int) -> int | None:
        """Que jogador faz dive com esta tecla (None se nenhum)."""
        for jogador, teclas in enumerate(self.teclas):
            if teclas["dive"] == tecla:
                return jogador
        return None
