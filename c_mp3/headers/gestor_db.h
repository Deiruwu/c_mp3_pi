#ifndef GESTOR_DB_H
#define GESTOR_DB_H

#include <string>
#include <vector>
#include <sqlite3.h>

class GestorDB {
private:
    sqlite3* db = nullptr;
    std::string db_path;

public:
    struct Cancion {
        int id;
        std::string titulo;
        std::string artista;
        std::string album;
        int duracion_ms;
        std::string ruta;
    };

    GestorDB(const std::string& path);

    bool conectar();

    bool obtener_cancion(int id, Cancion& cancion);

    std::vector<int> obtener_ids_playlist(int playlist_id);

    ~GestorDB();
};

#endif // GESTOR_DB_H