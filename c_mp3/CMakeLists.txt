cmake_minimum_required(VERSION 3.10)
project(c_mp3)

set(CMAKE_CXX_STANDARD 20)

# Buscar bibliotecas
find_package(PkgConfig REQUIRED)
pkg_check_modules(FLAC REQUIRED flac)
pkg_check_modules(PORTAUDIO REQUIRED portaudio-2.0)

# ✅ TODOS los archivos .cpp deben estar listados aquí
add_executable(main
        src/main.cpp
        src/estado_global.cpp
        src/gestor_db.cpp
        src/cliente_router.cpp
        src/reproductor_flac.cpp
        src/gestor_playlist.cpp
)

# Incluir directorios de headers
target_include_directories(main PRIVATE
        ${FLAC_INCLUDE_DIRS}
        ${PORTAUDIO_INCLUDE_DIRS}
)

# Enlazar bibliotecas
target_link_libraries(main
        ${FLAC_LIBRARIES}
        ${PORTAUDIO_LIBRARIES}
        sqlite3
        atomic
        pthread
)

# Directorios de bibliotecas
target_link_directories(main PRIVATE
        ${FLAC_LIBRARY_DIRS}
        ${PORTAUDIO_LIBRARY_DIRS}
)