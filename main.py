import sys

from game.engine import EnginePygame


def main() -> None:
    # Uso: python main.py [ip_do_servidor]
    EnginePygame(sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1").run()


if __name__ == "__main__":
    main()
