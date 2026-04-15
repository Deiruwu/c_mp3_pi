import RPi.GPIO as GPIO
import time


class GPIOHandler:
    PIN_PREV = 22
    PIN_PAUSE = 27
    PIN_NEXT = 17
    PIN_UP_VOL = 23
    PIN_DOWN_VOL = 24
    PIN_MODO = 25  # Nuevo pin para cambiar modo

    def __init__(self, callback):
        """
        callback: función que se llama cuando se detecta un botón
        recibe el nombre del comando como string
        """
        self.pins = [
            self.PIN_PREV,
            self.PIN_PAUSE,
            self.PIN_NEXT,
            self.PIN_UP_VOL,
            self.PIN_DOWN_VOL,
            self.PIN_MODO
        ]
        self.callback = callback
        self.last_state = {}
        self.running = False

        GPIO.setmode(GPIO.BCM)
        for pin in self.pins:
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            self.last_state[pin] = GPIO.input(pin)

    def pin_a_comando(self, pin):
        """Convierte el pin presionado en un comando"""
        if pin == self.PIN_PREV:
            return "PREV"
        elif pin == self.PIN_PAUSE:
            return "PAUSE"
        elif pin == self.PIN_NEXT:
            return "NEXT"
        elif pin == self.PIN_DOWN_VOL:
            return "BAJAR VOLUMEN"
        elif pin == self.PIN_UP_VOL:
            return "SUBIR VOLUMEN"
        elif pin == self.PIN_MODO:
            return "CAMBIAR MODO"
        else:
            return "UNKNOWN"

    def iniciar_monitoreo(self):
        """Inicia el loop de monitoreo de pines GPIO"""
        self.running = True
        while self.running:
            for pin in self.pins:
                estado = GPIO.input(pin)
                if estado != self.last_state[pin]:
                    self.last_state[pin] = estado
                    if estado == 0:  # Solo detectar pulsación
                        comando = self.pin_a_comando(pin)
                        self.callback(comando)
            time.sleep(0.01)

    def detener(self):
        """Detiene el monitoreo y limpia los pines"""
        self.running = False
        GPIO.cleanup()