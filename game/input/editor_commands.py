"""Comandos do editor de mapas, que sabem desfazer-se, e o seu histórico."""

from collections.abc import Callable

from game.core.projeto_mapa import ProjetoMapa
from game.input.command import Command


class UndoableCommand(Command):
    """Comando que se pode desfazer.

    execute() devolve False se não mudou nada (e então não vai para o
    histórico). Chamá-lo outra vez depois de undo() refaz a alteração.
    """

    def execute(self, dt: float = 0.0) -> bool:
        raise NotImplementedError("Subclasses must implement this method.")

    def undo(self) -> None:
        raise NotImplementedError("Subclasses must implement this method.")


class PaintCell(UndoableCommand):
    def __init__(self, receiver: ProjetoMapa, linha: int, coluna: int, codigo: int):
        self.receiver = receiver
        self.linha = linha
        self.coluna = coluna
        self.codigo = codigo
        # Pode ser mais do que uma casa: a Start e a Victory são únicas, por
        # isso pintar uma nova apaga a antiga.
        self.anteriores: list[tuple[int, int, int]] = []

    def execute(self, dt: float = 0.0) -> bool:
        self.anteriores = self.receiver.pintar(self.linha, self.coluna, self.codigo)
        return bool(self.anteriores)

    def undo(self) -> None:
        for linha, coluna, codigo in self.anteriores:
            self.receiver.celulas[linha][coluna] = codigo


class Stroke(UndoableCommand):
    """Um arrasto do rato: várias casas pintadas que se desfazem de uma vez."""

    def __init__(self) -> None:
        self.commands: list[PaintCell] = []

    def paint(self, command: PaintCell) -> bool:
        """Pinta já a casa (vê-se durante o arrasto) e junta-a ao traço."""
        if not command.execute():
            return False
        self.commands.append(command)
        return True

    def execute(self, dt: float = 0.0) -> bool:
        for command in self.commands:
            command.execute(dt)
        return bool(self.commands)

    def undo(self) -> None:
        for command in reversed(self.commands):
            command.undo()


class ResizeMap(UndoableCommand):
    def __init__(
        self, receiver: ProjetoMapa, change: Callable[[int], bool], delta: int
    ):
        self.receiver = receiver
        self.change = change  # receiver.mudar_colunas ou receiver.mudar_linhas
        self.delta = delta
        self.anteriores: list[list[int]] = []

    def execute(self, dt: float = 0.0) -> bool:
        # Encolher apaga casas: guarda-se o mapa para as poder repor.
        self.anteriores = [list(linha) for linha in self.receiver.celulas]
        return self.change(self.delta)

    def undo(self) -> None:
        self.receiver.celulas = self.anteriores


class CommandHistory:
    """Os últimos comandos feitos (undo) e os desfeitos (redo)."""

    def __init__(self, limit: int) -> None:
        self.limit = limit
        self.done: list[UndoableCommand] = []
        self.undone: list[UndoableCommand] = []

    def execute(self, command: UndoableCommand) -> bool:
        if not command.execute():
            return False
        self.add(command)
        return True

    def add(self, command: UndoableCommand) -> None:
        """Regista um comando já executado."""
        self.done.append(command)
        del self.done[: -self.limit]
        # Uma alteração nova deita fora o que havia para refazer.
        self.undone.clear()

    def undo(self) -> bool:
        if not self.done:
            return False
        command = self.done.pop()
        command.undo()
        self.undone.append(command)
        return True

    def redo(self) -> bool:
        if not self.undone:
            return False
        command = self.undone.pop()
        command.execute()
        self.done.append(command)
        return True
