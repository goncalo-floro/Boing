class Estado:
    def __init__(self, engine) -> None:
        self.engine = engine

    def enter(self) -> None:
        pass

    def exit(self) -> None:
        pass

    def pause(self) -> None:
        pass

    def resume(self) -> None:
        pass

    def update(self, dt: float, eventos: list) -> None:
        """Avança o estado; `eventos` são os eventos do frame, lidos pelo motor."""
        raise NotImplementedError("Subclasses must implement this method.")

    def draw(self) -> None:
        raise NotImplementedError("Subclasses must implement this method.")
