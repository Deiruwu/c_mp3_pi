import sqlite3
import os
from typing import Optional, Dict, Any

class Database:
    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = os.path.expanduser("~/pi_proyect/reproductor.db")
        self.db_path = db_path
        self.conn = None
        self.cursor = None
    
    def conectar(self):
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.cursor = self.conn.cursor()
    
    def cerrar(self):
        if self.conn:
            self.conn.close()
    
    def obtener_cancion(self, cancion_id: int) -> Optional[Dict[str, Any]]:
        """Obtiene los metadatos completos de una canción por ID"""
        self.cursor.execute("""
            SELECT id, titulo, artista, album, duracion, ruta
            FROM canciones
            WHERE id = ?
        """, (cancion_id,))
        
        row = self.cursor.fetchone()
        if not row:
            return None
        
        return {
            'id': row[0],
            'titulo': row[1],
            'artista': row[2],
            'album': row[3],
            'duracion_ms': row[4],
            'ruta': row[5]
        }

    def obtener_playlists(self):
        self.cursor.execute("""
                            SELECT p.id,
                                   p.nombre,
                                   COUNT(pc.cancion_id) AS cantidad_canciones
                            FROM playlists p
                                     LEFT JOIN
                                 playlist_canciones pc ON p.id = pc.playlist_id
                            GROUP BY p.id, p.nombre
                            ORDER BY p.nombre = 'Mi Música' DESC, -- Pone 'Mi Música' al inicio
                                     p.nombre
                            """)
        # Esto ahora devolverá: [(id, nombre, cantidad), ...]
        return self.cursor.fetchall()
    
    def obtener_canciones_playlist(self, playlist_id: int):
        self.cursor.execute("""
            SELECT c.id, c.titulo
            FROM playlist_canciones pc
            JOIN canciones c ON pc.cancion_id = c.id
            WHERE pc.playlist_id = ?
            ORDER BY pc.posicion_en_la_playlist
        """, (playlist_id,))
        return self.cursor.fetchall()
