"""Teclas do jogador, guardadas neste computador em controls.json.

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
        # teclas[ação] = código da tecla
        self.teclas = dict(PLAYER_KEYS)

    @classmethod
    def carregar(cls) -> "Controlos":
        """Lê o ficheiro; se faltar ou estiver estragado, usa as teclas por omissão."""
        controlos = cls()
        try:
            dados = json.loads(CONTROLS_PATH.read_text(encoding="utf-8"))
            for acao in ACOES:
                controlos.teclas[acao] = int(dados[acao])
        except (OSError, ValueError, KeyError, TypeError):
            return cls()
        return controlos

    def guardar(self) -> None:
        CONTROLS_PATH.write_text(json.dumps(self.teclas, indent=2), encoding="utf-8")

    def mudar(self, acao: str, tecla: int) -> None:
        """Dá `tecla` a esta ação. Se já era de outra ação, as duas trocam."""
        antiga = self.teclas[acao]
        for outra, valor in self.teclas.items():
            if valor == tecla:
                self.teclas[outra] = antiga
        self.teclas[acao] = tecla
