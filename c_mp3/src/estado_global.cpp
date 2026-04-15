#include "../headers/estado_global.h"

EstadoGlobal::EstadoGlobal() = default;

EstadoGlobal& EstadoGlobal::instancia() {
    static EstadoGlobal estado;
    return estado;
}

int EstadoGlobal::calcular_progreso_ms() const {
    uint64_t samples = samples_procesados.load();
    unsigned int rate = sample_rate_actual.load();
    if (rate == 0) return 0;
    double segundos = static_cast<double>(samples) / rate;
    return static_cast<int>(segundos * 1000);
}

void EstadoGlobal::resetear_flags_navegacion() {
    siguiente_cancion.store(false);
    cancion_anterior.store(false);
    reproducir_cancion_especifica.store(false);
    saltar_a_pista.store(false);
    cargar_playlist_por_song_id.store(false);
}