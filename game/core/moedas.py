import json
from pathlib import Path


COINS_PATH = Path(__file__).resolve().parents[2] / "coins.json"
# Contadas a partir do último lugar: último 1, penúltimo 2, antepenúltimo 3,
# e o 1.º com 4 jogadores 5. Assim jogar com mais gente dá mais moedas.
# (O modo local não dá moedas.)
COMPETITION_REWARDS_FROM_LAST = (1, 2, 3, 5)


def carregar_moedas() -> int:
    """Moedas guardadas neste computador (0 se ainda não houver ficheiro)."""
    try:
        dados = json.loads(COINS_PATH.read_text(encoding="utf-8"))
        return max(0, int(dados.get("coins", 0)))
    except (OSError, ValueError, AttributeError):
        return 0


def adicionar_moedas(quantidade: int) -> int:
    total = carregar_moedas() + quantidade
    COINS_PATH.write_text(json.dumps({"coins": total}), encoding="utf-8")
    return total


def recompensa_competicao(lugar: int, jogadores: int) -> int:
    """lugar começa em 1: 2 jogadores 2/1, 3 jogadores 3/2/1, 4 jogadores 5/3/2/1."""
    a_contar_do_fim = jogadores - lugar
    indice = min(max(a_contar_do_fim, 0), len(COMPETITION_REWARDS_FROM_LAST) - 1)
    return COMPETITION_REWARDS_FROM_LAST[indice]


def recompensa_coop(jogadores: int) -> int:
    """Cada jogador recebe tantas moedas quantos jogadores houver."""
    return jogadores
