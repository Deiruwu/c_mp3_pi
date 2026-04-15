#!/bin/bash

################################################################################
# Script de Sincronización de Música FLAC (Versión Paralela)
# Ubicación: ~/pi_proyect/sync_music.sh
# Base de datos: ~/pi_proyect/reproductor.db
# Carpeta de música: ~/Música
################################################################################

# ============================================================================
# CONFIGURACIÓN
# ============================================================================
SCRIPT_DIR="$HOME/pi_proyect"
DB_PATH="$SCRIPT_DIR/reproductor.db"
MUSIC_DIR="$HOME/Música"
TIMESTAMP_FILE="$SCRIPT_DIR/ultimo_check.txt"
TEMP_DIR="$SCRIPT_DIR/temp_sync"
LOCK_FILE="$SCRIPT_DIR/sync.lock"

# Número de procesos paralelos (ajusta según tu Pi)
# Pi Zero/1: 2-4, Pi 3: 4-8, Pi 4: 8-16
NUM_JOBS=3

# ============================================================================
# VALIDACIÓN DE DEPENDENCIAS
# ============================================================================
#if ! command -v ffprobe &> /dev/null; then
#    echo "ERROR: ffprobe no está instalado. Instala: sudo apt install ffmpeg"
#    exit 1
#fi

#if ! command -v sqlite3 &> /dev/null; then
#    echo "ERROR: sqlite3 no está instalado. Instala: sudo apt install sqlite3"
#    exit 1
#fi

#if ! command -v parallel &> /dev/null; then
#    echo "ADVERTENCIA: GNU parallel no está instalado."
#    echo "Instálalo para mayor velocidad: sudo apt install parallel"
#    echo "Continuando sin paralelización..."
#    NUM_JOBS=1
#fi

# ============================================================================
# VALIDACIÓN DE ARCHIVOS
# ============================================================================
if [ ! -f "$DB_PATH" ]; then
    echo "ERROR: Base de datos no encontrada en $DB_PATH"
    exit 1
fi

if [ ! -d "$MUSIC_DIR" ]; then
    echo "ERROR: Carpeta de música no encontrada en $MUSIC_DIR"
    exit 1
fi

# ============================================================================
# PREVENCIÓN DE EJECUCIONES SIMULTÁNEAS
# ============================================================================
if [ -f "$LOCK_FILE" ]; then
    echo "ERROR: Otra sincronización está en progreso"
    echo "Si esto es un error, elimina: $LOCK_FILE"
    exit 1
fi

touch "$LOCK_FILE"
trap "rm -f '$LOCK_FILE'; rm -rf '$TEMP_DIR'" EXIT

# ============================================================================
# COMPARACIÓN DE TIMESTAMPS
# ============================================================================
CURRENT_TIMESTAMP=$(stat -c %Y "$MUSIC_DIR")

if [ -f "$TIMESTAMP_FILE" ]; then
    OLD_TIMESTAMP=$(cat "$TIMESTAMP_FILE")
else
    OLD_TIMESTAMP=""
fi

if [ "$CURRENT_TIMESTAMP" = "$OLD_TIMESTAMP" ]; then
    echo "No hay cambios detectados en $MUSIC_DIR"
    echo "Última sincronización: $(date -d @$OLD_TIMESTAMP '+%Y-%m-%d %H:%M:%S')"
    exit 0
fi

# ============================================================================
# PREPARACIÓN
# ============================================================================
echo "======================================"
echo "Sincronización de música (paralela)"
echo "======================================"
echo "Carpeta: $MUSIC_DIR"
echo "Base de datos: $DB_PATH"
echo "Procesos paralelos: $NUM_JOBS"
echo ""

rm -rf "$TEMP_DIR"
mkdir -p "$TEMP_DIR"

# ============================================================================
# FUNCIÓN PARA PROCESAR UN ARCHIVO
# ============================================================================
procesar_archivo() {
    local ARCHIVO="$1"
    local DB_PATH="$2"
    local TEMP_DIR="$3"
    
    RUTA_COMPLETA=$(realpath "$ARCHIVO")
    RUTA_CHECK=$(echo "$RUTA_COMPLETA" | sed "s/'/''/g")
    
    # Verifica si ya existe
    EXISTE=$(sqlite3 "$DB_PATH" "SELECT COUNT(*) FROM canciones WHERE ruta = '$RUTA_CHECK';" 2>/dev/null)
    
    if [ "$EXISTE" -gt 0 ]; then
        echo "SKIP|$ARCHIVO" >> "$TEMP_DIR/existentes.txt"
        return
    fi
    
    # Extrae metadatos
    local titulo=$(ffprobe -v error -show_entries format_tags=title -of default=noprint_wrappers=1:nokey=1 "$ARCHIVO" 2>/dev/null)
    local album_artist=$(ffprobe -v error -show_entries format_tags=album_artist -of default=noprint_wrappers=1:nokey=1 "$ARCHIVO" 2>/dev/null)
    local artist=$(ffprobe -v error -show_entries format_tags=artist -of default=noprint_wrappers=1:nokey=1 "$ARCHIVO" 2>/dev/null)
    local album=$(ffprobe -v error -show_entries format_tags=album -of default=noprint_wrappers=1:nokey=1 "$ARCHIVO" 2>/dev/null)
    local duracion_segundos=$(ffprobe -v error -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$ARCHIVO" 2>/dev/null)
    
    # Prioriza album_artist
    local artista_final="$album_artist"
    [ -z "$artista_final" ] && artista_final="$artist"
    
    # Convierte duración
    local duracion_ms=0
    if [ -n "$duracion_segundos" ] && [ "$duracion_segundos" != "N/A" ]; then
        duracion_ms=$(echo "$duracion_segundos * 1000 / 1" | bc 2>/dev/null || echo 0)
    fi
    
    # Valores por defecto
    [ -z "$titulo" ] && titulo=$(basename "$ARCHIVO" .flac)
    [ -z "$artista_final" ] && artista_final="Desconocido"
    [ -z "$album" ] && album="Desconocido"
    [ -z "$duracion_ms" ] && duracion_ms=0
    
    # Escapa para SQL
    local titulo_esc=$(echo "$titulo" | sed "s/'/''/g")
    local artista_esc=$(echo "$artista_final" | sed "s/'/''/g")
    local album_esc=$(echo "$album" | sed "s/'/''/g")
    local ruta_esc=$(echo "$RUTA_COMPLETA" | sed "s/'/''/g")
    
    # Genera SQL para inserción por lote
    echo "INSERT INTO canciones (titulo, artista, album, duracion, ruta) VALUES ('$titulo_esc', '$artista_esc', '$album_esc', $duracion_ms, '$ruta_esc');" >> "$TEMP_DIR/inserts.sql"
    echo "OK|$titulo - $artista_final" >> "$TEMP_DIR/agregadas.txt"
}

export -f procesar_archivo

# ============================================================================
# PROCESAMIENTO
# ============================================================================
echo "Escaneando archivos FLAC..."

if command -v parallel &> /dev/null; then
    # Procesamiento en paralelo con GNU parallel
    find "$MUSIC_DIR" -type f -iname "*.flac" -print0 | \
        parallel -0 -j "$NUM_JOBS" --bar procesar_archivo {} "$DB_PATH" "$TEMP_DIR"
else
    # Procesamiento secuencial (fallback)
    while IFS= read -r -d '' ARCHIVO; do
        procesar_archivo "$ARCHIVO" "$DB_PATH" "$TEMP_DIR"
    done < <(find "$MUSIC_DIR" -type f -iname "*.flac" -print0)
fi

# ============================================================================
# INSERCIÓN EN LOTE
# ============================================================================
if [ -f "$TEMP_DIR/inserts.sql" ]; then
    echo ""
    echo "Insertando canciones en la base de datos..."
    
    sqlite3 "$DB_PATH" < "$TEMP_DIR/inserts.sql"
    
    if [ $? -eq 0 ]; then
        CANCIONES_AGREGADAS=$(wc -l < "$TEMP_DIR/agregadas.txt" 2>/dev/null || echo 0)
        
        # Muestra algunas canciones agregadas
        if [ "$CANCIONES_AGREGADAS" -gt 0 ]; then
            echo ""
            echo "Últimas canciones agregadas:"
            tail -n 5 "$TEMP_DIR/agregadas.txt" | cut -d'|' -f2 | sed 's/^/  ✓ /'
        fi
    else
        echo "ERROR: Falló la inserción masiva"
        exit 1
    fi
else
    CANCIONES_AGREGADAS=0
fi

CANCIONES_EXISTENTES=$(wc -l < "$TEMP_DIR/existentes.txt" 2>/dev/null || echo 0)

# ============================================================================
# FINALIZACIÓN
# ============================================================================
echo "$CURRENT_TIMESTAMP" > "$TIMESTAMP_FILE"

echo ""
echo "======================================"
echo "Sincronización completada"
echo "======================================"
echo "Canciones agregadas: $CANCIONES_AGREGADAS"
echo "Canciones ya existentes: $CANCIONES_EXISTENTES"
echo "Timestamp guardado: $(date -d @$CURRENT_TIMESTAMP '+%Y-%m-%d %H:%M:%S')"
echo ""

exit 0
