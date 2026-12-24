"""Login throttling (mitigation against password guessing)."""
import threading
import time

MAX_ATTEMPTS = 5
WINDOW_SECONDS = 300


class LoginThrottle:
    """Counts recent login attempts for each (client address, username) pair."""

    def __init__(self) -> None:
        self._attempts: dict[tuple, list[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: tuple) -> bool:
        """Record an attempt, or return False if there have been too many."""
        now = time.monotonic()
        with self._lock:  # so that simultaneous guesses are all counted
            recent = [t for t in self._attempts.get(key, []) if now - t < WINDOW_SECONDS]
            allowed = len(recent) < MAX_ATTEMPTS
            if allowed:
                recent.append(now)
            self._attempts[key] = recent
            return allowed

    def reset(self, key: tuple) -> None:
        """Forget the attempts after a successful login."""
        with self._lock:
            self._attempts.pop(key, None)