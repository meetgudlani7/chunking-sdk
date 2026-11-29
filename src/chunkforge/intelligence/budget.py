from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Lock
from time import monotonic

from chunkforge.core.errors import BackendUnavailable


@dataclass
class AccountUsage:
    day: str
    calls: int = 0
    reserved_tokens: int = 0
    failures: int = 0
    blocked_until: float = 0


class BudgetLedger:
    """Inject one ledger per application/account. Thread-safe, conservative reservations."""

    def __init__(self) -> None:
        self._accounts: dict[str, AccountUsage] = {}
        self._lock = Lock()

    def reserve(self, account: str, tokens: int, max_calls: int, max_tokens: int) -> None:
        day = datetime.now(UTC).date().isoformat()
        with self._lock:
            usage = self._accounts.get(account)
            if usage is None or usage.day != day:
                usage = self._accounts[account] = AccountUsage(day)
            if monotonic() < usage.blocked_until:
                raise BackendUnavailable("provider circuit/Retry-After is active")
            if usage.calls >= max_calls or usage.reserved_tokens + tokens > max_tokens:
                raise BackendUnavailable("provider account budget exhausted")
            usage.calls += 1
            usage.reserved_tokens += tokens

    def failure(self, account: str, retry_after: float = 0) -> None:
        with self._lock:
            usage = self._accounts[account]
            usage.failures += 1
            usage.blocked_until = monotonic() + max(retry_after, 60 if usage.failures >= 3 else 0)

    def success(self, account: str) -> None:
        with self._lock:
            self._accounts[account].failures = 0
