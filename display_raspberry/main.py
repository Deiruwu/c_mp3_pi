#!/usr/bin/env python3
import threading
import time
import signal
import sys

from database import Database
from cancion import Cancion
from display import Display
from gpio_handler import GPIOHandler
from router import Router
from navegador_playlists import NavegadorPlaylists


class SistemaReproductor:
    # Modos del sistema
    MODO_REPRODUCTOR = 0
    MODO_SELECCION = 1

    def __init__(self):
        self.db = Database()
        self.cancion_actual = Cancion()
        self.display = Display()
        self.router = Router()
        self.gpio = None
        self.navegador = None

        self.modo_actual = self.MODO_REPRODUCTOR
        self.running = True

        self.progreso_thread = None

    def inicializar(self):
        """Inicializa todos los componentes del sistema"""
        print("[SISTEMA] Inicializando componentes...")

        self.db.conectar()
        print("[SISTEMA] Base de datos conectada")

        self.display.mostrar_iniciando()
        print("[SISTEMA] Display inicializado")
        time.sleep(2)

        # Inicializar navegador de playlists
        self.navegador = NavegadorPlaylists(self.db)
        self.navegador.cargar_playlists()
        print("[SISTEMA] Navegador de playlists inicializado")

        self.router.registrar_manejador('GPIO_COMMAND', self.manejar_comando_gpio)
        self.router.registrar_manejador('SONG_UPDATE', self.manejar_actualizacion_cancion)
        self.router.registrar_manejador('PROGRESS_UPDATE', self.manejar_actualizacion_progreso)
        self.router.registrar_manejador('STATE_UPDATE', self.manejar_actualizacion_estado)
        self.router.registrar_manejador('VOLUME_UPDATE', self.manejar_actualizacion_volumen)
        self.router.registrar_manejador('PLAYLIST_ORDER', self.manejar_orden_playlist)

        router_thread = threading.Thread(target=self.router.iniciar, daemon=True)
        router_thread.start()
        print("[SISTEMA] Router iniciado")

        self.gpio = GPIOHandler(self.callback_gpio)
        gpio_thread = threading.Thread(target=self.gpio.iniciar_monitoreo, daemon=True)
        gpio_thread.start()
        print("[SISTEMA] GPIO handler iniciado")

        self.progreso_thread = threading.Thread(target=self.actualizar_progreso_loop, daemon=True)
        self.progreso_thread.start()
        print("[SISTEMA] Sistema de progreso iniciado")

        print("[SISTEMA] Sistema listo\n")

    def callback_gpio(self, comando):
        """
        Callback cuando se detecta un botón GPIO.
        Filtra los comandos según el modo actual para evitar cruces.
        """

        # El comando para cambiar de modo siempre se procesa
        if comando == "CAMBIAR MODO":
            self.cambiar_modo()
            return

        # Procesar según el modo
        if self.modo_actual == self.MODO_REPRODUCTOR:
            self.procesar_comando_reproductor(comando)

            # Reenviar comandos válidos al C++
            comandos_validos = ["PREV", "PAUSE", "NEXT", "BAJAR VOLUMEN", "SUBIR VOLUMEN"]
            if comando in comandos_validos:
                mensaje = {
                    'type': 'GPIO_COMMAND',
                    'command': comando
                }
                self.router.broadcast(mensaje)

        else:  # MODO_SELECCION
            self.procesar_comando_seleccion(comando)

    def cambiar_modo(self):
        """Alterna entre modo reproductor y modo selección"""
        if self.modo_actual == self.MODO_REPRODUCTOR:
            self.modo_actual = self.MODO_SELECCION
            self.navegador.resetear()
            print("[MODO] Cambiando a MODO SELECCIÓN")
        else:
            self.modo_actual = self.MODO_REPRODUCTOR
            print("[MODO] Cambiando a MODO REPRODUCTOR")

    def procesar_comando_reproductor(self, comando):
        """Procesa comandos GPIO en modo reproductor"""
        if comando == "PAUSE":
            nuevo_estado = not self.cancion_actual.pausado
            self.cancion_actual.set_estado(
                is_playing=not nuevo_estado,
                pausado=nuevo_estado
            )
            print(f"[GPIO] {'PAUSADO' if nuevo_estado else 'REPRODUCIENDO'}")

        elif comando in ["NEXT", "PREV"]:
            # Al cambiar de canción, siempre reanudar reproducción
            self.cancion_actual.set_estado(is_playing=True, pausado=False)
            print(f"[GPIO] Cambiando canción -> Reanudando reproducción")

    def procesar_comando_seleccion(self, comando):
        """Procesa comandos GPIO en modo selección"""
        if comando == "SUBIR VOLUMEN":  # Navegar ARRIBA
            self.navegador.navegar_arriba()
            info = self.navegador.obtener_info_navegacion()
            print(f"[NAV] Arriba -> {info['item']} ({info['indice'] + 1}/{info['total']})")

        elif comando == "BAJAR VOLUMEN":  # Navegar ABAJO
            self.navegador.navegar_abajo()
            info = self.navegador.obtener_info_navegacion()
            print(f"[NAV] Abajo -> {info['item']} ({info['indice'] + 1}/{info['total']})")

        elif comando == "NEXT":  # ENTRAR al siguiente nivel
            if self.navegador.entrar():
                info = self.navegador.obtener_info_navegacion()
                print(f"[NAV] Entrando a nivel: {info['nivel']}")

        elif comando == "PREV":  # VOLVER al nivel anterior
            if self.navegador.volver():
                info = self.navegador.obtener_info_navegacion()
                print(f"[NAV] Volviendo a nivel: {info['nivel']}")

        elif comando == "PAUSE":  # SELECT - Confirmar selección
            seleccion = self.navegador.seleccionar()
            if seleccion:
                playlist_id, song_id = seleccion
                print(f"[NAV] Seleccionado: Playlist {playlist_id}, Canción ID {song_id}")
                self.cargar_playlist_con_cancion(playlist_id, song_id)
                # Volver automáticamente al modo reproductor
                self.modo_actual = self.MODO_REPRODUCTOR
                print("[MODO] Volviendo a MODO REPRODUCTOR")

    def cargar_playlist_con_cancion(self, playlist_id: int, song_id: int):
        """
        Envía comando a C++ para cargar una playlist y reproducir una canción específica
        """
        print(f"[PYTHON] Cargando playlist {playlist_id}, reproduciendo canción ID {song_id}")
        return self.router.cargar_playlist_con_cancion(playlist_id, song_id)

    def manejar_comando_gpio(self, mensaje, cliente):
        """Manejador para comandos GPIO desde el router"""
        pass  # Ya procesado en callback_gpio

    def manejar_actualizacion_cancion(self, mensaje, cliente):
        """
        Manejador cuando C++ envía nueva canción
        """
        song_id = mensaje.get('song_id')
        if song_id:
            datos_cancion = self.db.obtener_cancion(song_id)
            if datos_cancion:
                self.cancion_actual.cargar_desde_db(datos_cancion)
                self.cancion_actual.resetear_progreso()
                # Al cambiar de canción, siempre reanudar reproducción
                self.cancion_actual.set_estado(is_playing=True, pausado=False)
                print(f"[CANCION] Cargada: {self.cancion_actual.titulo} (Reproduciendo)")

                # Si estamos en modo selección, salir automáticamente
                if self.modo_actual == self.MODO_SELECCION:
                    self.modo_actual = self.MODO_REPRODUCTOR
                    print("[MODO] Cambio automático a MODO REPRODUCTOR")

    def manejar_actualizacion_progreso(self, mensaje, cliente):
        """Manejador cuando C++ envía actualización de progreso"""
        progreso = mensaje.get('progress_ms')
        if progreso is not None:
            self.cancion_actual.actualizar_progreso(progreso)

    def manejar_actualizacion_estado(self, mensaje, cliente):
        """Manejador cuando C++ envía cambio de estado"""
        is_playing = mensaje.get('is_playing')
        pausado = mensaje.get('paused')
        if is_playing is not None and pausado is not None:
            self.cancion_actual.set_estado(is_playing, pausado)

    def manejar_actualizacion_volumen(self, mensaje, cliente):
        """Manejador cuando C++ envía cambio de volumen"""
        volumen = mensaje.get('volume')
        if volumen is not None:
            self.display.activar_mostrar_volumen(volumen)
            print(f"[VOLUMEN] Actualizado a {volumen}%")

    def manejar_orden_playlist(self, mensaje, cliente):
        """Manejador cuando C++ envía el orden actual de la playlist"""
        playlist_id = mensaje.get('playlist_id')
        song_ids = mensaje.get('song_ids', [])

        if playlist_id and song_ids:
            self.navegador.actualizar_playlist_reproduciendo(playlist_id, song_ids)
            print(f"[PLAYLIST] Orden recibido: Playlist {playlist_id}, {len(song_ids)} canciones")

    def actualizar_progreso_loop(self):
        """Loop que incrementa el progreso automáticamente cuando está reproduciendo"""
        while self.running:
            if (self.cancion_actual.is_playing and
                    not self.cancion_actual.pausado and
                    self.cancion_actual.duracion_ms > 0):
                self.cancion_actual.actualizar_progreso(
                    self.cancion_actual.progreso_ms + 1000
                )
            time.sleep(1)

    def loop_principal(self):
        """Loop principal del sistema"""
        while self.running:
            if self.modo_actual == self.MODO_REPRODUCTOR:
                hacer_scroll = self.cancion_actual.is_playing and not self.cancion_actual.pausado
                self.display.actualizar(self.cancion_actual, hacer_scroll=hacer_scroll)
            else:  # MODO_SELECCION
                info_nav = self.navegador.obtener_info_navegacion()
                self.display.actualizar_modo_seleccion(info_nav, hacer_scroll=True)

            time.sleep(0.5)

    def detener(self):
        """Detiene todos los componentes del sistema"""
        print("\n[SISTEMA] Deteniendo...")
        self.running = False

        if self.gpio:
            self.gpio.detener()

        self.router.detener()
        self.db.cerrar()
        self.display.limpiar()

        print("[SISTEMA] Sistema detenido")


def main():
    sistema = SistemaReproductor()

    def signal_handler(sig, frame):
        sistema.detener()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    try:
        sistema.inicializar()
        sistema.loop_principal()
    except Exception as e:
        print(f"[ERROR] {e}")
        sistema.detener()


if __name__ == "__main__":
    main()