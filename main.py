import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aaa.functions import AnimadorCara, crear_frame


def crear_matriz():
	"""Configura el panel 64x32 usando rpi-rgb-led-matrix."""
	try:
		from rgbmatrix import RGBMatrix, RGBMatrixOptions
	except ImportError as exc:
		raise RuntimeError(
			"Falta rpi-rgb-led-matrix. Instalala siguiendo las instrucciones "
			"de compilacion para Raspberry Pi."
		) from exc

	opciones = RGBMatrixOptions()
	opciones.rows = 32
	opciones.cols = 64
	opciones.chain_length = 1
	opciones.parallel = 1
	opciones.hardware_mapping = "regular"
	opciones.brightness = 70
	return RGBMatrix(options=opciones)


def mostrar_frame(canvas, frame) -> None:
	"""Copia todos los pixeles del framebuffer al canvas RGBMatrix."""
	for y in range(frame.height):
		for x in range(frame.width):
			rojo, verde, azul = (int(valor) for valor in frame.raw[y, x])
			canvas.SetPixel(x, y, rojo, verde, azul)


def main() -> None:
	animador = AnimadorCara()
	matrix = crear_matriz()
	canvas = matrix.CreateFrameCanvas()
	try:
		while True:
			mostrar_frame(canvas, crear_frame(animador))
			canvas = matrix.SwapOnVSync(canvas)
	except KeyboardInterrupt:
		print("\nAnimacion detenida.")
	finally:
		matrix.Clear()


if __name__ == "__main__":
	main()
