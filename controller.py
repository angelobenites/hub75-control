"""Controlador GPIO para un panel RGB HUB75 64x32 en Raspberry Pi.

Los numeros de pin de este modulo usan numeracion BCM. El controlador
implementa el refresco 1/16 habitual de un panel de 32 filas y acepta un
framebuffer numpy mediante ``mostrar_buffer``.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable, Sequence


@dataclass(frozen=True)
class HUB75Pins:
	"""Asignacion BCM de las señales del conector HUB75.

	Esta asignacion evita los GPIO usados por ``motors.py``. Comprueba el
	pinout de tu adaptador antes de energizar el panel.
	"""

	r1: int = 5
	g1: int = 6
	b1: int = 13
	r2: int = 12
	g2: int = 16
	b2: int = 20
	a: int = 19
	b: int = 26
	c: int = 21
	d: int = 18
	clk: int = 11
	lat: int = 7
	oe: int = 8

	@property
	def data(self) -> tuple[int, ...]:
		return (self.r1, self.g1, self.b1, self.r2, self.g2, self.b2)

	@property
	def address(self) -> tuple[int, ...]:
		return (self.a, self.b, self.c, self.d)

	@property
	def all_pins(self) -> tuple[int, ...]:
		return self.data + self.address + (self.clk, self.lat, self.oe)


@dataclass(frozen=True)
class HUB75Config:
	"""Parametros electricos y de refresco del panel."""

	rows: int = 32
	cols: int = 64
	brightness: float = 0.70
	bitplane_unit_seconds: float = 0.0000015
	active_high_oe: bool = False


DEFAULT_PINS = HUB75Pins()
DEFAULT_CONFIG = HUB75Config()


def _load_gpiozero() -> Any:
	try:
		from gpiozero import DigitalOutputDevice
	except ImportError as exc:
		raise RuntimeError(
			"Este controlador requiere gpiozero en la Raspberry Pi. "
			"Instala la dependencia con: pip install gpiozero lgpio"
		) from exc
	return DigitalOutputDevice


class HUB75Controller:
	"""Emisor de frames RGB para un panel HUB75 64x32.

	El metodo ``mostrar_buffer`` transmite un frame completo. Para una
	imagen estable, llama a ``refrescar`` con una funcion que devuelva el
	framebuffer actual; el metodo mantiene el panel refrescandose hasta que
	``detener`` devuelva ``True``.
	"""

	def __init__(
		self,
		pins: HUB75Pins = DEFAULT_PINS,
		config: HUB75Config = DEFAULT_CONFIG,
	) -> None:
		if config.rows != 32 or config.rows % 2 != 0:
			raise ValueError("Este controlador requiere exactamente 32 filas")
		if config.cols < 1:
			raise ValueError("cols debe ser mayor que cero")
		if not 0.0 <= config.brightness <= 1.0:
			raise ValueError("brightness debe estar entre 0.0 y 1.0")
		if len(set(pins.all_pins)) != len(pins.all_pins):
			raise ValueError("Las señales HUB75 no pueden compartir GPIO")

		output_device = _load_gpiozero()
		self.pins = pins
		self.config = config
		self._devices = {
			pin: output_device(pin, initial_value=False)
			for pin in pins.all_pins
		}
		self._set_oe(True)
		self._set_data((False,) * 6)
		self._set_address(0)

	def _write(self, pin: int, value: bool) -> None:
		self._devices[pin].value = bool(value)

	def _set_data(self, values: Sequence[bool]) -> None:
		for pin, value in zip(self.pins.data, values):
			self._write(pin, value)

	def _set_address(self, row: int) -> None:
		for bit, pin in enumerate(self.pins.address):
			self._write(pin, bool(row & (1 << bit)))

	def _set_oe(self, blanked: bool) -> None:
		level = blanked if self.config.active_high_oe else not blanked
		self._write(self.pins.oe, level)

	def _pulse_clock(self) -> None:
		self._write(self.pins.clk, True)
		self._write(self.pins.clk, False)

	def _latch(self) -> None:
		self._write(self.pins.lat, True)
		self._write(self.pins.lat, False)

	def mostrar_buffer(self, buffer: Any) -> None:
		"""Transmite una imagen numpy una vez."""
		data = getattr(buffer, "raw", buffer)
		shape = getattr(data, "shape", ())
		expected = (self.config.rows, self.config.cols, 3)
		if shape != expected:
			raise ValueError(f"El frame debe tener forma {expected}, no {shape}")

		brightness = self.config.brightness
		scaled = (data.astype("uint16") * brightness).astype("uint8")
		for bit in range(8):
			for row in range(self.config.rows // 2):
				self._set_oe(True)
				self._set_address(row)
				for col in range(self.config.cols):
					upper = scaled[row, col]
					lower = scaled[row + self.config.rows // 2, col]
					channels = (
						bool(upper[0] & (1 << bit)),
						bool(upper[1] & (1 << bit)),
						bool(upper[2] & (1 << bit)),
						bool(lower[0] & (1 << bit)),
						bool(lower[1] & (1 << bit)),
						bool(lower[2] & (1 << bit)),
					)
					self._set_data(channels)
					self._pulse_clock()
				self._latch()
				self._set_oe(False)
				time.sleep(self.config.bitplane_unit_seconds * (1 << bit))
		self._set_oe(True)

	def refrescar(
		self,
		obtener_buffer: Callable[[], Any],
		detener: Callable[[], bool],
	) -> None:
		"""Refresca continuamente hasta que ``detener`` sea verdadera."""
		while not detener():
			self.mostrar_buffer(obtener_buffer())

	def limpiar(self) -> None:
		"""Apaga todos los LEDs en el siguiente frame transmitido."""
		self._set_oe(True)
		self._set_data((False,) * 6)
		for row in range(self.config.rows // 2):
			self._set_address(row)
			for _ in range(self.config.cols):
				self._pulse_clock()
			self._latch()

	def cerrar(self) -> None:
		"""Apaga el panel y libera los GPIO."""
		self._set_oe(True)
		for device in self._devices.values():
			device.close()

	def __enter__(self) -> "HUB75Controller":
		return self

	def __exit__(self, *_: object) -> None:
		self.cerrar()


def crear_controlador(
	pins: HUB75Pins = DEFAULT_PINS,
	config: HUB75Config = DEFAULT_CONFIG,
) -> HUB75Controller:
	"""Crea un controlador listo para usar desde ``main.py``."""
	return HUB75Controller(pins, config)
