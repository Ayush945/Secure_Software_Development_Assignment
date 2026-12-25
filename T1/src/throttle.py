"""Login throttling and rate limiting (mitigation against password guessing and flooding)."""
import threading
import time

class RateLimiter:
    """Counts recent attempts for each key. Held in memory, one per app."""

    def __init__(self) -> None:
        self._attempts: dict[tuple, list[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: tuple, limit: int, seconds: int) -> bool:
        """Record an attempt, or return False if the limit has been reached."""
        now = time.monotonic()
        with self._lock:  # so that simultaneous requests are all counted
            recent = [t for t in self._attempts.get(key, []) if now - t < seconds]
            allowed = len(recent) < limit
            if allowed:
                recent.append(now)
            self._attempts[key] = recent
            return allowed

    def release(self, key: tuple) -> None:
        """Take back the latest attempt (used when a login succeeds)."""
        with self._lock:
            if self._attempts.get(key):
                self._attempts[key].pop()

    def reset(self, key: tuple) -> None:
        """Forget all attempts for this key."""
        with self._lock:
            self._attempts.pop(key, None)