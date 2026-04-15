import socket
import threading
import json


class Router:
    def __init__(self, host='127.0.0.1', port=5005):
        self.host = host
        self.port = port
        self.server_socket = None
        self.clientes = {}
        self.running = False
        self.lock = threading.Lock()
        self.manejadores = {}

    def registrar_manejador(self, tipo, funcion):
        """Registra una función para manejar un tipo de mensaje específico"""
        self.manejadores[tipo] = funcion

    def broadcast(self, mensaje: dict, excluir=None):
        """Envía un mensaje a todos los clientes conectados"""
        mensaje_str = json.dumps(mensaje) + "\n"
        with self.lock:
            for nombre, sock in list(self.clientes.items()):
                if excluir and nombre == excluir:
                    continue
                try:
                    sock.sendall(mensaje_str.encode())
                except:
                    del self.clientes[nombre]

    def enviar_a_cliente(self, nombre_cliente: str, mensaje: dict):
        """Envía un mensaje a un cliente específico"""
        with self.lock:
            if nombre_cliente in self.clientes:
                try:
                    mensaje_str = json.dumps(mensaje) + "\n"
                    self.clientes[nombre_cliente].sendall(mensaje_str.encode())
                    return True
                except:
                    del self.clientes[nombre_cliente]
                    return False
        return False

    def cargar_playlist_con_cancion(self, playlist_id: int, song_id: int):
        """
        Envía comando a C++ para cargar una playlist y reproducir una canción específica
        playlist_id: ID de la playlist a cargar
        song_id: ID de la canción que debe reproducirse (se buscará en el orden shuffleado)
        """
        mensaje = {
            'type': 'LOAD_PLAYLIST_WITH_SONG',
            'playlist_id': playlist_id,
            'song_id': song_id
        }
        return self.enviar_a_cliente('cpp_player', mensaje)

    def manejar_cliente(self, conn, addr):
        """Maneja la comunicación con un cliente conectado"""
        buffer = ""
        nombre_cliente = None

        try:
            data = conn.recv(1024).decode()
            if data:
                try:
                    msg = json.loads(data.strip())
                    if msg.get('type') == 'IDENTIFY':
                        nombre_cliente = msg.get('name', f'cliente_{addr[1]}')
                        with self.lock:
                            self.clientes[nombre_cliente] = conn

                        respuesta = {'type': 'CONNECTED', 'name': nombre_cliente}
                        conn.sendall((json.dumps(respuesta) + "\n").encode())
                except:
                    conn.close()
                    return

            while self.running:
                data = conn.recv(1024).decode()
                if not data:
                    break

                buffer += data
                while '\n' in buffer:
                    linea, buffer = buffer.split('\n', 1)
                    if linea.strip():
                        try:
                            mensaje = json.loads(linea)
                            tipo = mensaje.get('type')

                            if tipo in self.manejadores:
                                self.manejadores[tipo](mensaje, nombre_cliente)
                        except:
                            pass

        except Exception as e:
            pass
        finally:
            with self.lock:
                if nombre_cliente and nombre_cliente in self.clientes:
                    del self.clientes[nombre_cliente]
            conn.close()

    def iniciar(self):
        """Inicia el servidor router"""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        self.running = True

        print(f"[ROUTER] Servidor iniciado en {self.host}:{self.port}")

        while self.running:
            try:
                self.server_socket.settimeout(1.0)
                conn, addr = self.server_socket.accept()
                thread = threading.Thread(target=self.manejar_cliente, args=(conn, addr))
                thread.daemon = True
                thread.start()
            except socket.timeout:
                continue
            except:
                break

    def detener(self):
        """Detiene el servidor"""
        self.running = False
        if self.server_socket:
            self.server_socket.close()
        with self.lock:
            for sock in self.clientes.values():
                try:
                    sock.close()
                except:
                    pass
            self.clientes.clear()