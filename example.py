import time
from gpiozero import OutputDevice

# GPIO 17 corresponde al Pin 11
gpio_pin = OutputDevice(17)

print("--- Iniciando prueba en GPIO 17 (Pin 11) ---")
print("Presiona Ctrl + C para detener.\n")

try:
    while True:
        print("Estado: ENCENDIDO (1 Lógico - 3.3V) por 5 segundos...")
        gpio_pin.on()
        time.sleep(5)
        
        print("Estado: APAGADO (0 Lógico - 0V) por 5 segundos...")
        gpio_pin.off()
        time.sleep(5)

except KeyboardInterrupt:
    print("\nPrueba finalizada.")
finally:
    gpio_pin.off()
    gpio_pin.close()