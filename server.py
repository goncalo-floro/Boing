from socket import *
import threading
import time

PORT = 8080
MIN_PLAYERS = 2
MAX_PLAYERS = 4
TIMEOUT = 5.0  # segundos sem mensagens até o jogador ser removido

s = socket(AF_INET, SOCK_DGRAM)
s.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
s.bind(("0.0.0.0", PORT))
print(f"[SERVER] Listening for UDP packets on port {PORT}...")

lock = threading.Lock()
client_ids = {}  # addr -> id do jogador (1-4)
last_seen = {}  # addr -> instante da última mensagem
positions = {}  # id -> (x, y, dead, estado da bola)
finish_times = {}  # id -> segundos que demorou a chegar ao fim
started = False
ended = False


def reset_to_lobby():
  global started, ended
  started = ended = False
  positions.clear()
  finish_times.clear()


def free_id():
  used = set(client_ids.values())
  return next(i for i in range(1, MAX_PLAYERS + 1) if i not in used)


def remove_client(addr):
  player_id = client_ids.pop(addr)
  last_seen.pop(addr, None)
  positions.pop(player_id, None)
  print(f"[SERVER] Player {player_id} disconnected ({addr[0]})")


def handle_message(msg, addr):
  global started
  if msg == "hello":
    if addr not in client_ids:
      if started or len(client_ids) >= MAX_PLAYERS:
        s.sendto(b"full\n", addr)
        return
      client_ids[addr] = free_id()
      print(f"[SERVER] Player {client_ids[addr]} connected ({addr[0]})")
    s.sendto(f"id:{client_ids[addr]}\n".encode(), addr)
  elif addr not in client_ids:
    return
  elif msg == "start":
    if not started and len(client_ids) >= MIN_PLAYERS:
      started = True
      print(f"[SERVER] Game started with {len(client_ids)} player(s)!")
  elif msg == "bye":
    remove_client(addr)
  elif msg == "restart":
    if ended:
      reset_to_lobby()
      print("[SERVER] Back to the lobby.")
  elif msg.startswith("fin:"):
    try:
      finish_times.setdefault(client_ids[addr], float(msg[4:]))
    except ValueError:
      pass
  elif msg.startswith("pos:"):
    try:
      # O 4º campo (estado da bola) é opcional para aceitar clientes antigos.
      x, y, dead, *rest = msg[4:].split(",")
      ball_state = rest[0] if rest else ""
      positions[client_ids[addr]] = (
        round(float(x)), round(float(y)), int(dead), ball_state
      )
    except ValueError:
      pass


def receive_messages():
  while True:
    try:
      data, addr = s.recvfrom(1024)
    except OSError:
      # No Windows, um cliente que fechou provoca ConnectionResetError.
      continue
    with lock:
      for msg in data.decode(errors="ignore").splitlines():
        handle_message(msg, addr)
      if addr in client_ids:
        last_seen[addr] = time.perf_counter()


threading.Thread(target=receive_messages, daemon=True).start()

while True:
  frame_start = time.perf_counter()
  with lock:
    for addr in [a for a, t in last_seen.items() if frame_start - t > TIMEOUT]:
      remove_client(addr)
    if started and not client_ids:
      reset_to_lobby()
      print("[SERVER] Everyone left, back to the lobby.")
    if started and not ended and all(
      pid in finish_times for pid in client_ids.values()
    ):
      ended = True
      print("[SERVER] Everyone finished!")

    if ended:
      state = "end:" + ";".join(
        f"{pid},{t:.2f}"
        for pid, t in sorted(finish_times.items(), key=lambda item: item[1])
      )
    elif started:
      state = "state:" + ";".join(
        f"{pid},{x},{y},{dead},{ball_state}"
        for pid, (x, y, dead, ball_state) in positions.items()
      )
    else:
      state = "lobby:" + ",".join(str(pid) for pid in sorted(client_ids.values()))
    addrs = list(client_ids)

  for addr in addrs:
    try:
      s.sendto(f"{state}\n".encode(), addr)
    except OSError:
      pass
  elapsed = time.perf_counter() - frame_start
  time.sleep(max(0, 1 / 30 - elapsed))
