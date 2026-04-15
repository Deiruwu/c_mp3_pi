#include "../headers/gestor_playlist.h"
#include <iostream>
#include <random>
#include <algorithm>
#include "../headers/gestor_db.h"

void GestorPlaylist::shuffle() {
    std::random_device rd;
    std::mt19937 gen(rd());
    // Fisher-Yates shuffle aplicado a los índices
    for (int i = indices.size() - 1; i > 0; i--) {
        std::uniform_int_distribution<> dist(0, i);
        std::swap(indices[i], indices[dist(gen)]);
    }
}

GestorPlaylist::GestorPlaylist(GestorDB* database) : db(database) {}

bool GestorPlaylist::cargar_playlist(int playlist_id, int song_id_inicial) {
    std::cout << "[PLAYLIST] Cargando playlist " << playlist_id << "\n";

    ids_canciones = db->obtener_ids_playlist(playlist_id);

    if (ids_canciones.empty()) {
        std::cerr << "[PLAYLIST] No se encontraron canciones en playlist " << playlist_id << "\n";
        return false;
    }

    playlist_id_actual = playlist_id;

    // Inicializar índices en orden secuencial
    indices.resize(ids_canciones.size());
    for (size_t i = 0; i < ids_canciones.size(); i++) {
        indices[i] = i;
    }

    // Hacer shuffle
    shuffle();

    // Buscar la canción solicitada en el orden shuffleado
    bool cancion_encontrada = false;
    if (song_id_inicial > 0) {
        for (size_t i = 0; i < indices.size(); i++) {
            if (ids_canciones[indices[i]] == song_id_inicial) {
                posicion_actual = i;
                cancion_encontrada = true;
                std::cout << "[PLAYLIST] Canción ID " << song_id_inicial
                          << " encontrada en posición shuffleada " << (i + 1) << "\n";
                break;
            }
        }
    }

    if (!cancion_encontrada) {
        posicion_actual = 0;
        std::cout << "[PLAYLIST] Iniciando en primera canción shuffleada\n";
    }

    std::cout << "[PLAYLIST] Cargadas " << ids_canciones.size() << " canciones\n";
    return true;
}

bool GestorPlaylist::reproducir_cancion_por_id(int song_id) {
    for (size_t i = 0; i < ids_canciones.size(); i++) {
        if (ids_canciones[indices[i]] == song_id) {
            posicion_actual = i;
            std::cout << "[PLAYLIST] Saltando a canción ID " << song_id << "\n";
            return true;
        }
    }
    std::cerr << "[PLAYLIST] Canción ID " << song_id << " no encontrada en playlist\n";
    return false;
}

bool GestorPlaylist::saltar_a_posicion(int indice) {
    if (indice >= 0 && indice < static_cast<int>(ids_canciones.size())) {
        posicion_actual = indice;
        return true;
    }
    std::cerr << "[PLAYLIST] Posición " << indice << " fuera de rango (0-"
              << (ids_canciones.size() - 1) << ")\n";
    return false;
}

int GestorPlaylist::id_cancion_actual() const {
    if (posicion_actual >= static_cast<int>(ids_canciones.size())) return -1;
    return ids_canciones[indices[posicion_actual]];
}

void GestorPlaylist::siguiente() {
    posicion_actual = (posicion_actual + 1) % static_cast<int>(ids_canciones.size());
}

void GestorPlaylist::anterior() {
    posicion_actual = (posicion_actual - 1 + static_cast<int>(ids_canciones.size()))
                      % static_cast<int>(ids_canciones.size());
}

size_t GestorPlaylist::total() const {
    return ids_canciones.size();
}

int GestorPlaylist::posicion() const {
    return posicion_actual;
}

int GestorPlaylist::playlist_id() const {
    return playlist_id_actual;
}

std::vector<int> GestorPlaylist::obtener_orden_actual() const {
    std::vector<int> orden;
    for (size_t i = 0; i < indices.size(); i++) {
        orden.push_back(ids_canciones[indices[i]]);
    }
    return orden;
}