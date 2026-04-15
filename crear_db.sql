-- 1. Activar las llaves foráneas (OBLIGATORIO para ON DELETE CASCADE)
PRAGMA foreign_keys = ON;

-- Iniciar una transacción para que todo se ejecute de una vez
BEGIN TRANSACTION;

-- 2. Borrar tablas e índices existentes (en orden inverso de dependencia)
DROP TRIGGER IF EXISTS agregar_a_mi_musica;
DROP INDEX IF EXISTS idx_pc_posicion;
DROP TABLE IF EXISTS playlist_canciones;

DROP INDEX IF EXISTS idx_playlists_nombre;
DROP TABLE IF EXISTS playlists;

DROP INDEX IF EXISTS idx_canciones_artista;
DROP INDEX IF EXISTS idx_canciones_album;
DROP TABLE IF EXISTS canciones;

-- 3. Crear las tablas e índices

-- Tabla de canciones
CREATE TABLE canciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    artista TEXT,
    album TEXT,
    duracion INTEGER, -- en milisegundos
    ruta TEXT NOT NULL UNIQUE
);

-- Índices para búsquedas rápidas
CREATE INDEX IF NOT EXISTS idx_canciones_artista ON canciones(artista);
CREATE INDEX IF NOT EXISTS idx_canciones_album ON canciones(album);


-- Tabla de playlists
CREATE TABLE playlists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE -- El nombre debería ser único
);

-- Índice para buscar playlists por nombre (importante para tu trigger)
CREATE INDEX IF NOT EXISTS idx_playlists_nombre ON playlists(nombre);


-- Tabla de relación N:N playlists <-> canciones
CREATE TABLE playlist_canciones (
    playlist_id INTEGER NOT NULL,
    cancion_id INTEGER NOT NULL,
    
    -- Usar REAL para indexación fraccional
    posicion_en_la_playlist REAL NOT NULL, 
    
    -- Borrar entradas si la canción o la playlist se eliminan
    FOREIGN KEY (playlist_id) REFERENCES playlists(id) ON DELETE CASCADE,
    FOREIGN KEY (cancion_id) REFERENCES canciones(id) ON DELETE CASCADE,
    
    -- Llave primaria compuesta: súper rápida y evita duplicados
    PRIMARY KEY (playlist_id, cancion_id)
);

-- Índice para ordenar la playlist rápidamente
CREATE INDEX IF NOT EXISTS idx_pc_posicion ON playlist_canciones(playlist_id, posicion_en_la_playlist);


-- Trigger para insertar nueva canción en "Mi Música"
CREATE TRIGGER IF NOT EXISTS agregar_a_mi_musica
AFTER INSERT ON canciones
BEGIN
    INSERT INTO playlist_canciones (playlist_id, cancion_id, posicion_en_la_playlist)
    SELECT p.id, NEW.id,
           -- Calcula la siguiente posición como un REAL
           COALESCE(MAX(pc.posicion_en_la_playlist), 0.0) + 1.0
    FROM playlists p
    LEFT JOIN playlist_canciones pc ON pc.playlist_id = p.id
    WHERE p.nombre = 'Mi Música'
    GROUP BY p.id;
END;


-- 4. Insertar datos iniciales necesarios
-- (El trigger 'agregar_a_mi_musica' necesita que esta playlist exista)
INSERT INTO playlists (nombre) 
VALUES ('Mi Música')
ON CONFLICT(nombre) DO NOTHING; -- No hacer nada si ya existe


-- Finalizar la transacción
COMMIT;
