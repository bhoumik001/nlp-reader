"""
Rate Limiting Utilities
Description: In-memory rate limiters for authentication and API features
Version: 2.0
"""

from collections import defaultdict, deque
from datetime import datetime, timedelta
from threading import Lock


class LoginRateLimiter:
    """
    Failed-login rate limiter.

    Limits are applied separately to:
    - IP address
    - email address

    Development/single-process use only.
    Production should use Redis or another shared store.
    """

    def __init__(
        self,
        max_attempts: int = 5,
        window_minutes: int = 15,
    ):
        self.max_attempts = max_attempts
        self.window = timedelta(minutes=window_minutes)

        self._attempts = defaultdict(deque)
        self._lock = Lock()

    def _cleanup(
        self,
        key: str,
        now: datetime,
    ) -> None:
        attempts = self._attempts.get(key)

        if not attempts:
            return

        while attempts and now - attempts[0] >= self.window:
            attempts.popleft()

        if not attempts:
            self._attempts.pop(key, None)

    def is_blocked(self, key: str) -> bool:
        now = datetime.utcnow()

        with self._lock:
            self._cleanup(key, now)

            attempts = self._attempts.get(key)

            return bool(
                attempts
                and len(attempts) >= self.max_attempts
            )

    def record_failure(self, key: str) -> None:
        now = datetime.utcnow()

        with self._lock:
            self._cleanup(key, now)

            self._attempts[key].append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)


class UserRateLimiter:
    """
    Generic per-user rate limiter.

    Used for expensive authenticated features such as:
    - image generation
    - PDF processing
    - pronunciation
    - grammar
    """

    def __init__(self):
        self._requests = defaultdict(deque)
        self._lock = Lock()

    def _cleanup(
        self,
        key: str,
        now: datetime,
        window: timedelta,
    ) -> None:
        requests = self._requests.get(key)

        if not requests:
            return

        while requests and now - requests[0] >= window:
            requests.popleft()

        if not requests:
            self._requests.pop(key, None)

    def allow(
        self,
        key: str,
        max_requests: int,
        window_minutes: int = 60,
    ) -> bool:
        """
        Record one request if the user is within the limit.

        Returns:
            True  -> request allowed
            False -> rate limit exceeded
        """

        now = datetime.utcnow()
        window = timedelta(minutes=window_minutes)

        with self._lock:
            self._cleanup(
                key,
                now,
                window,
            )

            requests = self._requests[key]

            if len(requests) >= max_requests:
                return False

            requests.append(now)

            return True

    def reset(self, key: str) -> None:
        """
        Reset the current request history for a key.
        """

        with self._lock:
            self._requests.pop(key, None)


login_rate_limiter = LoginRateLimiter(
    max_attempts=5,
    window_minutes=15,
)


image_rate_limiter = UserRateLimiter()