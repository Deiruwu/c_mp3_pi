from typing import List, Tuple, Optional


class NavegadorPlaylists:
    """Maneja la navegación entre playlists y canciones"""

    # Niveles de navegación
    NIVEL_PLAYLISTS = 0
    NIVEL_CANCIONES = 1

    def __init__(self, db):
        self.db = db
        self.nivel_actual = self.NIVEL_PLAYLISTS
        self.indice_playlist = 0
        self.indice_cancion = 0

        # Cache de datos
        self.playlists = []  # [(id, nombre, cantidad)]
        self.canciones_actuales = []  # [(id, titulo, posicion)]
        self.playlist_id_seleccionada = None

        # Info de reproducción actual
        self.playlist_reproduciendo_id = None
        self.orden_shuffleado = []  # Lista de IDs en orden shuffleado

    def actualizar_playlist_reproduciendo(self, playlist_id: int, orden_ids: List[int]):
        """
        Actualiza la playlist que se está reproduciendo actualmente
        y su orden shuffleado
        """
        self.playlist_reproduciendo_id = playlist_id
        self.orden_shuffleado = orden_ids.copy()
        print(f"[NAV] Playlist reproduciendo actualizada: {playlist_id}, {len(orden_ids)} canciones")

    def cargar_playlists(self):
        """Carga la lista de playlists ordenadas según los requisitos"""
        todas = self.db.obtener_playlists()

        # Separar "Mi Música" y la playlist actual
        mi_musica = None
        playlist_actual = None
        otras = []

        for p in todas:
            playlist_id, nombre, cantidad = p
            if nombre == "Mi Música":
                mi_musica = p
            elif playlist_id == self.playlist_reproduciendo_id:
                playlist_actual = p
            else:
                otras.append(p)

        # Ordenar: Mi Música, Actual, Resto
        self.playlists = []
        if mi_musica:
            self.playlists.append(mi_musica)
        if playlist_actual and playlist_actual != mi_musica:
            self.playlists.append(playlist_actual)
        self.playlists.extend(otras)

        print(f"[NAV] Cargadas {len(self.playlists)} playlists")

    def cargar_canciones(self, playlist_id: int):
        """Carga las canciones de una playlist"""
        self.playlist_id_seleccionada = playlist_id

        # Si es la playlist que se está reproduciendo, usar orden shuffleado
        if playlist_id == self.playlist_reproduciendo_id and self.orden_shuffleado:
            self.canciones_actuales = []
            for song_id in self.orden_shuffleado:
                cancion = self.db.obtener_cancion(song_id)
                if cancion:
                    self.canciones_actuales.append((song_id, cancion['titulo'], 0))
            print(f"[NAV] Canciones cargadas en orden shuffleado: {len(self.canciones_actuales)}")
        else:
            # Orden normal de la base de datos
            self.canciones_actuales = self.db.obtener_canciones_playlist(playlist_id)
            print(f"[NAV] Canciones cargadas en orden DB: {len(self.canciones_actuales)}")

    def navegar_arriba(self):
        """Navega hacia arriba en la lista actual"""
        if self.nivel_actual == self.NIVEL_PLAYLISTS:
            self.indice_playlist = (self.indice_playlist - 1) % len(self.playlists)
        else:  # NIVEL_CANCIONES
            self.indice_cancion = (self.indice_cancion - 1) % len(self.canciones_actuales)

    def navegar_abajo(self):
        """Navega hacia abajo en la lista actual"""
        if self.nivel_actual == self.NIVEL_PLAYLISTS:
            self.indice_playlist = (self.indice_playlist + 1) % len(self.playlists)
        else:  # NIVEL_CANCIONES
            self.indice_cancion = (self.indice_cancion + 1) % len(self.canciones_actuales)

    def entrar(self) -> bool:
        """
        Entra al siguiente nivel
        Returns: True si se pudo entrar, False si ya está en el nivel más profundo
        """
        if self.nivel_actual == self.NIVEL_PLAYLISTS:
            # Entrar a ver las canciones de la playlist seleccionada
            playlist_id = self.playlists[self.indice_playlist][0]
            self.cargar_canciones(playlist_id)
            self.nivel_actual = self.NIVEL_CANCIONES
            self.indice_cancion = 0
            return True
        return False

    def volver(self) -> bool:
        """
        Vuelve al nivel anterior
        Returns: True si se pudo volver, False si ya está en el nivel superior
        """
        if self.nivel_actual == self.NIVEL_CANCIONES:
            self.nivel_actual = self.NIVEL_PLAYLISTS
            self.canciones_actuales = []
            return True
        return False

    def seleccionar(self) -> Optional[Tuple[int, int]]:
        """
        Selecciona el elemento actual
        Returns: (playlist_id, song_id) donde song_id es el ID de la canción a reproducir
        """
        if self.nivel_actual == self.NIVEL_PLAYLISTS:
            # Cargar playlist desde la primera canción
            playlist_id = self.playlists[self.indice_playlist][0]

            # Obtener el ID de la primera canción de la playlist
            canciones = self.db.obtener_canciones_playlist(playlist_id)
            if canciones:
                primer_song_id = canciones[0][0]  # ID de la primera canción
                return (playlist_id, primer_song_id)
            else:
                return None

        else:  # NIVEL_CANCIONES
            # Reproducir la canción seleccionada
            playlist_id = self.playlist_id_seleccionada
            song_id = self.canciones_actuales[self.indice_cancion][0]
            return (playlist_id, song_id)

    def obtener_item_actual(self) -> str:
        """Obtiene el texto del item actualmente seleccionado"""
        if self.nivel_actual == self.NIVEL_PLAYLISTS:
            if self.playlists:
                return self.playlists[self.indice_playlist][1]  # Nombre de la playlist
        else:  # NIVEL_CANCIONES
            if self.canciones_actuales:
                return self.canciones_actuales[self.indice_cancion][1]  # Título de la canción
        return ""

    def obtener_info_navegacion(self) -> dict:
        """Obtiene información sobre el estado actual de navegación"""
        if self.nivel_actual == self.NIVEL_PLAYLISTS:
            return {
                'nivel': 'playlists',
                'indice': self.indice_playlist,
                'total': len(self.playlists),
                'item': self.obtener_item_actual()
            }
        else:
            return {
                'nivel': 'canciones',
                'indice': self.indice_cancion,
                'total': len(self.canciones_actuales),
                'item': self.obtener_item_actual(),
                'playlist_id': self.playlist_id_seleccionada
            }

    def resetear(self):
        """Resetea el navegador al estado inicial"""
        self.nivel_actual = self.NIVEL_PLAYLISTS
        self.indice_playlist = 0
        self.indice_cancion = 0
        self.canciones_actuales = []
        self.cargar_playlists()