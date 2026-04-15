#ifndef CLIENTE_ROUTER_H
#define CLIENTE_ROUTER_H

#include <string>
#include <thread>
#include <vector>
#include <nlohmann/json.hpp>

using json = nlohmann::json;

class EstadoGlobal;
EstadoGlobal& obtener_estado_global();

class ClienteRouter {
private:
    int socket_fd = -1;
    std::thread hilo_escucha;
    std::thread hilo_reconexion;
    std::string host;
    int port;

    void procesar_mensaje(const json& mensaje);
    void escuchar_mensajes();
    void intentar_reconexion();

public:
    bool conectado = false;

    ClienteRouter() = default;

    bool conectar(const std::string& h, int p);
    void iniciar_reconexion_automatica();

    void enviar_cancion(int song_id);
    void enviar_progreso(int progreso_ms);
    void enviar_estado(bool pausado);
    void enviar_volumen(int volumen);
    void enviar_orden_playlist(int playlist_id, const std::vector<int>& song_ids);

    int obtener_volumen_actual();

    ~ClienteRouter();
};

#endif // CLIENTE_ROUTER_H