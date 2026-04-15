#include "../headers/cliente_router.h"
#include <iostream>
#include <chrono>
#include <cstring>
#include <cstdlib>
#include <sys/socket.h>
#include <arpa/inet.h>
#include <unistd.h>
#include "../headers/estado_global.h"

void ClienteRouter::procesar_mensaje(const json& mensaje) {
    auto& estado = obtener_estado_global();
    std::string tipo = mensaje.value("type", "");

    if (tipo == "GPIO_COMMAND") {
        std::string comando = mensaje.value("command", "");

        if (comando == "PAUSE") {
            bool nuevo_estado = !estado.pausado.load();
            estado.pausado.store(nuevo_estado);
            std::cout << "[C++] " << (nuevo_estado ? "PAUSADO" : "REPRODUCIENDO") << "\n";
            enviar_estado(nuevo_estado);

        } else if (comando == "NEXT") {
            std::cout << "[C++] Siguiente canción\n";
            estado.siguiente_cancion.store(true);

        } else if (comando == "PREV") {
            std::cout << "[C++] Canción anterior\n";
            estado.cancion_anterior.store(true);

        } else if (comando == "SUBIR VOLUMEN") {
            system("pamixer --increase 5");
            int vol = obtener_volumen_actual(); // función que obtienes el volumen actual
            std::cout << "[C++] Volumen: " << vol << "\n";
            enviar_volumen(vol);

        } else if (comando == "BAJAR VOLUMEN") {
            system("pamixer --decrease 5");
            int vol = obtener_volumen_actual();
            std::cout << "[C++] Volumen: " << vol << "\n";
            enviar_volumen(vol);
        }

    } else if (tipo == "LOAD_PLAYLIST_WITH_SONG") {
        int playlist_id = mensaje.value("playlist_id", 1);
        int song_id = mensaje.value("song_id", -1);

        std::cout << "[C++] Cargando playlist " << playlist_id
                  << ", reproducir canción ID " << song_id << "\n";

        estado.playlist_solicitada.store(playlist_id);
        estado.cancion_solicitada.store(song_id);
        estado.cargar_playlist_por_song_id.store(true);
    }
}

void ClienteRouter::escuchar_mensajes() {
    char buffer[1024];
    std::string buffer_acumulado;
    auto& estado = obtener_estado_global();

    while (!estado.interrumpido.load() && conectado) {
        memset(buffer, 0, sizeof(buffer));
        int n = read(socket_fd, buffer, sizeof(buffer) - 1);

        if (n <= 0) {
            std::cerr << "[C++] Conexión con router perdida\n";
            conectado = false;
            break;
        }

        buffer_acumulado += std::string(buffer, n);

        size_t pos;
        while ((pos = buffer_acumulado.find('\n')) != std::string::npos) {
            std::string linea = buffer_acumulado.substr(0, pos);
            buffer_acumulado.erase(0, pos + 1);

            if (!linea.empty()) {
                try {
                    json msg = json::parse(linea);
                    procesar_mensaje(msg);
                } catch (...) {}
            }
        }

        std::this_thread::sleep_for(std::chrono::milliseconds(10));
    }

    close(socket_fd);
}

void ClienteRouter::intentar_reconexion() {
    auto& estado = obtener_estado_global();
    while (!estado.interrumpido.load()) {
        if (!conectado) {
            std::cout << "[C++] Intentando reconectar al router...\n";
            if (conectar(host, port)) {
                std::cout << "[C++] Reconexión exitosa\n";
            }
            std::this_thread::sleep_for(std::chrono::seconds(5));
        } else {
            std::this_thread::sleep_for(std::chrono::seconds(1));
        }
    }
}

bool ClienteRouter::conectar(const std::string& h, int p) {
    host = h;
    port = p;

    socket_fd = socket(AF_INET, SOCK_STREAM, 0);
    if (socket_fd < 0) return false;

    struct sockaddr_in serv_addr;
    serv_addr.sin_family = AF_INET;
    serv_addr.sin_port = htons(port);

    if (inet_pton(AF_INET, host.c_str(), &serv_addr.sin_addr) <= 0) {
        close(socket_fd);
        return false;
    }

    if (connect(socket_fd, (struct sockaddr*)&serv_addr, sizeof(serv_addr)) < 0) {
        close(socket_fd);
        return false;
    }

    json identificacion;
    identificacion["type"] = "IDENTIFY";
    identificacion["name"] = "cpp_player";
    std::string msg = identificacion.dump() + "\n";
    send(socket_fd, msg.c_str(), msg.length(), 0);

    conectado = true;
    std::cout << "[C++] Conectado al router en " << host << ":" << port << "\n";

    if (hilo_escucha.joinable()) {
        hilo_escucha.join();
    }
    hilo_escucha = std::thread(&ClienteRouter::escuchar_mensajes, this);
    hilo_escucha.detach();

    return true;
}

void ClienteRouter::iniciar_reconexion_automatica() {
    hilo_reconexion = std::thread(&ClienteRouter::intentar_reconexion, this);
    hilo_reconexion.detach();
}

void ClienteRouter::enviar_cancion(int song_id) {
    if (!conectado) return;

    json mensaje;
    mensaje["type"] = "SONG_UPDATE";
    mensaje["song_id"] = song_id;

    std::string msg_str = mensaje.dump() + "\n";
    send(socket_fd, msg_str.c_str(), msg_str.length(), 0);
}

void ClienteRouter::enviar_progreso(int progreso_ms) {
    if (!conectado) return;

    json mensaje;
    mensaje["type"] = "PROGRESS_UPDATE";
    mensaje["progress_ms"] = progreso_ms;

    std::string msg_str = mensaje.dump() + "\n";
    send(socket_fd, msg_str.c_str(), msg_str.length(), 0);
}

void ClienteRouter::enviar_estado(bool pausado) {
    if (!conectado) return;

    json mensaje;
    mensaje["type"] = "STATE_UPDATE";
    mensaje["is_playing"] = !pausado;
    mensaje["paused"] = pausado;

    std::string msg_str = mensaje.dump() + "\n";
    send(socket_fd, msg_str.c_str(), msg_str.length(), 0);
}

void ClienteRouter::enviar_volumen(int volumen) {
    if (!conectado) return;

    json mensaje;
    mensaje["type"] = "VOLUME_UPDATE";
    mensaje["volume"] = volumen;

    std::string msg_str = mensaje.dump() + "\n";
    send(socket_fd, msg_str.c_str(), msg_str.length(), 0);
}

void ClienteRouter::enviar_orden_playlist(int playlist_id, const std::vector<int>& song_ids) {
    if (!conectado) return;

    json mensaje;
    mensaje["type"] = "PLAYLIST_ORDER";
    mensaje["playlist_id"] = playlist_id;
    mensaje["song_ids"] = song_ids;

    std::string msg_str = mensaje.dump() + "\n";
    send(socket_fd, msg_str.c_str(), msg_str.length(), 0);
}
int ClienteRouter::obtener_volumen_actual() {
    FILE* fp = popen("pamixer --get-volume", "r");
    if (!fp) return 50; // valor por defecto si falla

    char buffer[16];
    if (fgets(buffer, sizeof(buffer), fp) != nullptr) {
        pclose(fp);
        return atoi(buffer);
    }

    pclose(fp);
    return 50;
}


ClienteRouter::~ClienteRouter() {
    conectado = false;
    if (socket_fd >= 0) {
        close(socket_fd);
    }
}