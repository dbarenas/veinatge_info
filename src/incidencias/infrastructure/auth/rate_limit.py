"""Rate limiter en memoria (ventana deslizante) para /login.

Suficiente para un proceso único en servidor pequeño; si escalas a varios
workers, sustituir por un adaptador compartido.
"""
import time
from collections import defaultdict, deque


class RateLimiter:
    def __init__(self, max_intentos: int, ventana_s: int):
        self._max = max_intentos
        self._ventana = ventana_s
        self._intentos: dict[str, deque[float]] = defaultdict(deque)

    def permitido(self, clave: str) -> bool:
        ahora = time.monotonic()
        cola = self._intentos[clave]
        while cola and ahora - cola[0] > self._ventana:
            cola.popleft()
        return len(cola) < self._max

    def registrar(self, clave: str) -> None:
        self._intentos[clave].append(time.monotonic())
