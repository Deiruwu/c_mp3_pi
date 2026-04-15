#ifndef REPRODUCTOR_FLAC_H
#define REPRODUCTOR_FLAC_H

#include <string>
#include <vector>
#include <memory>
#include <cstdint>
#include <FLAC/stream_decoder.h>
#include <portaudio.h>

class EstadoGlobal;
EstadoGlobal& obtener_estado_global();

class DatosReproductor {
public:
    unsigned int canales = 0;
    unsigned int frecuencia = 0;
    unsigned int bits = 0;
    uint64_t total_samples = 0;
    unsigned int duration_ms = 0;
    PaStream* stream = nullptr;
    bool pa_iniciado = false;

    ~DatosReproductor();

    void abrir_portaudio();
};

FLAC__StreamDecoderWriteStatus callback_escritura(
    const FLAC__StreamDecoder*,
    const FLAC__Frame* frame,
    const FLAC__int32* const buffer[],
    void* cliente);

void callback_metadatos(const FLAC__StreamDecoder*,
                        const FLAC__StreamMetadata* metadata,
                        void* cliente);

void callback_error(const FLAC__StreamDecoder*,
                    FLAC__StreamDecoderErrorStatus status,
                    void*);

class ReproductorFLAC {
private:
    std::unique_ptr<FLAC__StreamDecoder, decltype(&FLAC__stream_decoder_delete)> decodificador;
    DatosReproductor datos;

public:
    ReproductorFLAC();

    int decodificar_audio(const std::string& archivo);
};

#endif // REPRODUCTOR_FLAC_H