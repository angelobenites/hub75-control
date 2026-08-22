import time
from gpiozero import OutputDevice

# Lista de todos los pines GPIO asignados al HUB75
# (GPIO 5, 13, 6, 12, 16, 23, 11, 21, 4, 22, 26, 27, 20, 24)
HUB75_GPIOS = [5, 13, 6, 12, 16, 23, 11, 21, 4, 22, 26, 27, 20, 24]

# Inicializar todos los pines como salidas
gpios = [OutputDevice(pin) for pin in HUB75_GPIOS]

print("--- PRUEBA GLOBAL DE PINES GPIO PARA HUB75 ---")
print(f"Probando {len(HUB75_GPIOS)} pines GPIO al mismo tiempo.")
print("Presiona Ctrl + C para detener la prueba.\n")

try:
    while True:
        # Encender todos los pines (1 Lógico / 3.3V -> 5V tras el 74HCT245)
        print("Estado: TODOS ENCENDIDOS (3.3V Lógico) por 5 segundos...")
        for gpio in gpios:
            gpio.on()
        time.sleep(5)
        
        # Apagar todos los pines (0 Lógico / 0V)
        print("Estado: TODOS APAGADOS (0V) por 5 segundos...")
        for gpio in gpios:
            gpio.off()
        time.sleep(5)

except KeyboardInterrupt:
    print("\nPrueba finalizada por el usuario.")

finally:
    # Asegurar que todos los pines queden apagados y liberados
    for gpio in gpios:
        gpio.off()
        gpio.close()
    print("Pines GPIO liberados correctamente.")