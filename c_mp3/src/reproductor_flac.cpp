#include "../headers/reproductor_flac.h"
#include <iostream>
#include <vector>
#include <thread>
#include <chrono>
#include <cstdio>
#include <pthread.h>
#include "../headers/estado_global.h"

DatosReproductor::~DatosReproductor() {
    if (pa_iniciado && stream) {
        Pa_StopStream(stream);
        Pa_CloseStream(stream);
        Pa_Terminate();
    }
}

void DatosReproductor::abrir_portaudio() {
    if (pa_iniciado) return;

    Pa_Initialize();
    auto* old_stderr = stderr;
    freopen("/dev/null", "w", stderr);
    Pa_Initialize();
    fflush(stderr);
    stderr = old_stderr;

    PaStreamParameters outParams{};
    outParams.device = Pa_GetDefaultOutputDevice();
    outParams.channelCount = static_cast<int>(canales);
    outParams.sampleFormat = paFloat32;
    outParams.suggestedLatency = 0.1;

    PaError err = Pa_OpenStream(
        &stream, nullptr, &outParams,
        static_cast<double>(frecuencia),
        1024,
        paNoFlag, nullptr, nullptr
    );

    if (err == paNoError) {
        Pa_StartStream(stream);
        pthread_t thread = pthread_self();
        pthread_setschedprio(thread, sched_get_priority_max(SCHED_FIFO));
        pa_iniciado = true;
    } else {
        std::cerr << "[AUDIO] ERROR PortAudio: " << Pa_GetErrorText(err) << "\n";
    }
}

FLAC__StreamDecoderWriteStatus callback_escritura(
    const FLAC__StreamDecoder*,
    const FLAC__Frame* frame,
    const FLAC__int32* const buffer[],
    void* cliente) {

    auto& estado = obtener_estado_global();

    while (estado.pausado.load() && !estado.interrumpido.load() &&
           !estado.siguiente_cancion.load() && !estado.cancion_anterior.load() &&
           !estado.cargar_playlist_por_song_id.load()) {
            std::this_thread::sleep_for(std::chrono::milliseconds(100));
           }

    if (estado.interrumpido.load() || estado.siguiente_cancion.load() ||
        estado.cancion_anterior.load() || estado.cargar_playlist_por_song_id.load()) {
        return FLAC__STREAM_DECODER_WRITE_STATUS_ABORT;
    }

    auto* datos = static_cast<DatosReproductor*>(cliente);
    int frames = static_cast<int>(frame->header.blocksize);
    int canales = static_cast<int>(frame->header.channels);
    int bits = static_cast<int>(datos->bits);

    estado.samples_procesados.fetch_add(frames);

    if (!datos->pa_iniciado) {
        return FLAC__STREAM_DECODER_WRITE_STATUS_CONTINUE;
    }

    std::vector<float> salida(frames * canales);
    float divisor = static_cast<float>(1u << (bits - 1));

    for (int i = 0; i < frames; i++) {
        for (int j = 0; j < canales; j++) {
            salida[i * canales + j] = static_cast<float>(buffer[j][i]) / divisor;
        }
    }

    PaError err = Pa_WriteStream(datos->stream, salida.data(), frames);
    if (err != paNoError) {
        std::cerr << "[AUDIO] ERROR Pa_WriteStream: " << Pa_GetErrorText(err) << "\n";
    }

    return FLAC__STREAM_DECODER_WRITE_STATUS_CONTINUE;
}

void callback_metadatos(const FLAC__StreamDecoder*,
                        const FLAC__StreamMetadata* metadata,
                        void* cliente) {
    auto* datos = static_cast<DatosReproductor*>(cliente);

    if (metadata->type == FLAC__METADATA_TYPE_STREAMINFO) {
        datos->canales = metadata->data.stream_info.channels;
        datos->frecuencia = metadata->data.stream_info.sample_rate;
        datos->bits = metadata->data.stream_info.bits_per_sample;
        datos->total_samples = metadata->data.stream_info.total_samples;

        obtener_estado_global().sample_rate_actual.store(datos->frecuencia);

        if (datos->frecuencia > 0 && datos->total_samples > 0) {
            double duracion = static_cast<double>(datos->total_samples) / datos->frecuencia;
            datos->duration_ms = static_cast<unsigned int>(duracion * 1000);
        }

        datos->abrir_portaudio();

        std::cout << "[AUDIO] Calidad: " << datos->frecuencia << " Hz, "
                  << datos->bits << " bits, "
                  << datos->canales << " canales\n";
    }
}

void callback_error(const FLAC__StreamDecoder*,
                    FLAC__StreamDecoderErrorStatus status,
                    void*) {
    std::cerr << "[FLAC] ERROR: " << FLAC__StreamDecoderErrorStatusString[status] << "\n";
}

ReproductorFLAC::ReproductorFLAC() : decodificador(nullptr, &FLAC__stream_decoder_delete) {}

int ReproductorFLAC::decodificar_audio(const std::string& archivo) {
    auto& estado = obtener_estado_global();
    if (estado.interrumpido.load()) return -1;

    decodificador.reset(FLAC__stream_decoder_new());
    if (!decodificador) {
        std::cerr << "[FLAC] ERROR: No se pudo crear decodificador\n";
        return -1;
    }

    FLAC__stream_decoder_set_md5_checking(decodificador.get(), true);

    FLAC__StreamDecoderInitStatus status = FLAC__stream_decoder_init_file(
        decodificador.get(), archivo.c_str(),
        callback_escritura, callback_metadatos, callback_error, &datos
    );

    if (status != FLAC__STREAM_DECODER_INIT_STATUS_OK) {
        std::cerr << "[FLAC] ERROR inicialización: "
                  << FLAC__StreamDecoderInitStatusString[status] << "\n";
        return -1;
    }

    bool resultado = true;
    while (resultado && !estado.interrumpido.load() &&
           !estado.siguiente_cancion.load() && !estado.cancion_anterior.load() &&
           !estado.cargar_playlist_por_song_id.load()) {
        resultado = FLAC__stream_decoder_process_single(decodificador.get());

        FLAC__StreamDecoderState state = FLAC__stream_decoder_get_state(decodificador.get());
        if (state == FLAC__STREAM_DECODER_END_OF_STREAM) break;
        if (state >= FLAC__STREAM_DECODER_ABORTED) break;
    }

    FLAC__stream_decoder_finish(decodificador.get());
    return 0;
}