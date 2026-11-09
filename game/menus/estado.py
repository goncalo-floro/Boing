class Estado:
    def __init__(self, engine) -> None:
        self.engine = engine

    def enter(self) -> None:
        pass

    def update(self, dt: float) -> None:
        raise NotImplementedError("Subclasses must implement this method.")

    def draw(self) -> None:
        raise NotImplementedError("Subclasses must implement this method.")
