import queue
import socket
import struct
import threading
from collections.abc import Iterator

from game.rede.mensagem import Mensagem


# Endereço da gama "administratively scoped" (239.255.x.x), própria para LAN.
GROUP = "239.255.0.1"
PORT = 8081


class Ligacao:
    """Socket multicast: envia e recebe Mensagens, sem saber nada do jogo.

    A thread de receção só põe as mensagens numa fila (Event Queue); quem
    as lê é a thread do jogo, através de received(), uma vez por frame.
    """

    def __init__(self) -> None:
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        # Permite vários jogos no mesmo PC, todos à escuta na mesma porta.
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("", PORT))
        # TTL 1: os pacotes não passam do primeiro router (fica na rede local).
        self.sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
        membership = struct.pack(
            "4s4s", socket.inet_aton(GROUP), socket.inet_aton("0.0.0.0")
        )
        self.sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, membership)
        self._inbox: queue.Queue[Mensagem] = queue.Queue()
        threading.Thread(target=self._receive, daemon=True).start()

    def send(self, msg: Mensagem) -> None:
        try:
            self.sock.sendto(msg.encode(), (GROUP, PORT))
        except OSError:
            pass

    def received(self) -> Iterator[Mensagem]:
        """Esvazia a fila: devolve as mensagens que chegaram desde o último frame."""
        while True:
            try:
                yield self._inbox.get_nowait()
            except queue.Empty:
                return

    def close(self) -> None:
        self.sock.close()

    def _receive(self) -> None:
        while True:
            try:
                data, _ = self.sock.recvfrom(4096)
            except ConnectionResetError:
                continue  # Windows: erro ICMP de um envio anterior
            except OSError:
                break  # socket fechado

            for line in data.decode(errors="ignore").splitlines():
                self._inbox.put(Mensagem.decode(line))
