#!/bin/bash

# -------------------------
# Configuración de rutas
# -------------------------
DISPLAY_DIR="$HOME/pi_proyect/display_raspberry"
C_DIR="$HOME/pi_proyect/c_mp3/build"

DISPLAY_SCRIPT="main.py"
GPIO_SCRIPT="gpio_button.py"

C_BINARY="main"

# -------------------------
# Función para verificar si un tmux window ya existe
# -------------------------
function tmux_running {
    tmux list-sessions 2>/dev/null | grep -q "^$1:"
    return $?
}

# -------------------------
# Función para iniciar un tmux si no está corriendo
# -------------------------
function start_tmux_if_needed {
    local session_name="$1"
    local command="$2"

    if ! tmux_running "$session_name"; then
        echo "Iniciando $session_name en tmux..."
        tmux new-session -d -s "$session_name" "$command"
    fi
}

# -------------------------
# Bucle principal de monitor
# -------------------------
while true; do
    # Chequear display
    start_tmux_if_needed "display" "cd '$DISPLAY_DIR' && python '$DISPLAY_SCRIPT'"
    sleep 3
    # Chequear reproductor C
    start_tmux_if_needed "player" "cd '$C_DIR' && ./$C_BINARY"

    # Esperar unos segundos antes de volver a chequear
    sleep 5
done

