#include "../headers/gestor_db.h"
#include <iostream>

GestorDB::GestorDB(const std::string& path) : db_path(path) {}

bool GestorDB::conectar() {
    int rc = sqlite3_open(db_path.c_str(), &db);
    if (rc != SQLITE_OK) {
        std::cerr << "[DB] Error al abrir: " << sqlite3_errmsg(db) << "\n";
        return false;
    }
    return true;
}

bool GestorDB::obtener_cancion(int id, Cancion& cancion) {
    const char* sql = "SELECT id, titulo, artista, album, duracion, ruta FROM canciones WHERE id = ?";
    sqlite3_stmt* stmt;

    if (sqlite3_prepare_v2(db, sql, -1, &stmt, nullptr) != SQLITE_OK) {
        return false;
    }

    sqlite3_bind_int(stmt, 1, id);

    bool encontrado = false;
    if (sqlite3_step(stmt) == SQLITE_ROW) {
        cancion.id = sqlite3_column_int(stmt, 0);
        cancion.titulo = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 1));

        const char* artista_ptr = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 2));
        cancion.artista = artista_ptr ? artista_ptr : "";

        const char* album_ptr = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 3));
        cancion.album = album_ptr ? album_ptr : "";

        cancion.duracion_ms = sqlite3_column_int(stmt, 4);
        cancion.ruta = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 5));
        encontrado = true;
    }

    sqlite3_finalize(stmt);
    return encontrado;
}

std::vector<int> GestorDB::obtener_ids_playlist(int playlist_id) {
    std::vector<int> ids;
    const char* sql = R"(
        SELECT c.id
        FROM playlist_canciones pc
        JOIN canciones c ON pc.cancion_id = c.id
        WHERE pc.playlist_id = ?
        ORDER BY pc.posicion_en_la_playlist
    )";

    sqlite3_stmt* stmt;
    if (sqlite3_prepare_v2(db, sql, -1, &stmt, nullptr) != SQLITE_OK) {
        return ids;
    }

    sqlite3_bind_int(stmt, 1, playlist_id);

    while (sqlite3_step(stmt) == SQLITE_ROW) {
        ids.push_back(sqlite3_column_int(stmt, 0));
    }

    sqlite3_finalize(stmt);
    return ids;
}

GestorDB::~GestorDB() {
    if (db) {
        sqlite3_close(db);
    }
}