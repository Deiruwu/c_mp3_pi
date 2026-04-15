#ifndef ESTADOGLOBAL_H
#define ESTADOGLOBAL_H

#include <atomic>
#include <cstdint>

class EstadoGlobal {
public:
    std::atomic<bool> interrumpido{false};
    std::atomic<bool> pausado{false};
    std::atomic<bool> siguiente_cancion{false};
    std::atomic<bool> cancion_anterior{false};
    std::atomic<bool> cargar_playlist{false};
    std::atomic<bool> reproducir_cancion_especifica{false};
    std::atomic<bool> saltar_a_pista{false};
    std::atomic<bool> cargar_playlist_por_song_id{false};
    std::atomic<int> posicion_solicitada{1};
    std::atomic<uint64_t> samples_procesados{0};
    std::atomic<unsigned int> sample_rate_actual{0};
    std::atomic<int> playlist_solicitada{-1};
    std::atomic<int> cancion_solicitada{-1};
    int cancion_actual_id = -1;

    static EstadoGlobal& instancia();

    int calcular_progreso_ms() const;

    void resetear_flags_navegacion();

private:
    EstadoGlobal();
};

#endif // ESTADOGLOBAL_H