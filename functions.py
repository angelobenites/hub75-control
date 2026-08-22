"""Dibujos y animacion para el panel HUB75.

Este modulo no depende de ``simulator.py``. Todas las funciones trabajan
directamente sobre un framebuffer numpy con forma (32, 64, 3).
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np


ANCHO = 64
ALTO = 32
NEGRO = (0, 0, 0)
AMARILLO = (255, 255, 0)
MAGENTA = (255, 0, 255)
BLANCO = (255, 255, 255)
ROJO = (255, 0, 0)
VERDE = (0, 255, 0)


class FrameBuffer:
	"""Framebuffer RGB que se copia al canvas de ``RGBMatrix``."""

	def __init__(self, ancho: int = ANCHO, alto: int = ALTO) -> None:
		self.raw = np.zeros((alto, ancho, 3), dtype=np.uint8)
		self.width = ancho
		self.height = alto

	def clear(self) -> None:
		self.raw.fill(0)

	def rect(self, x: int, y: int, ancho: int, alto: int, color: tuple[int, int, int]) -> None:
		x0 = max(0, x)
		y0 = max(0, y)
		x1 = min(self.width, x + ancho)
		y1 = min(self.height, y + alto)
		if x0 < x1 and y0 < y1:
			self.raw[y0:y1, x0:x1] = color


def dibujar_cara_sorprendida(frame: FrameBuffer) -> None:
	"""Dibuja siempre la expresion sorprendida en la mitad superior."""
	frame.clear()
	for x in (14, 42):
		frame.rect(x, 5, 8, 14, AMARILLO)
	frame.rect(28, 23, 8, 6, AMARILLO)


def dibujar_rueda(frame: FrameBuffer, x: int, y: int, paso: int) -> None:
	frame.rect(x + 1, y + 1, 2, 2, MAGENTA)
	for dx, dy in (((0, 1), (3, 1)), ((1, 0), (1, 3)),
				   ((0, 0), (3, 3)), ((3, 0), (0, 3)))[paso % 4]:
		frame.rect(x + dx, y + dy, 1, 1, BLANCO)


def dibujar_recogedor(frame: FrameBuffer, x: int, y: int) -> None:
	frame.rect(x, y, 8, 1, BLANCO)
	frame.rect(x, y + 1, 1, 3, BLANCO)
	frame.rect(x + 7, y + 1, 1, 3, BLANCO)
	frame.rect(x + 1, y + 3, 6, 1, BLANCO)
	frame.rect(x + 1, y + 1, 6, 2, AMARILLO)
	for offset in range(5):
		frame.rect(x + 6, y - offset, 1, 1, AMARILLO)
	frame.rect(x + 6, y - 5, 1, 1, BLANCO)


def dibujar_basura(frame: FrameBuffer, x: int, y: int) -> None:
	frame.rect(x, y, 1, 1, ROJO)


def dibujar_exito(frame: FrameBuffer, x: int, y: int) -> None:
	for dx, dy in ((0, 2), (1, 3), (2, 1), (3, 2), (4, 0)):
		frame.rect(x + dx, y + dy, 1, 1, VERDE)


@dataclass
class AnimadorCara:
	"""Secuencia repetible de ruedas, recogedor, basura y exito."""

	segundos_ruedas: float = 4.0
	segundos_recogedor: float = 4.5
	segundos_basura: float = 6.0
	segundos_barrido: float = 4.5
	segundos_exito: float = 3.0

	def __post_init__(self) -> None:
		self.inicio = time.monotonic()
		self.paso = 0

	def dibujar(self, frame: FrameBuffer, ahora: float | None = None) -> None:
		ahora = time.monotonic() if ahora is None else ahora
		tiempo = ahora - self.inicio
		if tiempo >= self.segundos_recogedor + self.segundos_barrido + self.segundos_exito:
			self.inicio = ahora
			tiempo = 0.0
			self.paso = 0

		ruedas = ((1, 27), (58, 27))
		if tiempo < self.segundos_ruedas:
			for x, y in ruedas:
				dibujar_rueda(frame, x, y, self.paso)

		if tiempo >= self.segundos_recogedor:
			recogedor = (1, 22)
			dibujar_recogedor(frame, *recogedor)
			inicio_basura = (8, 23)
			destino_basura = (3, 23)
			if tiempo < self.segundos_basura:
				dibujar_basura(frame, *inicio_basura)
			elif tiempo < self.segundos_recogedor + self.segundos_barrido:
				fraccion = min(1.0, (tiempo - self.segundos_basura) / self.segundos_barrido)
				x = round(inicio_basura[0] + (destino_basura[0] - inicio_basura[0]) * fraccion)
				dibujar_basura(frame, x, inicio_basura[1])
				for rueda_x, rueda_y in ruedas:
					dibujar_rueda(frame, rueda_x, rueda_y, self.paso)
			else:
				dibujar_exito(frame, recogedor[0] + 1, recogedor[1])

		self.paso += 1


def crear_frame(animador: AnimadorCara | None = None) -> FrameBuffer:
	"""Construye el siguiente frame de la cara y su animacion inferior."""
	frame = FrameBuffer()
	dibujar_cara_sorprendida(frame)
	(animador or AnimadorCara()).dibujar(frame)
	return frame
