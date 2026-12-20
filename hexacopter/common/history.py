"""Fixed-size history of the last N states, for the "last 10 values" table."""
from __future__ import annotations

import threading
from collections import deque

from .types import HexacopterState


class StateHistory:
    """Thread-safe ring buffer. The simulator writes, the visualization reads."""

    def __init__(self, size: int = 10):
        self._items: deque[HexacopterState] = deque(maxlen=size)
        self._lock = threading.Lock()

    def push(self, state: HexacopterState) -> None:
        with self._lock:
            self._items.append(state.copy())

    def snapshot(self) -> list[HexacopterState]:
        """Oldest first, newest last."""
        with self._lock:
            return list(self._items)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()
