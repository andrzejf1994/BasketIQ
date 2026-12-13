from datetime import UTC, datetime
from email.utils import parsedate_to_datetime


class RateLimited(Exception):
    def __init__(self, wait, status=429):
        self.wait = wait
        self.status = status


def check_rate(response):
    if response.status != 429 and (
        response.status != 503 or not response.headers.get("Retry-After")
    ):
        return
    value = response.headers.get("Retry-After", "60")
    try:
        wait = int(value)
    except ValueError:
        try:
            wait = (
                int((parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds())
                + 1
            )
        except TypeError, ValueError:
            wait = 60
    raise RateLimited(max(1, wait), response.status)
