#include <iostream>
#include <thread>
#include <chrono>
#include <csignal>
#include <cstdlib>
#include <string>

#include "../headers/estado_global.h"
#include "../headers/gestor_db.h"
#include "../headers/cliente_router.h"
#include "../headers/reproductor_flac.h"
#include "../headers/gestor_playlist.h"

EstadoGlobal& obtener_estado_global() {
    return EstadoGlobal::instancia();
}

void manejador_interrupcion(int signal) {
    if (signal == SIGINT) {
        auto& estado = EstadoGlobal::instancia();
        std::cout << "\n[C++] Interrupción detectada (Ctrl+C)\n";
        estado.interrumpido.store(true);
    }
}

int main() {
    signal(SIGINT, manejador_interrupcion);
    auto& estado = EstadoGlobal::instancia();

    std::cout << "[C++] Reproductor iniciando...\n";

    std::string home = std::getenv("HOME");
    std::string db_path = home + "/pi_proyect/reproductor.db";

    GestorDB db(db_path);
    if (!db.conectar()) {
        std::cerr << "[C++] ERROR: No se pudo conectar a la base de datos\n";
        return -1;
    }
    std::cout << "[C++] Base de datos conectada\n";

    ClienteRouter router;
    if (!router.conectar("127.0.0.1", 5005)) {
        std::cerr << "[C++] ERROR: No se pudo conectar al router\n";
        std::cerr << "[C++] Continuando sin comunicación con Python\n";
    }
    router.iniciar_reconexion_automatica();

    GestorPlaylist playlist(&db);

    int playlist_inicial = 1;
    int cancion_inicial_id = -1;

    // Obtener el ID de la primera canción de la playlist inicial
    std::vector<int> canciones_iniciales = db.obtener_ids_playlist(playlist_inicial);
    if (!canciones_iniciales.empty()) {
        cancion_inicial_id = canciones_iniciales[0];
    }

    if (!playlist.cargar_playlist(playlist_inicial, cancion_inicial_id)) {
        std::cerr << "[C++] ERROR: No se pudieron cargar canciones de la playlist\n";
        return -1;
    }

    // Enviar orden inicial de la playlist a Python
    std::vector<int> orden_inicial = playlist.obtener_orden_actual();
    router.enviar_orden_playlist(playlist.playlist_id(), orden_inicial);

    std::cout << "[C++] Canciones cargadas: " << playlist.total() << "\n\n";

    std::thread progreso_thread([&router, &estado]() {
        while (!estado.interrumpido.load()) {
            if (!estado.pausado.load()) {
                int progreso = estado.calcular_progreso_ms();
                router.enviar_progreso(progreso);
            }
            std::this_thread::sleep_for(std::chrono::seconds(1));
        }
    });
    progreso_thread.detach();

    while (!estado.interrumpido.load()) {
        // Manejar carga de playlist con canción específica
        if (estado.cargar_playlist_por_song_id.load()) {
            int nueva_playlist = estado.playlist_solicitada.load();
            int song_id_solicitado = estado.cancion_solicitada.load();

            std::cout << "[C++] Cargando playlist " << nueva_playlist
                      << " con canción ID " << song_id_solicitado << "\n";

            // Cargar la playlist y reproducir la canción específica
            if (playlist.cargar_playlist(nueva_playlist, song_id_solicitado)) {
                // Al cambiar de playlist, siempre reanudar reproducción
                estado.pausado.store(false);

                // Enviar nuevo orden a Python
                std::vector<int> nuevo_orden = playlist.obtener_orden_actual();
                router.enviar_orden_playlist(playlist.playlist_id(), nuevo_orden);
            }

            estado.cargar_playlist_por_song_id.store(false);
            estado.resetear_flags_navegacion();
            continue;
        }

        int song_id = playlist.id_cancion_actual();

        GestorDB::Cancion cancion;
        if (!db.obtener_cancion(song_id, cancion)) {
            std::cerr << "[C++] ERROR: No se pudo obtener canción con ID " << song_id << "\n";
            playlist.siguiente();
            continue;
        }

        std::cout << "\n[" << (playlist.posicion() + 1) << "/" << playlist.total()
                  << "] " << cancion.titulo << " - " << cancion.artista << "\n";

        estado.samples_procesados.store(0);
        estado.cancion_actual_id = song_id;

        // Al cambiar de canción, siempre reanudar reproducción
        estado.pausado.store(false);

        router.enviar_cancion(song_id);
        router.enviar_estado(false);

        estado.resetear_flags_navegacion();

        ReproductorFLAC reproductor;
        reproductor.decodificar_audio(cancion.ruta);

        if (estado.interrumpido.load()) {
            break;
        }

        if (estado.siguiente_cancion.load())
            playlist.siguiente();
        else if (estado.cancion_anterior.load())
            playlist.anterior();
        else if (estado.cargar_playlist_por_song_id.load())
            continue;
        else
            playlist.siguiente();

        std::this_thread::sleep_for(std::chrono::milliseconds(500));
    }

    std::cout << "\n[C++] Reproductor detenido\n";
    return 0;
}