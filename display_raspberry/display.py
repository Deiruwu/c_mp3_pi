import board
import busio
from adafruit_ssd1306 import SSD1306_I2C
from PIL import Image, ImageDraw, ImageFont
import time

class Display:
    def __init__(self):
        self.i2c = busio.I2C(board.SCL, board.SDA)
        self.display = SSD1306_I2C(128, 64, self.i2c)

        self.font_icon = ImageFont.truetype(
            "/home/reproductor/.local/share/fonts/JetBrains Mono Regular Nerd Font Complete Mono.ttf", 16
        )
        self.font_text = ImageFont.truetype(
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 12
        )
        self.font_number = ImageFont.truetype(
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 10
        )

        self.indice_cancion = 0
        self.indice_artista = 0
        self.indice_seleccion = 0  # Para scroll en modo selección

        # Estado del volumen
        self.mostrar_volumen = False
        self.volumen_actual = 0
        self.tiempo_mostrar_volumen = 0

    def mostrar_iniciando(self):
        """Muestra pantalla de inicio """
        image = Image.new("1", (self.display.width, self.display.height))
        draw = ImageDraw.Draw(image)
        draw.text((20, 24), "INICIANDO...", font=self.font_text, fill=255)
        self.display.image(image)
        self.display.show()

    def activar_mostrar_volumen(self, volumen):
        """Activa la visualización del volumen por 2 segundos"""
        self.mostrar_volumen = True
        self.volumen_actual = max(0, min(100, volumen))
        self.tiempo_mostrar_volumen = time.time()

    def verificar_timeout_volumen(self):
        """Verifica si ya pasaron 2 segundos desde que se mostró el volumen"""
        if self.mostrar_volumen:
            if time.time() - self.tiempo_mostrar_volumen > 1.5:
                self.mostrar_volumen = False

    def dibujar_borde_volumen(self, draw):
        """
        Dibuja un borde simétrico alrededor del display basado en el volumen actual
        """
        ancho = self.display.width
        alto = self.display.height
        grosor = 1
        centro_x = ancho // 2

        perimetro_inferior = ancho
        perimetro_laterales = alto * 2
        perimetro_superior = ancho
        perimetro_total = perimetro_inferior + perimetro_laterales + perimetro_superior

        pixeles_a_llenar = int((self.volumen_actual / 100.0) * perimetro_total)

        if pixeles_a_llenar <= perimetro_inferior:
            mitad_pixeles = pixeles_a_llenar // 2
            draw.rectangle([centro_x, alto - grosor, centro_x + mitad_pixeles, alto], fill=255)
            draw.rectangle([centro_x - mitad_pixeles, alto - grosor, centro_x, alto], fill=255)

        elif pixeles_a_llenar <= perimetro_inferior + perimetro_laterales:
            draw.rectangle([0, alto - grosor, ancho, alto], fill=255)
            pixeles_laterales = pixeles_a_llenar - perimetro_inferior
            altura_lateral = pixeles_laterales // 2
            draw.rectangle([0, alto - altura_lateral, grosor, alto], fill=255)
            draw.rectangle([ancho - grosor, alto - altura_lateral, ancho, alto], fill=255)

        else:
            draw.rectangle([0, alto - grosor, ancho, alto], fill=255)
            draw.rectangle([0, 0, grosor, alto], fill=255)
            draw.rectangle([ancho - grosor, 0, ancho, alto], fill=255)
            pixeles_superiores = pixeles_a_llenar - perimetro_inferior - perimetro_laterales
            mitad_pixeles_sup = pixeles_superiores // 2
            draw.rectangle([ancho - mitad_pixeles_sup, 0, ancho, grosor], fill=255)
            draw.rectangle([0, 0, mitad_pixeles_sup, grosor], fill=255)

    def obtener_ancho_texto(self, draw, texto, font):
        """Calcula el ancho en píxeles de un texto con una fuente dada"""
        bbox = draw.textbbox((0, 0), texto, font=font)
        return bbox[2] - bbox[0]

    def scroll_text_limitado(self, draw, texto, index, y, pre, x_inicio, ancho_max):
        """Hace scroll del texto limitado a un área específica"""
        if pre:
            bbox = draw.textbbox((0, 0), pre, font=self.font_icon)
            icon_width = bbox[2] - bbox[0]
            draw.text((x_inicio, y), pre, font=self.font_icon, fill=255)
            x_offset = icon_width + 6
        else:
            x_offset = 0

        ancho_texto_disponible = ancho_max - x_offset
        ancho_texto_completo = self.obtener_ancho_texto(draw, texto, self.font_text)

        if ancho_texto_completo <= ancho_texto_disponible:
            draw.text((x_inicio + x_offset, y), texto, font=self.font_text, fill=255)
            return 0

        texto_circular = texto + " " + texto
        texto_visible = ""
        ancho_acumulado = 0
        pos_inicio = index % len(texto)

        i = 0
        while ancho_acumulado < ancho_texto_disponible and i < len(texto_circular):
            char = texto_circular[(pos_inicio + i) % len(texto_circular)]
            texto_visible += char
            ancho_acumulado = self.obtener_ancho_texto(draw, texto_visible, self.font_text)
            i += 1

        draw.text((x_inicio + x_offset, y), texto_visible[:-1] if len(texto_visible) > 0 else texto_visible,
                  font=self.font_text, fill=255)

        return (index + 1) % len(texto)

    def formatear_tiempo(self, segundos):
        m = segundos // 60
        s = segundos % 60
        return f"{m}:{s:02d}"

    def actualizar_modo_seleccion(self, info_nav: dict, hacer_scroll=False):
        """
        Muestra la interfaz de selección de playlist/canción
        info_nav: diccionario con 'nivel', 'indice', 'total', 'item'
        """
        image = Image.new("1", (self.display.width, self.display.height))
        draw = ImageDraw.Draw(image)

        nivel = info_nav.get('nivel', 'playlists')
        indice = info_nav.get('indice', 0)
        total = info_nav.get('total', 0)
        item = info_nav.get('item', '')

        # Título según el nivel
        if nivel == 'playlists':
            titulo = "PLAYLISTS"
        else:
            titulo = "CANCIONES"

        # Dibujar título centrado arriba
        bbox_titulo = draw.textbbox((0, 0), titulo, font=self.font_text)
        ancho_titulo = bbox_titulo[2] - bbox_titulo[0]
        x_titulo = (self.display.width - ancho_titulo) // 2
        draw.text((x_titulo, 5), titulo, font=self.font_text, fill=255)

        # Línea separadora
        draw.line([(0, 22), (self.display.width, 22)], fill=255, width=1)

        # Contador (ej: "2/5")
        contador = f"{indice + 1}/{total}" if total > 0 else "0/0"
        draw.text((5, 28), contador, font=self.font_number, fill=255)

        # Área de texto del item con margen
        margen = 2
        x_inicio = 5
        ancho_disponible = self.display.width - (x_inicio * 2) - margen

        # Scroll del item si es necesario
        if hacer_scroll:
            self.indice_seleccion = self.scroll_text_limitado(
                draw, item, self.indice_seleccion, 45, "", x_inicio, ancho_disponible
            )
        else:
            self.scroll_text_limitado(draw, item, 0, 45, "", x_inicio, ancho_disponible)

        # Indicadores de navegación (flechas arriba/abajo)
        if total > 1:
            # Flecha arriba
            draw.text((self.display.width - 15, 28), "▲", font=self.font_number, fill=255)
            # Flecha abajo
            draw.text((self.display.width - 15, 52), "▼", font=self.font_number, fill=255)

        try:
            self.display.image(image)
            self.display.show()
        except OSError:
            time.sleep(1)
            self.display = SSD1306_I2C(128, 64, self.i2c)

    def actualizar(self, cancion, hacer_scroll=True):
        """Actualiza la pantalla con la información de la canción"""
        self.verificar_timeout_volumen()

        image = Image.new("1", (self.display.width, self.display.height))
        draw = ImageDraw.Draw(image)

        if self.mostrar_volumen:
            self.dibujar_borde_volumen(draw)

        barra_x = 10
        barra_y = 56
        barra_ancho = 108

        cancion_texto = cancion.titulo
        artista_texto = cancion.artista

        duracion_segundos = cancion.obtener_duracion_segundos()
        progreso_segundos = cancion.obtener_progreso_segundos()
        porcentaje = cancion.obtener_porcentaje_progreso()

        ancho_disponible = barra_ancho

        if hacer_scroll and cancion.is_playing and not cancion.pausado:
            self.indice_cancion = self.scroll_text_limitado(
                draw, cancion_texto, self.indice_cancion, 6, "", barra_x, ancho_disponible
            )
            self.indice_artista = self.scroll_text_limitado(
                draw, artista_texto, self.indice_artista, 22, "", barra_x, ancho_disponible
            )
        else:
            self.scroll_text_limitado(draw, cancion_texto, 0, 6, "", barra_x, ancho_disponible)
            self.scroll_text_limitado(draw, artista_texto, 0, 24, "", barra_x, ancho_disponible)

        barra_largo = 3

        draw.text((barra_x, barra_y - 15), self.formatear_tiempo(progreso_segundos),
                  font=self.font_number, fill=255)

        draw.rectangle(
            [barra_x, barra_y, barra_x + int(barra_ancho * porcentaje), barra_y + barra_largo],
            fill=255
        )
        draw.rectangle([barra_x, barra_y, barra_x + barra_ancho, barra_y + barra_largo],
                       outline=255)

        draw.text((barra_x + barra_ancho - 25, barra_y - 15),
                  self.formatear_tiempo(duracion_segundos), font=self.font_number, fill=255)

        if cancion.is_playing and not cancion.pausado:
            draw.text((45, 37), "󰒮󰏤󰒭", font=self.font_icon, fill=255)
        else:
            draw.text((45, 37), "󰒮󰒭", font=self.font_icon, fill=255)

        try:
            self.display.image(image)
            self.display.show()
        except OSError:
            time.sleep(1)
            self.display = SSD1306_I2C(128, 64, self.i2c)

    def limpiar(self):
        image = Image.new("1", (self.display.width, self.display.height))
        self.display.image(image)
        self.display.show()