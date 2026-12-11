import pigpio
import time
import threading
import atexit

# Configuration
GPIO = 17
FREQUENCY = 38000
DURATION_MS = 100

# Connexion à pigpio
pi = pigpio.pi()

if not pi.connected:
    raise RuntimeError("Impossible de se connecter à pigpio. Vérifie que pigpiod est démarré.")

pi.set_mode(GPIO, pigpio.OUTPUT)
pi.write(GPIO, 0)

# Une seule période de porteuse à environ 38 kHz
period = 1_000_000 // FREQUENCY  # 26 µs
on_time = 9
off_time = period - on_time

mask = 1 << GPIO

pulses = [
    pigpio.pulse(mask, 0, on_time),
    pigpio.pulse(0, mask, off_time)
]

# Création de la waveform
pi.wave_clear()

if pi.wave_add_generic(pulses) < 0:
    pi.stop()
    raise RuntimeError("Impossible d'ajouter la waveform")

wave_id = pi.wave_create()

if wave_id < 0:
    pi.stop()
    raise RuntimeError("Impossible de créer la waveform")

_lock = threading.Lock()


def shoot():
    """Émet une salve infrarouge de 100 ms à environ 38 kHz."""
    with _lock:
        result = pi.wave_send_repeat(wave_id)

        if result < 0:
            raise RuntimeError("Impossible de lancer l'émission IR")

        try:
            time.sleep(DURATION_MS / 1000)
        finally:
            pi.wave_tx_stop()
            pi.write(GPIO, 0)


def cleanup():
    """Arrête proprement pigpio."""
    if pi.connected:
        pi.wave_tx_stop()
        pi.write(GPIO, 0)
        pi.wave_clear()
        pi.stop()


atexit.register(cleanup)
