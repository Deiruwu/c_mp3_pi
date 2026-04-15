class Cancion:
    def __init__(self):
        self.id = None
        self.titulo = "Cargando..."
        self.artista = ""
        self.album = ""
        self.duracion_ms = 0
        self.ruta = ""
        self.progreso_ms = 0
        self.is_playing = False
        self.pausado = False

    def cargar_desde_db(self, datos: dict):
        """Carga los datos de la canción desde un diccionario (de DB)"""
        self.id = datos.get('id')
        self.titulo = datos.get('titulo', 'Desconocido')
        self.artista = datos.get('artista', '')
        self.album = datos.get('album', '')
        self.duracion_ms = datos.get('duracion_ms', 0)
        self.ruta = datos.get('ruta', '')

    def actualizar_progreso(self, progreso_ms: int):
        """Actualiza el progreso actual de reproducción"""
        self.progreso_ms = min(progreso_ms, self.duracion_ms)

    def set_estado(self, is_playing: bool, pausado: bool):
        """Actualiza el estado de reproducción"""
        self.is_playing = is_playing
        self.pausado = pausado

    def resetear_progreso(self):
        """Resetea el progreso a 0 (nueva canción)"""
        self.progreso_ms = 0

    def obtener_duracion_segundos(self) -> int:
        return max(self.duracion_ms // 1000, 1)

    def obtener_progreso_segundos(self) -> int:
        return self.progreso_ms // 1000

    def obtener_porcentaje_progreso(self) -> float:
        if self.duracion_ms == 0:
            return 0.0
        return self.progreso_ms / self.duracion_ms