from pathlib import Path

import pygame


# Pasta do projeto, de onde saem todos os caminhos.
ROOT_DIR = Path(__file__).resolve().parents[1]

WORLD_WIDTH = 1024
WORLD_HEIGHT = 576
FPS = 60

# Teclas de cada jogador por omissão (mudam-se no menu Controls).
PLAYER_KEYS = [
    {"left": pygame.K_a, "right": pygame.K_d, "dive": pygame.K_s},
    {"left": pygame.K_LEFT, "right": pygame.K_RIGHT, "dive": pygame.K_DOWN},
    {"left": pygame.K_j, "right": pygame.K_l, "dive": pygame.K_k},
    {"left": pygame.K_KP4, "right": pygame.K_KP6, "dive": pygame.K_KP5},
]
CONTROLLER_DEADZONE = 8000

# Jogadores: quantos, que cor e que velocidade.
MIN_PLAYERS = 2
MAX_PLAYERS = 4
PLAYER_COUNT = 1
PLAYER_SPEED = 380.0
PLAYER_COLORS = (
    (83, 210, 153),
    (91, 166, 255),
    (224, 120, 255),
    (255, 116, 116),
)

# Física da bola.
GRAVITY = 1500.0
BALL_RADIUS = 18
DIVE_SPEED = 1300.0
# Velocidade máxima a cair. O laser só é apanhado se a bola o tocar no fim de
# um frame: a janela é a altura do laser (18) + o diâmetro da bola (36) = 54 px.
# No frame mais longo (33 ms) a 1500 px/s a bola anda 49,5 px, por isso não o
# pode saltar. Fica acima do DIVE_SPEED para o dive continuar a acelerar.
MAX_FALL_SPEED = 1500.0
DIVE_HORIZONTAL_FACTOR = 0.5
HIGH_JUMP_MULT = 1.5

# Contagem inicial e mensagem de GO.
COUNTDOWN_SECONDS = 3.0
GO_MESSAGE_SECONDS = 0.6

# Margens do ecrã a partir das quais a câmara segue a bola.
CAMERA_TOP_THRESHOLD = WORLD_HEIGHT * 0.3
CAMERA_BOTTOM_THRESHOLD = WORLD_HEIGHT * 0.7
CAMERA_LEFT_THRESHOLD = WORLD_WIDTH * 0.3
CAMERA_RIGHT_THRESHOLD = WORLD_WIDTH * 0.7

# Tamanho das células do mapa e das plataformas.
MAP_CELL_WIDTH = 80
MAP_CELL_HEIGHT = 65
MAP_OFFSET_Y = 60
MAP_PLATFORM_INSET = 6
PLATFORM_WIDTH = 110

# Código de cada tipo de plataforma nos ficheiros de mapa.
SHARED_PLATFORM_CODE = 16
START_PLATFORM_CODE = -1
VICTORY_CODE = 17
LASER_CODE = 18
BOUNCY_PLATFORM_CODE = 19
MOVING_PLATFORM_CODE = 20
INVERTED_PLATFORM_CODE = 21
MAX_CODE = INVERTED_PLATFORM_CODE

# Pastas e ficheiros do projeto.
MAPS_DIR = ROOT_DIR / "maps"
DEFAULT_MAP_PATH = MAPS_DIR / "default.csv"
PROJECTS_DIR = ROOT_DIR / "map_projects"
COINS_PATH = ROOT_DIR / "coins.json"
CONTROLS_PATH = ROOT_DIR / "controls.json"
SPRITES_DIR = ROOT_DIR / "sprites" / "final"

# Moedas ganhas por lugar, contadas a partir do último.
COMPETITION_REWARDS_FROM_LAST = (1, 2, 3, 5)

# Aspeto do desenho: fundo, fantasmas, seta de vitória e moeda.
BACKGROUND = (22, 27, 43)
GHOST_ALPHA = 90
VICTORY_ARROW_MARGIN = 26
COIN_SCALE = 3

# Cores do painel de debug.
HITBOX_COLOR = (0, 255, 120)
EDGE_COLOR = (255, 255, 0)
LASER_COLOR = (255, 60, 60)
IGNORED_COLOR = (110, 110, 130)
SWEEP_COLOR = (80, 200, 255)
PATH_COLOR = (80, 200, 255)
BALL_COLOR = (255, 0, 255)
VELOCITY_COLOR = (255, 160, 0)
PANEL_TEXT = (230, 235, 245)

# Posição e tamanho dos campos de texto dos formulários.
FIELD_TOP = 165
FIELD_GAP = 88
FIELD_WIDTH = 380
FIELD_HEIGHT = 50

# Linhas e atualização automática do menu da lista de salas.
MAX_VISIBLE_ROOMS = 5
ROOM_ROW_TOP = 140
ROOM_ROW_HEIGHT = 48
ROOM_ROW_GAP = 10
ROOM_ROW_WIDTH = 600
REFRESH_INTERVAL = 3.0
FIRST_REFRESH_DELAY = 1.0

# Identificação das salas: id, nome, código e tempo até desaparecerem da lista.
ROOM_ID_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
ROOM_ID_LENGTH = 4
ROOM_NAME_LENGTH = 16
ROOM_CODE_LENGTH = 8
ROOM_TIMEOUT = 5.0
ROOM_LIST_MIN_INTERVAL = 1.0

# Endereço multicast onde todos os jogos falam.
GROUP = "239.255.0.1"
PORT = 8081

# Tempos do lobby: presença, host e jogo ocupado.
KEEPALIVE_INTERVAL = 0.5
TIMEOUT = 5.0
BUSY_TIME = 1.5
HOST_WAIT = 2.0

# Quando e quantas vezes a nossa bola é enviada.
BALL_HEARTBEAT = 0.3
EVENT_REPEATS = 3
EVENT_REPEAT_INTERVAL = 0.05
POS_TOLERANCE = 2.0
VX_TOLERANCE = 1.0
VY_TOLERANCE = 5.0

# Como o fantasma suaviza o que recebe.
SMOOTH_TIME = 0.1
SNAP_DISTANCE = 150.0
MAX_STEP = 1 / 60

# Atraso de desenho do fantasma, para os eventos já terem chegado.
MIN_RENDER_DELAY = 0.02
MAX_RENDER_DELAY = 0.25
RENDER_MARGIN = 0.015
JITTER_DECAY = 0.99
MAX_EXTRAPOLATION = 1.0

# Editor de mapas: tamanho das casas no ecrã, painel lateral e limites do mapa.
EDITOR_CELL_WIDTH = 40
EDITOR_CELL_HEIGHT = 32
EDITOR_TOP_BAR = 44
EDITOR_STATUS_BAR = 26
EDITOR_PANEL_WIDTH = 210
EDITOR_SCROLL_SPEED = 600.0
EDITOR_ZOOMS = (0.25, 0.35, 0.5, 0.7, 1.0, 1.4)
EDITOR_SCROLL_MARGIN = 60
EDITOR_UNDO_LIMIT = 100
EDITOR_NEW_COLUMNS = 10
EDITOR_NEW_ROWS = 14
EDITOR_MIN_SIZE = 2
EDITOR_MAX_COLUMNS = 60
EDITOR_MAX_ROWS = 200
PROJECT_NAME_LENGTH = 20
MAX_VISIBLE_PROJECTS = 6
