from game.constantes import DEFAULT_MAP_PATH, PLAYER_SPEED


class Command:
    def execute(self, dt):
        raise NotImplementedError("Subclasses must implement this method.")

    def undo(self):
        raise NotImplementedError("Subclasses must implement this method.")


class MoveCommand(Command):
    def __init__(self, receiver, speed):
        self.receiver = receiver
        self.speed = speed
        self.last_move = 0.0

    def execute(self, dt):
        self.last_move = self.speed * dt
        self.receiver.move(self.last_move)

    def undo(self):
        self.receiver.move(-self.last_move)


class Left(MoveCommand):
    def __init__(self, receiver):
        super().__init__(receiver, -PLAYER_SPEED)


class Right(MoveCommand):
    def __init__(self, receiver):
        super().__init__(receiver, PLAYER_SPEED)


class Dive(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        self.receiver.dive()


class Quit(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        self.receiver.running = False


class Restart(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        if self.receiver.jogo.ball.dead or self.receiver.jogo.won:
            
            self.receiver.new_game(countdown=0)


class PauseGame(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        from game.menus.jogo import PlayingState
        from game.menus.pause import PauseState

        engine = self.receiver
        if not isinstance(engine.state, PlayingState):
            return
        # Em local, morrer/ganhar já leva ao ecrã de resultado.
        if not engine.online and (engine.jogo.ball.dead or engine.jogo.won):
            return
        engine.push_state(PauseState(engine))


class ResumeGame(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        self.receiver.pop_state()


class SelectOnlineMode(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        try:
            self.receiver.start_online()
        except OSError as error:
            self.receiver.state.error_message = (
                f"Could not start online mode: {error}"
            )


class SelectLocalMap(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        try:
            import tkinter as tk
            from tkinter import filedialog
        except ImportError as error:
            self.receiver.state.error_message = (
                f"Could not open the file picker: {error}"
            )
            return

        try:
            root = tk.Tk()
            root.withdraw()
            try:
                map_path = filedialog.askopenfilename(
                    parent=root,
                    title="Select a map",
                    filetypes=(
                        ("CSV files", "*.csv"),
                        ("All files", "*.*"),
                    ),
                )
            finally:
                root.destroy()
        except tk.TclError as error:
            self.receiver.state.error_message = (
                f"Could not open the file picker: {error}"
            )
            return

        if not map_path:
            return

        try:
            self.receiver.start_local_game(map_path)
        except (OSError, ValueError) as error:
            self.receiver.state.error_message = (
                f"Could not load map: {error}"
            )


class StartOnlineGame(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        if self.receiver.rede is None:
            raise RuntimeError("No network connection is available.")
        self.receiver.rede.start()


class CreateRoom(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        # Abre o formulário; a sala só é criada quando ele for confirmado.
        from game.menus.create_room import CreateRoomState

        self.receiver.change_state(CreateRoomState(self.receiver))


class RefreshRoomList(Command):
    # O recetor é o menu da lista de salas: é ele que guarda a lista pedida.
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        self.receiver.refresh()


class JoinRoom(Command):
    # Ao contrário dos outros, este comando leva parâmetros (a sala, o
    # código e o mapa local), por isso é criado no momento do clique em vez
    # de ficar no InputHandler.
    def __init__(self, receiver, room_id, name, code, mapa, as_host=False):
        self.receiver = receiver
        self.room_id = room_id
        self.name = name
        self.code = code
        self.mapa = mapa  # MapaDisponivel: o nosso ficheiro do mapa da sala
        self.as_host = as_host  # True quando somos nós a criar a sala

    def execute(self, dt):
        from game.menus.online_mode import OnlineModeState

        if self.receiver.rede is None:
            raise RuntimeError("No network connection is available.")
        self.receiver.rede.join_room(
            self.room_id,
            self.name,
            self.code,
            self.mapa.name,
            self.mapa.signature,
            self.as_host,
        )
        self.receiver.map_path = self.mapa.path
        self.receiver.change_state(OnlineModeState(self.receiver))


class AskRoomCode(Command):
    # Sala privada: antes de entrar pede-se o código.
    def __init__(self, receiver, sala, mapa):
        self.receiver = receiver
        self.sala = sala
        self.mapa = mapa

    def execute(self, dt):
        from game.menus.room_code import RoomCodeState

        self.receiver.change_state(RoomCodeState(self.receiver, self.sala, self.mapa))


class BackToRoomList(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        from game.menus.room_list import RoomListState

        if self.receiver.rede is None:
            raise RuntimeError("No network connection is available.")
        self.receiver.rede.leave_room()
        self.receiver.change_state(RoomListState(self.receiver))


class EnterOnlineGame(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        from game.menus.jogo import PlayingState

        self.receiver.change_state(PlayingState(self.receiver))


class RetryLocalGame(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        self.receiver.start_local_game(self.receiver.map_path)


class BackToLobby(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        from game.core.mapa import DEFAULT_MAP_PATH
        from game.menus.lobby import LobbyState

        if self.receiver.rede is not None:
            self.receiver.rede.close()
            self.receiver.rede = None
        self.receiver.online = False
        self.receiver.map_path = DEFAULT_MAP_PATH
        self.receiver.change_state(LobbyState(self.receiver))


class RestartOnlineGame(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        if self.receiver.rede is None:
            raise RuntimeError("No network connection is available.")
        self.receiver.rede.restart()


class ReturnToOnlineMode(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        from game.menus.online_mode import OnlineModeState

        self.receiver.change_state(OnlineModeState(self.receiver))


class OpenMapProjects(Command):
    # Menu principal -> lista de projetos do editor de mapas.
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        from game.menus.map_projects import MapProjectsState

        self.receiver.change_state(MapProjectsState(self.receiver))


class OpenControls(Command):
    # Menu principal -> ecrã para mudar as teclas de cada jogador.
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        from game.menus.controls import ControlsState

        self.receiver.change_state(ControlsState(self.receiver))


class NewMapProject(Command):
    def __init__(self, receiver):
        self.receiver = receiver

    def execute(self, dt):
        from game.menus.new_project import NewProjectState

        self.receiver.change_state(NewProjectState(self.receiver))


class OpenMapEditor(Command):
    # Leva o projeto a abrir, por isso é criado no momento (como JoinRoom).
    def __init__(self, receiver, projeto):
        self.receiver = receiver
        self.projeto = projeto

    def execute(self, dt):
        from game.menus.map_editor import MapEditorState

        self.receiver.change_state(MapEditorState(self.receiver, self.projeto))
