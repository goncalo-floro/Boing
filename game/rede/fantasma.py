import bisect
import math
from dataclasses import dataclass

from game.constantes import (
    JITTER_DECAY,
    MAX_EXTRAPOLATION,
    MAX_RENDER_DELAY,
    MAX_STEP,
    MIN_RENDER_DELAY,
    POS_TOLERANCE,
    RENDER_MARGIN,
    SMOOTH_TIME,
    SNAP_DISTANCE,
    VX_TOLERANCE,
    VY_TOLERANCE,
)
from game.entities.bola import Bola
from game.entities.estados_bola import ESTADOS_POR_NOME, Diving


@dataclass(frozen=True)
class Snapshot:
    """Estado real da bola de um jogador num instante (mensagem "bola").

    seq: número crescente, para ignorar mensagens repetidas ou fora de ordem.
    t: relógio de quem enviou (só se usam diferenças entre valores de t).
    vx: velocidade horizontal medida (já inclui o input e o dive).
    frozen: o jogo de quem enviou não está a correr (contagem, vitória, morte).
    """

    seq: int
    t: float
    x: float
    y: float
    vx: float
    vy: float
    state: str
    frozen: bool

    def fields(self) -> tuple[str, ...]:
        return (
            str(self.seq),
            f"{self.t:.3f}",
            f"{self.x:.1f}",
            f"{self.y:.1f}",
            f"{self.vx:.0f}",
            f"{self.vy:.1f}",
            self.state,
            str(int(self.frozen)),
        )

    @staticmethod
    def from_fields(fields: list[str] | tuple[str, ...]) -> "Snapshot":
        seq, t, x, y, vx, vy, state, frozen = fields
        if state not in ESTADOS_POR_NOME:
            raise ValueError(f"unknown ball state: {state}")
        for numero in (t, x, y, vx, vy):
            if not math.isfinite(float(numero)):  # "nan" ou "inf"
                raise ValueError(f"invalid number: {numero}")
        return Snapshot(
            int(seq),
            float(t),
            float(x),
            float(y),
            float(vx),
            float(vy),
            state,
            frozen == "1",
        )

    def rounded(self) -> "Snapshot":
        """O snapshot tal como chega aos outros (depois de passar a texto)."""
        return Snapshot.from_fields(self.fields())


class ModeloBola:
    """A bola de um jogador prevista a partir de um snapshot (dead reckoning).

    Por dentro é uma Bola verdadeira, por isso cai, faz dive e passa de
    "rising" a "falling" com a mesma física do jogo; só não faz colisões (o
    salto ao aterrar chega como snapshot). Usado por quem envia (a "sombra":
    o que os outros estão a prever de nós) e por quem recebe (o Fantasma).
    """

    def __init__(self, snap: Snapshot) -> None:
        self.bola = Bola(snap.x, snap.y)
        self.apply(snap)

    def apply(self, snap: Snapshot) -> None:
        ball = self.bola
        ball.x = snap.x
        ball.y = snap.y
        ball.velocity_y = snap.vy
        # Sem change_state: o enter() do HighJump voltaria a saltar.
        ball.state = ESTADOS_POR_NOME[snap.state]()
        self.vx = snap.vx
        self.frozen = snap.frozen

    def step(self, dt: float) -> None:
        """Um passo, igual ao que a bola real dá num frame com este dt."""
        if self.frozen:
            return
        self.bola.x += self.vx * dt
        self.bola.update(dt)

    def advance(self, dt: float) -> None:
        """Avança dt segundos, em passos de no máximo MAX_STEP."""
        while dt > 1e-9:
            step = min(dt, MAX_STEP)
            self.step(step)
            dt -= step

    def diverges(self, ball: Bola, vx: float, frozen: bool) -> bool:
        """A bola real já não é o que os outros estão a prever?"""
        mine = self.bola
        return (
            frozen != self.frozen
            or ball.state.name != mine.state.name
            or abs(vx - self.vx) > VX_TOLERANCE
            or abs(ball.velocity_y - mine.velocity_y) > VY_TOLERANCE
            or abs(ball.x - mine.x) > POS_TOLERANCE
            or abs(ball.y - mine.y) > POS_TOLERANCE
        )


class Fantasma:
    """A bola de outro jogador, como a vemos: segue os snapshots que chegam.

    Os snapshots ficam numa fila ordenada pelo relógio de quem os enviou.
    O fantasma mostra esse relógio com um pequeno atraso (render delay):
    quando passa pelo instante de um snapshot, passa a prever a partir
    dele. Se um snapshot chega tarde demais, a diferença entre o que se
    previa e o real não é corrigida de uma vez: fica num offset de desenho
    que vai a zero em ~SMOOTH_TIME.
    """

    def __init__(self, snap: Snapshot, now: float) -> None:
        self.modelo = ModeloBola(snap)
        self._current = snap  # snapshot de onde o modelo está a prever
        self._model_t = snap.t  # relógio do emissor onde o modelo está
        self._pending: list[Snapshot] = []  # mais recentes, ordenados por t
        self._min_offset = now - snap.t
        self._jitter = 0.0
        self._last_now = now
        self.offset_x = 0.0
        self.offset_y = 0.0

    @property
    def draw_x(self) -> float:
        return self.modelo.bola.x + self.offset_x

    @property
    def draw_y(self) -> float:
        return self.modelo.bola.y + self.offset_y

    @property
    def dead(self) -> bool:
        return self.modelo.bola.dead

    @property
    def diving(self) -> bool:
        return isinstance(self.modelo.bola.state, Diving)

    @property
    def render_delay(self) -> float:
        delay = self._jitter + RENDER_MARGIN
        return min(max(delay, MIN_RENDER_DELAY), MAX_RENDER_DELAY)

    def receive(self, snap: Snapshot, now: float) -> None:
        if snap.t <= self._current.t or any(p.seq == snap.seq for p in self._pending):
            return  # repetido, ou mais antigo do que o que já mostramos
        # Os relógios dos dois PCs não coincidem, mas a diferença é fixa: o
        # que passar do pacote mais rápido já visto é atraso da rede.
        offset = now - snap.t
        self._min_offset = min(self._min_offset, offset)
        self._jitter = max(offset - self._min_offset, self._jitter * JITTER_DECAY)
        bisect.insort(self._pending, snap, key=lambda s: s.t)

    def update(self, now: float) -> None:
        wall_dt = max(now - self._last_now, 0.0)
        self._last_now = now
        render_t = now - self._min_offset - self.render_delay

        # Passa pelos snapshots cujo instante já chegou (o último ganha).
        newest = None
        while self._pending and self._pending[0].t <= render_t:
            newest = self._pending.pop(0)
        if newest is not None:
            old_x, old_y = self.draw_x, self.draw_y
            self.modelo.apply(newest)
            self._current = newest
            self._model_t = newest.t
            self._predict_until(render_t)
            error_x = old_x - self.modelo.bola.x
            error_y = old_y - self.modelo.bola.y
            if math.hypot(error_x, error_y) > SNAP_DISTANCE:
                error_x = error_y = 0.0
            self.offset_x = error_x
            self.offset_y = error_y
        else:
            self._predict_until(render_t)

        decay = math.exp(-wall_dt / SMOOTH_TIME)
        self.offset_x *= decay
        self.offset_y *= decay

    def _predict_until(self, render_t: float) -> None:
        target = min(render_t, self._current.t + MAX_EXTRAPOLATION)
        if target > self._model_t:
            self.modelo.advance(target - self._model_t)
            self._model_t = target
