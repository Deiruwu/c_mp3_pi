#ifndef GESTOR_PLAYLIST_H
#define GESTOR_PLAYLIST_H

#include <vector>
#include <cstddef>

class GestorDB;

class GestorPlaylist {
private:
    std::vector<int> ids_canciones;
    std::vector<int> indices;
    int posicion_actual = 0;
    GestorDB* db;
    int playlist_id_actual = -1;

    void shuffle();

public:
    GestorPlaylist(GestorDB* database);

    // Carga una playlist y opcionalmente reproduce una canción específica por ID
    // Si song_id_inicial <= 0, inicia desde la primera canción shuffleada
    bool cargar_playlist(int playlist_id, int song_id_inicial = -1);

    // Busca y reproduce una canción por su ID dentro de la playlist actual
    bool reproducir_cancion_por_id(int song_id);

    // Salta a una posición específica en el orden shuffleado (0-indexed)
    bool saltar_a_posicion(int indice);

    int id_cancion_actual() const;

    void siguiente();

    void anterior();

    size_t total() const;

    int posicion() const;

    int playlist_id() const;

    // Obtiene el orden shuffleado actual como lista de IDs
    std::vector<int> obtener_orden_actual() const;
};

#endif // GESTOR_PLAYLIST_H