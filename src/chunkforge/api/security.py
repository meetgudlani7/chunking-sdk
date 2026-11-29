from collections import OrderedDict, deque
from threading import Lock
from time import monotonic


class RateLimiter:
    """Bounded per-client sliding window; never trusts forwarded client headers."""

    def __init__(self, requests_per_minute: int = 60, max_clients: int = 10000) -> None:
        if requests_per_minute < 1 or max_clients < 1:
            raise ValueError("rate limits must be positive")
        self.maximum, self.max_clients = requests_per_minute, max_clients
        self.clients: OrderedDict[str, deque[float]] = OrderedDict()
        self.lock = Lock()

    def allow(self, client: str) -> bool:
        now = monotonic()
        with self.lock:
            while self.clients:
                first, times = next(iter(self.clients.items()))
                if times and times[-1] > now - 60:
                    break
                del self.clients[first]
            if client not in self.clients:
                if len(self.clients) >= self.max_clients:
                    return False
                self.clients[client] = deque()
            times = self.clients[client]
            while times and times[0] <= now - 60:
                times.popleft()
            if len(times) >= self.maximum:
                return False
            times.append(now)
            self.clients.move_to_end(client)
            return True
